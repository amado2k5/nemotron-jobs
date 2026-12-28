#!/usr/bin/env python3
"""Status dashboard for the Nemotron job runner.

Serves a self-refreshing page on 0.0.0.0:8787 listing all jobs from the
worker's SQLite DB, plus model/server health.
"""
import os
import sqlite3

import requests
from flask import Flask

REPO = os.environ.get("NEMOTRON_REPO", "amado2k5/nemotron-jobs")
LLAMA_URL = os.environ.get("LLAMA_URL", "http://127.0.0.1:8080")
DB_PATH = os.environ.get("JOBS_DB", os.path.join(os.path.dirname(__file__), "jobs.db"))
PORT = int(os.environ.get("DASHBOARD_PORT", "8787"))

app = Flask(__name__)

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
 .done{color:#3fb950}.in-progress{color:#d29922}.failed,.rejected{color:#f85149}
</style></head><body>
<h1>Nemotron job runner</h1>
<div class="model">model: <b>{model_status}</b> &middot; repo:
 <a href="https://github.com/{repo}">{repo}</a> &middot; submit: open an issue labeled
 <code>task</code></div>
<table><tr><th>#</th><th>Title</th><th>By</th><th>Status</th><th>Submitted</th><th>Updated</th></tr>
{rows}
</table></body></html>"""


def model_status():
    try:
        if requests.get(f"{LLAMA_URL}/health", timeout=3).status_code == 200:
            return '<span class="up">online</span>'
    except requests.RequestException:
        pass
    return '<span class="down">offline / loading</span>'


@app.route("/")
def index():
    rows = ""
    if os.path.exists(DB_PATH):
        conn = sqlite3.connect(DB_PATH)
        for n, title, author, status, created, updated in conn.execute(
            "SELECT issue_number,title,author,status,created_at,updated_at "
            "FROM jobs ORDER BY issue_number DESC LIMIT 200"
        ):
            rows += (
                f'<tr><td><a href="https://github.com/{REPO}/issues/{n}">#{n}</a></td>'
                f"<td>{title}</td><td>{author}</td>"
                f'<td class="{status}">{status}</td>'
                f"<td>{created[:19]}</td><td>{(updated or '')[:19]}</td></tr>"
            )
        conn.close()
    if not rows:
        rows = '<tr><td colspan="6">No jobs yet.</td></tr>'
    return PAGE.format(model_status=model_status(), repo=REPO, rows=rows)


@app.route("/healthz")
def healthz():
    return "ok"


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=PORT)
