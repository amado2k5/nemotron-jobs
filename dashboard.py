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

@app.post("/api/jobs")
def create_job():
    data = request.get_json(force=True, silent=True) or {}
    prompt = (data.get("prompt") or "").strip()
    if not prompt:
        return jsonify({"error": "prompt is required"}), 400
    title = (data.get("title") or prompt[:80]).strip()
    author = (data.get("author") or "api").strip()
    conn = db()
    with _db_lock:
        cur = conn.execute(
            "INSERT INTO api_jobs (title,author,prompt,status,created_at,updated_at)"
            " VALUES (?,?,?,'queued',?,?)",
            (title, author, prompt, now(), now()),
        )
        conn.commit()
        job_id = cur.lastrowid
    conn.close()
    log_event(f"job #{job_id} submitted by {author}: {title!r} ({len(prompt)} chars)")
    return jsonify({"id": job_id, "status": "queued"}), 201


def _api_job_dict(row):
    keys = ("id", "title", "author", "status", "result", "gh_issue",
            "created_at", "updated_at", "error")
    return dict(zip(keys, row))


@app.get("/api/jobs")
def list_jobs():
    conn = db()
    with _db_lock:
        api_rows = conn.execute(
            "SELECT id,title,author,status,NULL,gh_issue,created_at,updated_at,error"
            " FROM api_jobs ORDER BY id DESC LIMIT 200"
        ).fetchall()
        gh_rows = conn.execute(
            "SELECT issue_number,title,author,status,NULL,issue_number,"
            "created_at,updated_at,error FROM jobs ORDER BY issue_number DESC LIMIT 200"
        ).fetchall()
    conn.close()
    jobs = []
    for r in api_rows:
        j = _api_job_dict(r)
        j["source"] = "api"
        j.pop("result", None)
        jobs.append(j)
    for r in gh_rows:
        j = _api_job_dict(r)
        j["source"] = "github"
        j.pop("result", None)
        jobs.append(j)
    jobs.sort(key=lambda j: j["created_at"] or "", reverse=True)
    return jsonify(jobs)


@app.get("/api/jobs/<int:job_id>")
def get_job(job_id):
    conn = db()
    with _db_lock:
        row = conn.execute(
            "SELECT id,title,author,status,result,gh_issue,created_at,updated_at,error"
            " FROM api_jobs WHERE id=?", (job_id,),
        ).fetchone()
    conn.close()
    if not row:
        return jsonify({"error": "not found"}), 404
    j = _api_job_dict(row)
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
 .done{color:#3fb950}.in-progress,.queued{color:#d29922}.failed,.rejected{color:#f85149}
</style></head><body>
<h1>Nemotron job runner</h1>
<div class="model">model: <b>%%MODEL_STATUS%%</b> &middot; repo:
 <a href="https://github.com/%%REPO%%">%%REPO%%</a> &middot;
 submit: POST /api/jobs or open an issue labeled <code>task</code></div>
<table><tr><th>#</th><th>Src</th><th>Title</th><th>By</th><th>Status</th><th>Submitted</th><th>Updated</th></tr>
%%ROWS%%
</table></body></html>"""


@app.route("/")
def index():
    jobs = list_jobs().get_json()
    rows = ""
    for j in jobs[:200]:
        if j["source"] == "github":
            link = f'<a href="https://github.com/{REPO}/issues/{j["id"]}">#{j["id"]}</a>'
        elif j["gh_issue"]:
            link = f'#{j["id"]} (<a href="https://github.com/{REPO}/issues/{j["gh_issue"]}">gh</a>)'
        else:
            link = f'#{j["id"]}'
        rows += (
            f'<tr><td>{link}</td><td>{j["source"]}</td>'
            f"<td>{j['title']}</td><td>{j['author']}</td>"
            f'<td class="{j["status"]}">{j["status"]}</td>'
            f"<td>{(j['created_at'] or '')[:19]}</td>"
            f"<td>{(j['updated_at'] or '')[:19]}</td></tr>"
        )
    if not rows:
        rows = '<tr><td colspan="7">No jobs yet.</td></tr>'
    return (PAGE.replace("%%MODEL_STATUS%%", model_status())
                .replace("%%REPO%%", REPO)
                .replace("%%ROWS%%", rows))


@app.route("/healthz")
def healthz():
    return "ok"


if __name__ == "__main__":
    app.run(host=HOST, port=PORT)
