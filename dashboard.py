#!/usr/bin/env python3
"""Status dashboard + REST API for the Nemotron job runner.

Served on the LAN at http://192.168.2.144:8787

Pages:
  GET  /                     self-refreshing status dashboard
  GET  /healthz              liveness probe

REST API (orchestrators can skip GitHub entirely):
  POST /api/jobs             {"title","prompt","author"} -> {"id": N}
  GET  /api/jobs             list all jobs (local + GitHub)
  GET  /api/jobs/<id>        one job incl. status and result
  GET  /api/jobs/<id>/result just the result text

GitHub remains the system of record for big submissions and final outputs:
the worker archives large results as GitHub issues automatically.
"""
import os
import sqlite3
import threading
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

EST = ZoneInfo("America/New_York")


def est(ts):
    """UTC ISO string -> 'MM-DD HH:MM:SS EST'."""
    if not ts:
        return ""
    try:
        return datetime.fromisoformat(ts).astimezone(EST).strftime("%m-%d %H:%M:%S") + " EST"
    except Exception:
        return ts

import requests
from flask import Flask, jsonify, request

REPO = os.environ.get("NEMOTRON_REPO", "amado2k5/nemotron-jobs")
LLAMA_URL = os.environ.get("LLAMA_URL", "http://127.0.0.1:8080")
DB_PATH = os.environ.get("JOBS_DB", os.path.join(os.path.dirname(__file__), "jobs.db"))
PORT = int(os.environ.get("DASHBOARD_PORT", "8787"))
HOST = os.environ.get("DASHBOARD_HOST", "0.0.0.0")

app = Flask(__name__)
_db_lock = threading.Lock()
EVENTS_LOG = os.path.join(os.path.dirname(DB_PATH), "events.log")


def log_event(msg):
    with _db_lock:
        with open(EVENTS_LOG, "a") as f:
            f.write(f"{now()} [api] {msg}\n")

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
    issue_number INTEGER PRIMARY KEY,
    title TEXT, author TEXT, status TEXT,
    created_at TEXT, updated_at TEXT, error TEXT
);
CREATE TABLE IF NOT EXISTS api_jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT, author TEXT, prompt TEXT,
    status TEXT DEFAULT 'queued',
    result TEXT, gh_issue INTEGER,
    created_at TEXT, updated_at TEXT, error TEXT
);
CREATE TABLE IF NOT EXISTS access_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    command TEXT, reason TEXT,
    status TEXT DEFAULT 'pending',
    output TEXT, created_at TEXT, updated_at TEXT
);
CREATE TABLE IF NOT EXISTS job_trace (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id INTEGER, kind TEXT, text TEXT, ts TEXT
);
"""


def db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    with _db_lock:
        conn.executescript(SCHEMA)
    return conn


def now():
    return datetime.now(timezone.utc).isoformat()


def model_status():
    try:
        if requests.get(f"{LLAMA_URL}/health", timeout=3).status_code == 200:
            return '<span class="up">online</span>'
    except requests.RequestException:
        pass
    return '<span class="down">offline / loading</span>'


# ----------------------------- REST API ---------------------------------

def _ensure_cols(conn):
    for col in ("machine", "caller_ip"):
        try:
            conn.execute(f"ALTER TABLE api_jobs ADD COLUMN {col} TEXT")
        except sqlite3.OperationalError:
            pass
    conn.commit()


@app.post("/api/jobs")
def create_job():
    data = request.get_json(force=True, silent=True) or {}
    prompt = (data.get("prompt") or "").strip()
    machine = (data.get("machine") or "").strip()
    caller_ip = (data.get("ip") or "").strip() or request.remote_addr or ""
    if not prompt:
        return jsonify({"error": "prompt is required"}), 400
    if not machine:
        return jsonify({"error": "machine (your machine name) is required"}), 400
    if not caller_ip:
        return jsonify({"error": "ip is required"}), 400
    title = (data.get("title") or prompt[:80]).strip()
    author = (data.get("author") or "api").strip()
    conn = db()
    _ensure_cols(conn)
    with _db_lock:
        active = conn.execute(
            "SELECT id,status FROM api_jobs WHERE caller_ip=?"
            " AND status IN ('queued','in-progress') ORDER BY id DESC LIMIT 1",
            (caller_ip,),
        ).fetchone()
    if active:
        conn.close()
        return jsonify({
            "error": "one active request per IP",
            "active_job": {"id": active[0], "status": active[1]},
            "hint": f"Wait for job #{active[0]} to finish, or cancel it with "
                    f"POST /api/jobs/{active[0]}/cancel, then resubmit.",
        }), 429
    with _db_lock:
        cur = conn.execute(
            "INSERT INTO api_jobs (title,author,prompt,machine,caller_ip,status,"
            "created_at,updated_at) VALUES (?,?,?,?,?,'queued',?,?)",
            (title, author, prompt, machine, caller_ip, now(), now()),
        )
        conn.commit()
        job_id = cur.lastrowid
    conn.close()
    log_event(f"job #{job_id} submitted by {author}@{machine}({caller_ip}): {title!r}")
    return jsonify({
        "id": job_id,
        "status": "queued",
        "live_trace": f"http://192.168.2.144:8787/job/{job_id}",
        "info": (
            "Job queued. Rules: ONE active request per IP — your next request "
            "is accepted only after this one completes (done/timeout-completion/"
            "failed) or is cancelled via POST /api/jobs/<id>/cancel. "
            "3 inference slots shared across callers (one per IP). "
            "Jobs run up to 1 hour; if a job hits the "
            "cap, partial work is pushed to github.com/" + REPO + " under "
            "outputs/ and you may resubmit to continue. Poll GET /api/jobs/"
            f"{job_id} for status: queued -> in-progress -> done | "
            "timeout-completion | "
            "failed | stuck. Watch it work live (verbose trace: thinking, "
            f"tool calls, output): http://192.168.2.144:8787/job/{job_id} . "
            "Large results are archived to GitHub under outputs/job-<id>/. "
            "Dashboard: http://192.168.2.144:8787"
        ),
    }), 201


@app.post("/api/jobs/<int:job_id>/cancel")
def cancel_job(job_id):
    caller = request.remote_addr or ""
    conn = db()
    _ensure_cols(conn)
    with _db_lock:
        row = conn.execute(
            "SELECT caller_ip,status FROM api_jobs WHERE id=?", (job_id,)
        ).fetchone()
        if not row:
            conn.close()
            return jsonify({"error": "not found"}), 404
        HOST = {"127.0.0.1", "::1", "192.168.2.144"}
        if row[0] != caller and caller not in HOST:
            conn.close()
            return jsonify({"error": "only the submitting IP can cancel"}), 403
        if row[1] not in ("queued", "in-progress"):
            conn.close()
            return jsonify({"error": f"job already {row[1]}"}), 409
        conn.execute(
            "UPDATE api_jobs SET status='cancelled', updated_at=? WHERE id=?",
            (now(), job_id),
        )
        conn.commit()
    conn.close()
    log_event(f"job #{job_id} cancelled by {caller}")
    return jsonify({"id": job_id, "status": "cancelled"})


def _api_job_dict(row):
    keys = ("id", "title", "author", "status", "result", "gh_issue",
            "created_at", "updated_at", "error")
    return dict(zip(keys, row))


@app.get("/api/jobs")
def list_jobs():
    conn = db()
    _ensure_cols(conn)
    with _db_lock:
        api_rows = conn.execute(
            "SELECT id,title,author,status,machine,caller_ip,gh_issue,"
            "created_at,updated_at,error FROM api_jobs ORDER BY id DESC LIMIT 200"
        ).fetchall()
        gh_rows = conn.execute(
            "SELECT issue_number,title,author,status,NULL,NULL,issue_number,"
            "created_at,updated_at,error FROM jobs ORDER BY issue_number DESC LIMIT 200"
        ).fetchall()
    conn.close()
    jobs = []
    for r in api_rows:
        j = dict(zip(
            ("id", "title", "author", "status", "machine", "caller_ip",
             "gh_issue", "created_at", "updated_at", "error"), r))
        j["source"] = "api"
        jobs.append(j)
    for r in gh_rows:
        j = dict(zip(
            ("id", "title", "author", "status", "machine", "caller_ip",
             "gh_issue", "created_at", "updated_at", "error"), r))
        j["source"] = "github"
        jobs.append(j)
    jobs.sort(key=lambda j: j["created_at"] or "", reverse=True)
    return jsonify(jobs)


@app.get("/api/jobs/<int:job_id>")
def get_job(job_id):
    conn = db()
    with _db_lock:
        row = conn.execute(
            "SELECT id,title,author,status,result,gh_issue,machine,caller_ip,"
            "created_at,updated_at,error FROM api_jobs WHERE id=?", (job_id,),
        ).fetchone()
    conn.close()
    if not row:
        return jsonify({"error": "not found"}), 404
    j = dict(zip(
        ("id", "title", "author", "status", "result", "gh_issue",
         "machine", "caller_ip", "created_at", "updated_at", "error"), row))
    if j["gh_issue"]:
        j["github_url"] = f"https://github.com/{REPO}/issues/{j['gh_issue']}"
    return jsonify(j)


@app.get("/api/jobs/<int:job_id>/result")
def get_result(job_id):
    conn = db()
    with _db_lock:
        row = conn.execute(
            "SELECT status,result FROM api_jobs WHERE id=?", (job_id,)
        ).fetchone()
    conn.close()
    if not row:
        return jsonify({"error": "not found"}), 404
    if row[0] != "done":
        return jsonify({"status": row[0], "result": None})
    return jsonify({"status": "done", "result": row[1]})


@app.get("/api/jobs/<int:job_id>/trace")
def job_trace(job_id):
    conn = db()
    with _db_lock:
        rows = conn.execute(
            "SELECT id,kind,text,ts FROM job_trace WHERE job_id=? ORDER BY id",
            (job_id,),
        ).fetchall()
    conn.close()
    return jsonify([{"id": r[0], "kind": r[1], "text": r[2],
                     "ts": r[3], "ts_est": est(r[3])} for r in rows])


JOB_PAGE = """<!doctype html>
<html><head><meta charset="utf-8"><title>Job %%ID%% — Nemotron live</title>
<style>
 body{font-family:ui-monospace,monospace;margin:1.5rem;background:#0d1117;color:#e6edf3}
 h1{font-size:1.1rem} .meta{color:#8b949e;margin-bottom:1rem}
 a{color:#58a6ff}
 .e{border-left:3px solid #30363d;padding:.35rem .7rem;margin:.35rem 0;white-space:pre-wrap;word-break:break-word;font-size:.82rem}
 .k{color:#8b949e;font-size:.7rem;text-transform:uppercase;letter-spacing:.05em}
 .prompt{border-color:#58a6ff}.thinking{border-color:#a371f7;color:#d2a8ff}
 .tool_call{border-color:#d29922}.tool_result{border-color:#8b949e;color:#8b949e}
 .answer{border-color:#3fb950}.step{border-color:#30363d;color:#8b949e}
 .timeout,.error{border-color:#f85149}
 #status{font-weight:bold}
</style></head><body>
<h1>Job #%%ID%% <a href="/" style="font-size:.8rem">← dashboard</a></h1>
<div class="meta" id="meta">loading…</div>
<div id="feed"></div>
<script>
let last=0;
async function poll(){
 try{
  const j=await (await fetch('/api/jobs/%%ID%%')).json();
  document.getElementById('meta').innerHTML=
   `status: <span id="status">${j.status}</span> &middot; ${j.title||''} &middot; ${j.author||''}@${j.machine||''} (${j.caller_ip||''})`;
  const t=await (await fetch('/api/jobs/%%ID%%/trace')).json();
  const feed=document.getElementById('feed');
  for(const e of t){ if(e.id>last){
    last=e.id;
    const d=document.createElement('div');
    d.className='e '+e.kind;
    d.innerHTML=`<div class="k">${e.kind} &middot; ${e.ts_est||e.ts}</div>`+
      document.createTextNode(e.text).textContent.replace(/</g,'&lt;');
    feed.appendChild(d);
  }}
  if(j.status==='done'&&!document.getElementById('res')){
   const d=document.createElement('div');
   d.id='res';d.className='e answer';
   d.textContent='RESULT:\\n'+(j.result||'');
   feed.appendChild(d);
  }
 }catch(e){}
}
poll();setInterval(poll,3000);
</script></body></html>"""


@app.get("/job/<int:job_id>")
def job_page(job_id):
    return JOB_PAGE.replace("%%ID%%", str(job_id))


# ------------------------ access requests -------------------------------

@app.post("/api/requests/<int:rid>/approve")
def approve_request(rid):
    conn = db()
    with _db_lock:
        conn.execute(
            "UPDATE access_requests SET status='approved', updated_at=? WHERE id=? AND status='pending'",
            (now(), rid),
        )
        conn.commit()
        n = conn.total_changes
    conn.close()
    return jsonify({"id": rid, "status": "approved" if n else "not pending"})


@app.post("/api/requests/<int:rid>/deny")
def deny_request(rid):
    conn = db()
    with _db_lock:
        conn.execute(
            "UPDATE access_requests SET status='denied', updated_at=? WHERE id=?",
            (now(), rid),
        )
        conn.commit()
    conn.close()
    return jsonify({"id": rid, "status": "denied"})


@app.get("/api/requests")
def list_requests():
    conn = db()
    with _db_lock:
        rows = conn.execute(
            "SELECT id,command,reason,status,created_at FROM access_requests"
            " ORDER BY id DESC LIMIT 50"
        ).fetchall()
    conn.close()
    return jsonify([
        {"id": r[0], "command": r[1], "reason": r[2], "status": r[3], "created_at": r[4]}
        for r in rows
    ])


# ---------------------------- dashboard ---------------------------------

PAGE = """<!doctype html>
<html><head><meta charset="utf-8"><meta http-equiv="refresh" content="15">
<title>Nemotron Jobs</title>
<style>
 body{font-family:-apple-system,system-ui,sans-serif;margin:2rem;background:#0d1117;color:#e6edf3}
 h1{font-size:1.4rem} .model{margin:.5rem 0 1.5rem;color:#8b949e}
 .up{color:#3fb950}.down{color:#f85149}
 table{border-collapse:collapse;width:100%}
 th,td{border:1px solid #30363d;padding:.5rem .75rem;text-align:left;font-size:.9rem}
 th{background:#161b22} a{color:#58a6ff}
 .done{color:#3fb950}.in-progress,.queued,.timeout-completion{color:#d29922}.stuck{color:#f0883e}.failed,.rejected{color:#f85149}
</style></head><body>
<h1>Nemotron job runner</h1>
<div class="model">model: <b>%%MODEL_STATUS%%</b> &middot; repo:
 <a href="https://github.com/%%REPO%%">%%REPO%%</a> &middot;
 submit: POST /api/jobs or open an issue labeled <code>task</code></div>
<table><tr><th>#</th><th>Src</th><th>Title</th><th>By</th><th>Machine</th><th>IP</th><th>Status</th><th>Submitted</th><th>Updated</th></tr>
%%ROWS%%
</table>
<h2 style="font-size:1.1rem;margin-top:2rem">Access requests</h2>
<table><tr><th>#</th><th>Command</th><th>Reason</th><th>Status</th><th>Approve</th></tr>
%%REQUESTS%%
</table>
<script>
function decide(id,what){fetch('/api/requests/'+id+'/'+what,{method:'POST'}).then(()=>location.reload());}
</script>
</body></html>"""


@app.route("/")
def index():
    jobs = list_jobs().get_json()
    rows = ""
    for j in jobs[:200]:
        if j["source"] == "api":
            link = f'<a href="/job/{j["id"]}">#{j["id"]}</a>'
        elif j["source"] == "github":
            link = f'<a href="https://github.com/{REPO}/issues/{j["id"]}">#{j["id"]}</a>'
        elif j["gh_issue"]:
            link = f'#{j["id"]} (<a href="https://github.com/{REPO}/issues/{j["gh_issue"]}">gh</a>)'
        else:
            link = f'#{j["id"]}'
        rows += (
            f'<tr><td>{link}</td><td>{j["source"]}</td>'
            f"<td>{j['title']}</td><td>{j['author']}</td>"
            f"<td>{j.get('machine') or '-'}</td><td>{j.get('caller_ip') or '-'}</td>"
            f'<td class="{j["status"]}">{j["status"]}</td>'
            f"<td>{est(j['created_at'])}</td>"
            f"<td>{est(j['updated_at'])}</td></tr>"
        )
    if not rows:
        rows = '<tr><td colspan="7">No jobs yet.</td></tr>'

    req_rows = ""
    for r in list_requests().get_json():
        action = ""
        if r["status"] == "pending":
            action = (f'<a href="#" onclick="decide({r["id"]},\'approve\')">approve</a> / '
                      f'<a href="#" onclick="decide({r["id"]},\'deny\')">deny</a>')
        req_rows += (f'<tr><td>{r["id"]}</td><td><code>{r["command"]}</code></td>'
                     f'<td>{r["reason"]}</td><td>{r["status"]}</td><td>{action}</td></tr>')
    if not req_rows:
        req_rows = '<tr><td colspan="5">None.</td></tr>'

    return (PAGE.replace("%%MODEL_STATUS%%", model_status())
                .replace("%%REPO%%", REPO)
                .replace("%%ROWS%%", rows)
                .replace("%%REQUESTS%%", req_rows))


@app.route("/healthz")
def healthz():
    return "ok"


if __name__ == "__main__":
    app.run(host=HOST, port=PORT)
