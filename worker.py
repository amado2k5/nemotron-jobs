#!/usr/bin/env python3
"""Nemotron job worker.

Polls a GitHub repo for open issues labeled `task`, claims them, runs the
request through the local llama-server (OpenAI-compatible API), and posts the
result back as an issue comment. Job state is mirrored to a SQLite DB that the
dashboard reads.

Issue lifecycle:  task -> in-progress -> done | failed | rejected
Authorization: only issues opened by the repo owner, members or collaborators
are processed. Anything else is labeled `rejected`.
"""
import os
import sqlite3
import sys
import threading
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

import requests

REPO = os.environ.get("NEMOTRON_REPO", "amado2k5/nemotron-jobs")
LLAMA_URL = os.environ.get("LLAMA_URL", "http://127.0.0.1:8080")
DB_PATH = os.environ.get("JOBS_DB", os.path.join(os.path.dirname(__file__), "jobs.db"))
POLL_SECONDS = int(os.environ.get("POLL_SECONDS", "20"))
MAX_TOKENS = int(os.environ.get("MAX_TOKENS", "8192"))
# Requests longer than this run one at a time; shorter ones run in parallel.
LARGE_REQUEST_CHARS = int(os.environ.get("LARGE_REQUEST_CHARS", "4000"))
MAX_PARALLEL_SMALL = int(os.environ.get("MAX_PARALLEL_SMALL", "3"))
ALLOWED_ASSOCIATIONS = {"OWNER", "MEMBER", "COLLABORATOR"}

_db_lock = threading.Lock()

TOKEN = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
if not TOKEN:
    import subprocess

    TOKEN = subprocess.check_output(["gh", "auth", "token"], text=True).strip()

API = "https://api.github.com"
HEADERS = {
    "Authorization": f"Bearer {TOKEN}",
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
}

SYSTEM_PROMPT = (
    "You are Nemotron, a helpful AI assistant running locally on the job "
    "owner's machine. Answer the request in the issue thoroughly and directly. "
    "If the request asks for code, return complete, runnable code."
)


def db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.execute(
        """CREATE TABLE IF NOT EXISTS jobs (
            issue_number INTEGER PRIMARY KEY,
            title TEXT,
            author TEXT,
            status TEXT,
            created_at TEXT,
            updated_at TEXT,
            error TEXT
        )"""
    )
    return conn


def upsert_job(conn, issue, status, error=None):
    with _db_lock:
        conn.execute(
            """INSERT INTO jobs (issue_number, title, author, status, created_at, updated_at, error)
               VALUES (?,?,?,?,?,?,?)
               ON CONFLICT(issue_number) DO UPDATE SET
                 status=excluded.status, updated_at=excluded.updated_at, error=excluded.error""",
            (
                issue["number"],
                issue["title"],
                issue["user"]["login"],
                status,
                issue["created_at"],
                datetime.now(timezone.utc).isoformat(),
                error,
            ),
        )
        conn.commit()


def set_labels(number, labels):
    requests.put(
        f"{API}/repos/{REPO}/issues/{number}/labels",
        headers=HEADERS,
        json={"labels": labels},
    ).raise_for_status()


def comment(number, body):
    requests.post(
        f"{API}/repos/{REPO}/issues/{number}/comments",
        headers=HEADERS,
        json={"body": body},
    ).raise_for_status()


def ask_model(prompt):
    r = requests.post(
        f"{LLAMA_URL}/v1/chat/completions",
        json={
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            "temperature": 1.0,
            "top_p": 0.95,
            "max_tokens": MAX_TOKENS,
            "stream": False,
        },
        timeout=3600,
    )
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"]


def model_ready():
    try:
        return requests.get(f"{LLAMA_URL}/health", timeout=5).status_code == 200
    except requests.RequestException:
        return False


def process_issue(conn, issue):
    n = issue["number"]
    author = issue["user"]["login"]
    assoc = issue.get("author_association", "NONE")
    print(f"[{n}] '{issue['title']}' by {author} ({assoc})", flush=True)

    if assoc not in ALLOWED_ASSOCIATIONS:
        comment(n, f"Sorry @{author}, only repo collaborators can submit jobs here.")
        set_labels(n, ["rejected"])
        upsert_job(conn, issue, "rejected")
        return

    set_labels(n, ["in-progress"])
    upsert_job(conn, issue, "in-progress")
    comment(n, "Picked up by the local Nemotron worker. Processing…")

    prompt = issue["title"]
    if issue.get("body"):
        prompt += "\n\n" + issue["body"]

    try:
        result = ask_model(prompt)
        comment(n, result[:65000] if result else "(empty response)")
        set_labels(n, ["done"])
        upsert_job(conn, issue, "done")
        print(f"[{n}] done", flush=True)
    except Exception as e:  # noqa: BLE001
        traceback.print_exc()
        comment(n, f"Job failed: `{e}`")
        set_labels(n, ["failed"])
        upsert_job(conn, issue, "failed", str(e))


def main():
    conn = db()
    print(f"Worker started. Repo={REPO} llama={LLAMA_URL}", flush=True)
    while True:
        try:
            if not model_ready():
                print("model not ready yet, waiting…", flush=True)
                time.sleep(POLL_SECONDS)
                continue
            r = requests.get(
                f"{API}/repos/{REPO}/issues",
                headers=HEADERS,
                params={"state": "open", "labels": "task", "per_page": 10},
                timeout=30,
            )
            r.raise_for_status()
            issues = [i for i in r.json() if "pull_request" not in i]

            def is_large(i):
                return len((i.get("body") or "") + i["title"]) > LARGE_REQUEST_CHARS

            small = [i for i in issues if not is_large(i)]
            large = [i for i in issues if is_large(i)]

            # Small requests run in parallel; large ones run one at a time so
            # a big generation doesn't starve everything else.
            with ThreadPoolExecutor(max_workers=MAX_PARALLEL_SMALL) as pool:
                list(pool.map(lambda i: process_issue(conn, i), small))
            for issue in large:
                process_issue(conn, issue)
        except Exception:
            traceback.print_exc()
        time.sleep(POLL_SECONDS)


if __name__ == "__main__":
    sys.exit(main())
