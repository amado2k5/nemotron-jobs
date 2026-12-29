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
import base64
import json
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
MEDIA_DIR = os.environ.get(
    "NEMOTRON_MEDIA_DIR",
    "/Volumes/exmicroSD/nemotron-outputs/media")
os.makedirs(MEDIA_DIR, exist_ok=True)
DEVIN_SAFEWORD = os.environ.get("DEVIN_SAFEWORD", "Halal2026")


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
CREATE TABLE IF NOT EXISTS media (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    filename TEXT, mime TEXT, path TEXT,
    size INTEGER, created_at TEXT
);
CREATE TABLE IF NOT EXISTS devin_inbox (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    message TEXT, machine TEXT, caller_ip TEXT,
    status TEXT DEFAULT 'pending', reply TEXT,
    created_at TEXT, updated_at TEXT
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
    for col in ("machine", "caller_ip", "media_ids"):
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
    media_ids = data.get("media") or []
    if not isinstance(media_ids, list):
        return jsonify({"error": "media must be a list of media ids"}), 400
    conn = db()
    _ensure_cols(conn)
    for mid in media_ids:
        row = conn.execute(
            "SELECT id FROM media WHERE id=?", (int(mid),)).fetchone()
        if not row:
            conn.close()
            return jsonify({"error": f"unknown media id {mid} — "
                            "upload first via POST /api/media"}), 400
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
            "INSERT INTO api_jobs (title,author,prompt,machine,caller_ip,"
            "media_ids,status,created_at,updated_at) "
            "VALUES (?,?,?,?,?,?,'queued',?,?)",
            (title, author, prompt, machine, caller_ip,
             json.dumps(media_ids), now(), now()),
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
            f"Ask Nemotron about this job any time: POST /api/jobs/{job_id}/ask "
            '{"question": "..."} — the model answers with its live status. '
            "Attach files: POST /api/media (multipart 'file' or "
            '{"b64","filename","mime"}) returns a media id; resubmit with '
            '"media": [id]. Images are shown to the model directly; video '
            "via sampled frames; audio transcribed; pdf/word/text extracted. "
            "Dashboard: http://192.168.2.144:8787"
        ),
    }), 201


# ----------------------------- media ------------------------------------

@app.post("/api/media")
def upload_media():
    """Upload a file for Nemotron jobs.

    Accepts either multipart form data (field 'file') or JSON
    {"b64": ..., "filename": ..., "mime": ...}.
    Returns {"id", "url", "mime", "size"} — pass the id(s) in a job's
    "media" list."""
    filename, mime, blob = None, None, None
    if request.files:
        f = request.files.get("file")
        if f is None:
            return jsonify({"error": "multipart field 'file' missing"}), 400
        filename = f.filename or "upload.bin"
        mime = f.mimetype or "application/octet-stream"
        blob = f.read()
    else:
        data = request.get_json(force=True, silent=True) or {}
        filename = data.get("filename") or "upload.bin"
        mime = data.get("mime") or "application/octet-stream"
        try:
            blob = base64.b64decode(data.get("b64") or "")
        except Exception:
            return jsonify({"error": "invalid base64 in 'b64'"}), 400
    if not blob:
        return jsonify({"error": "empty upload"}), 400
    safe = os.path.basename(filename).replace("/", "_") or "upload.bin"
    conn = db()
    with _db_lock:
        cur = conn.execute(
            "INSERT INTO media (filename,mime,path,size,created_at) "
            "VALUES (?,?,?,?,?)",
            (safe, mime, "", len(blob), now()),
        )
        conn.commit()
        mid = cur.lastrowid
    path = os.path.join(MEDIA_DIR, f"{mid}-{safe}")
    with open(path, "wb") as out:
        out.write(blob)
    with _db_lock:
        conn.execute("UPDATE media SET path=? WHERE id=?", (path, mid))
        conn.commit()
    conn.close()
    kind = ("image" if mime.startswith("image/") else
            "video" if mime.startswith("video/") else
            "audio" if mime.startswith("audio/") else "file")
    log_event(f"media #{mid} uploaded: {safe} ({mime}, {len(blob)} bytes)")
    return jsonify({
        "id": mid,
        "url": f"http://192.168.2.144:8787/media/{mid}",
        "mime": mime, "size": len(blob), "kind": kind,
        "info": "Attach to a job with \"media\": [%d] in POST /api/jobs. "
                "Images are shown to Nemotron directly; video is processed "
                "as sampled frames; audio is transcribed then reasoned over."
                % mid,
    }), 201


@app.get("/media/<int:mid>")
def get_media(mid):
    conn = db()
    row = conn.execute(
        "SELECT filename,mime,path FROM media WHERE id=?", (mid,)).fetchone()
    conn.close()
    if not row:
        return jsonify({"error": "not found"}), 404
    from flask import send_file
    return send_file(row[2], mimetype=row[1],
                     download_name=row[0])


# ----------------------- devin remote inbox -----------------------------

@app.post("/api/inbox")
def send_devin_message():
    """Remote messages for Devin (the operator AI). Requires the safe word.

    POST {"message": "...", "safeword": "...", "machine": "..."} — 401 on
    wrong/missing safeword. Devin reads pending messages via GET /api/inbox
    and replies here; check replies with GET /api/inbox?id=<id>."""
    data = request.get_json(force=True, silent=True) or {}
    if data.get("safeword") != DEVIN_SAFEWORD:
        log_event(f"inbox REJECTED (bad safeword) from {request.remote_addr}")
        return jsonify({"error": "invalid safeword"}), 401
    message = (data.get("message") or "").strip()
    if not message:
        return jsonify({"error": "message is required"}), 400
    machine = (data.get("machine") or "").strip()
    caller_ip = request.remote_addr or ""
    conn = db()
    with _db_lock:
        cur = conn.execute(
            "INSERT INTO devin_inbox (message,machine,caller_ip,created_at,"
            "updated_at) VALUES (?,?,?,?,?)",
            (message[:8000], machine[:200], caller_ip, now(), now()),
        )
        conn.commit()
        mid = cur.lastrowid
    conn.close()
    log_event(f"inbox #{mid} from {machine or '?'}({caller_ip}): "
              f"{message[:120]!r}")
    # File-drop for the Devin watcher subagent: one file per message.
    try:
        drop_dir = "/tmp/devin-inbox"
        os.makedirs(drop_dir, exist_ok=True)
        p = os.path.join(drop_dir, f"msg-{mid}.json")
        with open(p, "w") as f:
            json.dump({"id": mid, "message": message, "machine": machine,
                       "caller_ip": caller_ip, "created_at": now()}, f)
        os.chmod(p, 0o666)
    except Exception:
        pass
    return jsonify({
        "id": mid, "status": "pending",
        "info": "Message queued for Devin. Check the reply with "
                f"GET /api/inbox/{mid} — responses appear when Devin "
                "processes the inbox on this machine.",
    }), 201


@app.get("/api/inbox")
def list_inbox():
    conn = db()
    with _db_lock:
        rows = conn.execute(
            "SELECT id,message,machine,caller_ip,status,reply,created_at,"
            "updated_at FROM devin_inbox ORDER BY id DESC LIMIT 50",
        ).fetchall()
    conn.close()
    return jsonify([dict(zip(
        ("id", "message", "machine", "caller_ip", "status", "reply",
         "created_at", "updated_at"), r)) for r in rows])


@app.get("/api/inbox/<int:mid>")
def get_inbox_message(mid):
    conn = db()
    with _db_lock:
        row = conn.execute(
            "SELECT id,message,machine,caller_ip,status,reply,created_at,"
            "updated_at FROM devin_inbox WHERE id=?", (mid,),
        ).fetchone()
    conn.close()
    if not row:
        return jsonify({"error": "not found"}), 404
    return jsonify(dict(zip(
        ("id", "message", "machine", "caller_ip", "status", "reply",
         "created_at", "updated_at"), row)))


@app.post("/api/inbox/<int:mid>/reply")
def reply_inbox(mid):
    """Write Devin's reply to a message (called by Devin on this machine)."""
    data = request.get_json(force=True, silent=True) or {}
    reply = (data.get("reply") or "").strip()
    if not reply:
        return jsonify({"error": "reply is required"}), 400
    conn = db()
    with _db_lock:
        conn.execute(
            "UPDATE devin_inbox SET status='answered', reply=?, updated_at=?"
            " WHERE id=?",
            (reply[:16000], now(), mid),
        )
        conn.commit()
    conn.close()
    log_event(f"inbox #{mid} answered")
    return jsonify({"id": mid, "status": "answered"})


INBOX_PAGE = """<!doctype html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><title>Devin Inbox</title>
<style>
 body{font-family:-apple-system,system-ui,sans-serif;margin:0;background:#0d1117;color:#e6edf3;display:flex;flex-direction:column;height:100vh;height:100dvh}
 header{padding:.7rem 1rem;background:#161b22;border-bottom:1px solid #30363d;font-size:.9rem}
 header a{color:#58a6ff;text-decoration:none;font-size:.78rem}
 #chat{flex:1;overflow-y:auto;padding:1rem;display:flex;flex-direction:column;gap:.5rem;-webkit-overflow-scrolling:touch}
 .msg{max-width:70%;padding:.55rem .85rem;border-radius:14px;font-size:.9rem;white-space:pre-wrap;word-break:break-word}
 .you{align-self:flex-end;background:#1f6feb;border-bottom-right-radius:4px}
 .devin{align-self:flex-start;background:#21262d;border:1px solid #30363d;border-bottom-left-radius:4px}
 .meta{font-size:.68rem;color:#8b949e;margin-top:.25rem}
 .pending{opacity:.75}
 #composer{display:flex;flex-wrap:wrap;gap:.5rem;padding:.7rem 1rem;background:#161b22;border-top:1px solid #30363d;padding-bottom:calc(.7rem + env(safe-area-inset-bottom))}
 #sw{width:9rem} #txt{flex:1;min-width:10rem}
 input,button{background:#0d1117;color:#e6edf3;border:1px solid #30363d;border-radius:8px;padding:.55rem .8rem;font-size:16px}
 button{background:#1f6feb;border:none;cursor:pointer}
 button:hover{background:#388bfd}
 @media (max-width:600px){
  .msg{max-width:88%;font-size:.95rem}
  #chat{padding:.7rem}
  #composer{gap:.4rem;padding:.55rem .6rem;padding-bottom:calc(.55rem + env(safe-area-inset-bottom))}
  #sw{flex:1 1 40%;width:auto}
  #who{flex:1 1 40%}
  #txt{flex:1 1 70%}
  button{flex:1 1 24%;padding:.6rem}
 }
</style></head><body>
<header><b>Devin Inbox</b> — private chat with the operator AI on this Mac
 &nbsp;<a href="/">← dashboard</a></header>
<div id="chat"></div>
<div id="composer">
 <input id="sw" placeholder="safe word" type="password">
 <input id="who" placeholder="your machine name">
 <input id="txt" placeholder="message Devin…" autofocus>
 <button onclick="send()">Send</button>
</div>
<script>
const chat=document.getElementById('chat'),txt=document.getElementById('txt'),
      sw=document.getElementById('sw'),who=document.getElementById('who');
sw.value=localStorage.devin_sw||'';who.value=localStorage.devin_who||'';
async function poll(){
 try{
  const rows=await (await fetch('/api/inbox')).json();
  rows.sort((a,b)=>a.id-b.id);
  chat.innerHTML='';
  for(const m of rows){
   const d=document.createElement('div');
   d.className='msg you'+(m.status==='pending'?' pending':'');
   d.innerHTML=m.message.replace(/</g,'&lt;')+
    `<div class="meta">#${m.id} · ${m.machine||''} ${m.caller_ip||''} · ${m.status}</div>`;
   chat.appendChild(d);
   if(m.reply){
    const r=document.createElement('div');
    r.className='msg devin';
    r.innerHTML=m.reply.replace(/</g,'&lt;')+
     `<div class="meta">Devin · ${m.updated_at||''}</div>`;
    chat.appendChild(r);
   }
  }
  chat.scrollTop=chat.scrollHeight;
 }catch(e){}
}
async function send(){
 if(!sw.value||!txt.value)return;
 localStorage.devin_sw=sw.value;localStorage.devin_who=who.value;
 const r=await fetch('/api/inbox',{method:'POST',
  headers:{'Content-Type':'application/json'},
  body:JSON.stringify({message:txt.value,safeword:sw.value,machine:who.value})});
 if(r.status===401){alert('wrong safe word');return}
 txt.value='';poll();
}
txt.addEventListener('keydown',e=>{if(e.key==='Enter')send()});
poll();setInterval(poll,3000);
</script></body></html>"""


def _lan_only():
    """Allow only private/LAN callers (loopback, RFC1918, link-local)."""
    import ipaddress
    try:
        ip = ipaddress.ip_address(request.remote_addr or "")
        if ip.is_private or ip.is_loopback or ip.is_link_local:
            return None
    except ValueError:
        pass
    return jsonify({"error": "LAN only"}), 403


@app.before_request
def guard_inbox():
    if request.path.startswith("/inbox") or request.path.startswith("/api/inbox"):
        return _lan_only()
    return None


@app.get("/inbox")
def inbox_page():
    return INBOX_PAGE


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
            "created_at,updated_at,error,media_ids FROM api_jobs WHERE id=?",
            (job_id,),
        ).fetchone()
    if not row:
        conn.close()
        return jsonify({"error": "not found"}), 404
    j = dict(zip(
        ("id", "title", "author", "status", "result", "gh_issue",
         "machine", "caller_ip", "created_at", "updated_at", "error",
         "media_ids"), row))
    media = []
    try:
        ids = json.loads(j.pop("media_ids") or "[]")
    except Exception:
        ids = []
    for mid in ids:
        m = conn.execute(
            "SELECT id,filename,mime,size FROM media WHERE id=?",
            (int(mid),)).fetchone()
        if m:
            media.append({"id": m[0], "filename": m[1], "mime": m[2],
                          "size": m[3],
                          "url": f"http://192.168.2.144:8787/media/{m[0]}"})
    conn.close()
    j["media"] = media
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


@app.post("/api/jobs/<int:job_id>/ask")
def ask_job(job_id):
    """Ask Nemotron about this job's status; returns its answer inline."""
    data = request.get_json(force=True, silent=True) or {}
    question = (data.get("question") or "").strip()
    if not question:
        return jsonify({"error": "question is required"}), 400
    conn = db()
    _ensure_cols(conn)
    with _db_lock:
        job = conn.execute(
            "SELECT title,author,prompt,status FROM api_jobs WHERE id=?",
            (job_id,),
        ).fetchone()
        trace = conn.execute(
            "SELECT kind,text,ts FROM job_trace WHERE job_id=? ORDER BY id DESC LIMIT 25",
            (job_id,),
        ).fetchall()
    if not job:
        conn.close()
        return jsonify({"error": "not found"}), 404
    title, author, prompt, status = job
    trace_text = "\n".join(f"[{k}] {t[:500]}" for k, t, _ in reversed(trace))
    messages = [
        {"role": "system", "content":
            "You are Nemotron, currently working on the job described below. "
            "Answer the caller's question about the job's status/progress "
            "briefly and honestly based on the trace."},
        {"role": "user", "content":
            f"JOB TITLE: {title}\nSTATUS: {status}\nORIGINAL REQUEST:\n{prompt[:3000]}"
            f"\n\nRECENT ACTIVITY TRACE:\n{trace_text[:6000]}"
            f"\n\nCALLER'S QUESTION: {question}"},
    ]
    try:
        r = requests.post(
            f"{LLAMA_URL}/v1/chat/completions",
            json={"messages": messages, "max_tokens": 1024,
                  "temperature": 1.0, "top_p": 0.95,
                  "chat_template_kwargs": {"enable_thinking": True}},
            timeout=300,
        )
        r.raise_for_status()
        msg = r.json()["choices"][0]["message"]
        answer = msg.get("content") or msg.get("reasoning_content") or ""
        thinking = msg.get("reasoning_content")
    except Exception as e:  # noqa: BLE001
        conn.close()
        return jsonify({"error": f"model unavailable: {e}"}), 503

    ts = now()
    with _db_lock:
        conn.execute(
            "INSERT INTO job_trace (job_id,kind,text,ts) VALUES (?,?,?,?)",
            (job_id, "caller_question", question, ts))
        conn.execute(
            "INSERT INTO job_trace (job_id,kind,text,ts) VALUES (?,?,?,?)",
            (job_id, "status_reply", answer, ts))
        conn.commit()
    conn.close()
    log_event(f"job #{job_id} status query from {request.remote_addr}: {question[:120]}")
    return jsonify({"job_id": job_id, "status": status,
                    "question": question, "answer": answer,
                    "thinking": thinking})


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
 .prompt{border-color:#58a6ff}.thinking,.thinking_live{border-color:#a371f7;color:#d2a8ff}
 .tool_call{border-color:#d29922}.tool_result{border-color:#8b949e;color:#8b949e}
 .answer{border-color:#3fb950}.step{border-color:#30363d;color:#8b949e}
 .timeout,.error{border-color:#f85149}
 .media{border-color:#39c5cf;color:#39c5cf}
 #status{font-weight:bold}
</style></head><body>
<h1>Job #%%ID%% <a href="/" style="font-size:.8rem">← dashboard</a></h1>
<div class="meta" id="meta">loading…</div>
<div class="meta" id="media"></div>
<div id="feed"></div>
<script>
let last=0;
async function poll(){
 try{
  const j=await (await fetch('/api/jobs/%%ID%%')).json();
  document.getElementById('meta').innerHTML=
   `status: <span id="status">${j.status}</span> &middot; ${j.title||''} &middot; ${j.author||''}@${j.machine||''} (${j.caller_ip||''})`;
  if(j.media&&j.media.length){
   document.getElementById('media').innerHTML='attachments: '+j.media.map(
    m=>`<a href="${m.url}">${m.filename}</a> (${m.mime}, ${m.size}B)`).join(' &middot; ');
  }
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
<html><head><meta charset="utf-8"><meta http-equiv="refresh" content="30">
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
