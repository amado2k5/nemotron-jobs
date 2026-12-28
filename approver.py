#!/usr/bin/env python3
"""Access approver — runs as the OWNER (not the nemotron user).

Watches the access_requests table: rows marked 'approved' (via the dashboard
or `sqlite3 ... status='approved'`) get their command executed under this
account, and the output is written back for the model to read via
check_request. Rows marked 'denied' are left for the model to see.
"""
import os
import sqlite3
import subprocess
import time
from datetime import datetime, timezone

DB_PATH = os.environ.get(
    "JOBS_DB", os.path.join(os.path.dirname(os.path.abspath(__file__)), "jobs.db")
)
POLL = 10


def run():
    print(f"approver watching {DB_PATH}", flush=True)
    while True:
        try:
            conn = sqlite3.connect(DB_PATH)
            rows = conn.execute(
                "SELECT id,command FROM access_requests WHERE status='approved'"
            ).fetchall()
            for rid, cmd in rows:
                print(f"[#{rid}] running: {cmd[:150]}", flush=True)
                try:
                    p = subprocess.run(
                        ["bash", "-lc", cmd],
                        capture_output=True, text=True, timeout=600,
                    )
                    out = (p.stdout or "") + (p.stderr or "")
                    out = out[-20000:] or f"(exit {p.returncode}, no output)"
                except subprocess.TimeoutExpired:
                    out = "(timed out after 600s)"
                conn.execute(
                    "UPDATE access_requests SET status='done', output=?,"
                    " updated_at=? WHERE id=?",
                    (out, datetime.now(timezone.utc).isoformat(), rid),
                )
                conn.commit()
            conn.close()
        except Exception as e:  # noqa: BLE001
            print(f"approver error: {e}", flush=True)
        time.sleep(POLL)


if __name__ == "__main__":
    run()
