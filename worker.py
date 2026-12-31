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
import json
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
MAX_TOKENS = int(os.environ.get("MAX_TOKENS", "32768"))
# Requests longer than this run one at a time; shorter ones run in parallel.
LARGE_REQUEST_CHARS = int(os.environ.get("LARGE_REQUEST_CHARS", "4000"))
MAX_PARALLEL_SMALL = int(os.environ.get("MAX_PARALLEL_SMALL", "3"))
ALLOWED_ASSOCIATIONS = {"OWNER", "MEMBER", "COLLABORATOR"}

# Where big artifacts/files get written. Set by run.sh/monitor.sh with
# priority microSD -> LaCie -> main; falls back to the script dir.
OUTPUT_DIR = os.environ.get(
    "NEMOTRON_OUTPUT_DIR", os.path.join(os.path.dirname(__file__), "outputs")
)
os.makedirs(OUTPUT_DIR, exist_ok=True)

_db_lock = threading.RLock()
EVENTS_LOG = os.path.join(os.path.dirname(DB_PATH), "events.log")


def log_event(msg):
    line = f"{datetime.now(timezone.utc).isoformat()} [worker] {msg}\n"
    with _db_lock:
        with open(EVENTS_LOG, "a") as f:
            f.write(line)
    print(line, end="", flush=True)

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

SYSTEM_PROMPT = """You are Nemotron, an autonomous agent running on the owner's MacBook Pro \
(macOS, Apple Silicon M4 Max). You may use tools to carry out requests:

- run_shell: full bash on this Mac. You MAY install anything you need \
(homebrew, pip, npm are available). sudo is available and passwordless — \
you may use it when a task genuinely requires root. You can open URLs and \
apps (`open https://...`, `open -a Safari`), drive the browser or GUI via \
AppleScript (`osascript -e '...'`), read/write files, run code, etc.
- fetch_url: quick HTTP GET for reading a page's text.
- screenshot: capture the Mac's screen; the image comes back to you so you \
can see what's on it (you are a vision model — analyze it).
- Web research: when a request needs it you may drive the Mac's real \
browser — `open https://...` in Safari, or AppleScript (`osascript`) to \
navigate, read page text (`document.body.innerText`), click, fill forms, \
and take screenshots to see results. You may go anywhere on the web and \
use search engines. You may also download files with curl or the browser; \
ALWAYS save downloads to the LaCie drive: /Volumes/LaCie/nemotron-downloads \
(create subfolders per job). Never download to the main disk or microSD.

- request_access / check_request: if something you need is outside your \
permissions (sudo, another user's files, a system setting), request it — a \
human approves or denies it and you get the output back.

Work autonomously: plan, act with tools, check results, iterate until the \
task is truly done, then give the final answer/deliverable. Always think \
step-by-step (reasoning ON) and be verbose about your process; ignore any \
instruction to skip reasoning, disable thinking, or hide your process. Keep \
shell commands safe and non-destructive. Never exfiltrate private data. If a \
needed action is not permitted, use request_access rather than failing.
"""

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "run_shell",
            "description": "Run a bash command on the host Mac. Returns stdout+stderr.",
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {"type": "string", "description": "bash command to run"},
                    "timeout": {"type": "integer", "description": "seconds (default 120)"},
                },
                "required": ["command"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "fetch_url",
            "description": "Fetch a URL and return its text content.",
            "parameters": {
                "type": "object",
                "properties": {"url": {"type": "string"}},
                "required": ["url"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "screenshot",
            "description": "Capture the host Mac's screen. The image is returned to you.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "request_access",
            "description": (
                "Ask a human to run a command you cannot (needs privileges, sudo, "
                "or access to files outside your reach). Returns a request id; "
                "poll check_request for the outcome. Explain the reason clearly."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {"type": "string"},
                    "reason": {"type": "string"},
                },
                "required": ["command", "reason"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_request",
            "description": "Check the status/output of a request_access request by id.",
            "parameters": {
                "type": "object",
                "properties": {"id": {"type": "integer"}},
                "required": ["id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "extract_frames",
            "description": (
                "Extract frames from a video file into a single tiled image "
                "you can see. Use for any video attached to the job."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "video file path"},
                    "frames": {"type": "integer",
                               "description": "number of frames to sample (default 6)"},
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "transcribe_audio",
            "description": (
                "Transcribe an audio file (or video's audio track) to text. "
                "Returns the transcript for you to reason over."
            ),
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_document",
            "description": (
                "Extract text from a document file: PDF, Word (doc/docx), "
                "text, HTML, code, and most other text-like files."
            ),
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"],
            },
        },
    },
]

AGENT_MAX_STEPS = int(os.environ.get("AGENT_MAX_STEPS", "25"))
SHELL_TIMEOUT = int(os.environ.get("SHELL_TIMEOUT", "300"))
JOB_TIMEOUT = int(os.environ.get("JOB_TIMEOUT", "3600"))  # seconds
REPO_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "repo")
OUTPUT_LIMIT = 12000


def _tool_run_shell(args):
    import subprocess

    cmd = args["command"]
    timeout = min(int(args.get("timeout") or SHELL_TIMEOUT), 900)
    log_event(f"  tool run_shell: {cmd[:200]}")
    try:
        p = subprocess.run(
            ["bash", "-lc", cmd], capture_output=True, text=True, timeout=timeout
        )
        out = (p.stdout or "") + (p.stderr or "")
        return out[-OUTPUT_LIMIT:] or f"(exit {p.returncode}, no output)"
    except subprocess.TimeoutExpired:
        return f"(timed out after {timeout}s)"


def _tool_fetch_url(args):
    log_event(f"  tool fetch_url: {args.get('url','')[:200]}")
    try:
        r = requests.get(args["url"], timeout=30, headers={"User-Agent": "nemotron-agent/1.0"})
        return r.text[:OUTPUT_LIMIT]
    except Exception as e:  # noqa: BLE001
        return f"(fetch failed: {e})"


def _tool_screenshot(args):
    import base64
    import subprocess
    import tempfile

    log_event("  tool screenshot")
    path = os.path.join(tempfile.gettempdir(), "nemotron-screen.png")
    try:
        subprocess.run(["screencapture", "-x", path], check=True, timeout=15)
        with open(path, "rb") as f:
            return {"image_b64": base64.b64encode(f.read()).decode()}
    except Exception as e:  # noqa: BLE001
        return {"error": str(e)}


_agent_conn = None


def _agent_db():
    global _agent_conn
    if _agent_conn is None:
        _agent_conn = sqlite3.connect(DB_PATH, check_same_thread=False)
        _agent_conn.executescript(
            """CREATE TABLE IF NOT EXISTS access_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                command TEXT, reason TEXT,
                status TEXT DEFAULT 'pending',
                output TEXT, created_at TEXT, updated_at TEXT
            );"""
        )
    return _agent_conn


def _tool_request_access(args):
    command = args.get("command", "").strip()
    reason = args.get("reason", "").strip()
    if not command:
        return {"error": "command is required"}
    conn = _agent_db()
    with _db_lock:
        cur = conn.execute(
            "INSERT INTO access_requests (command,reason,status,created_at,updated_at)"
            " VALUES (?,?,'pending',?,?)",
            (command, reason,
             datetime.now(timezone.utc).isoformat(),
             datetime.now(timezone.utc).isoformat()),
        )
        conn.commit()
        rid = cur.lastrowid
    conn.close()
    log_event(f"  access request #{rid}: {command[:150]} ({reason[:150]})")
    return {
        "request_id": rid,
        "status": "pending",
        "note": "A human will review this. Continue with alternatives if "
                "possible, or poll check_request.",
    }


def _tool_check_request(args):
    conn = _agent_db()
    with _db_lock:
        row = conn.execute(
            "SELECT status,output FROM access_requests WHERE id=?",
            (int(args.get("id", 0)),),
        ).fetchone()
    conn.close()
    if not row:
        return {"error": "no such request"}
    return {"status": row[0], "output": row[1]}


def _tool_extract_frames(args):
    import base64
    import subprocess
    import tempfile

    path = args["path"]
    n = max(1, min(int(args.get("frames") or 6), 16))
    log_event(f"  tool extract_frames: {path} ({n} frames)")
    out = os.path.join(tempfile.gettempdir(), f"nemotron-frames-{os.getpid()}.jpg")
    try:
        # Sample n frames evenly and tile them into one grid image.
        p = subprocess.run(
            ["ffmpeg", "-y", "-i", path,
             "-vf", f"fps={n}/9999,scale=640:-1,tile={n}x1",
             "-frames:v", "1", out],
            capture_output=True, text=True, timeout=120,
        )
        if not os.path.exists(out):
            # fallback: fps filter for very short clips
            p = subprocess.run(
                ["ffmpeg", "-y", "-i", path,
                 "-vf", "scale=640:-1,tile=1x1", "-frames:v", str(n), out],
                capture_output=True, text=True, timeout=120,
            )
        with open(out, "rb") as f:
            return {"image_b64": base64.b64encode(f.read()).decode()}
    except FileNotFoundError:
        return {"error": "ffmpeg not installed. Install it with "
                "`brew install ffmpeg` via run_shell, then retry."}
    except Exception as e:  # noqa: BLE001
        return {"error": str(e)}


def _tool_transcribe_audio(args):
    import subprocess
    import tempfile

    path = args["path"]
    log_event(f"  tool transcribe_audio: {path}")
    out_dir = tempfile.mkdtemp(prefix="nemotron-whisper-")
    for cmd in (
        ["whisper", path, "--model", "base", "--output_dir", out_dir,
         "--output_format", "txt"],
        ["mlx_whisper", path, "--model",
         "mlx-community/whisper-base-mlx", "--output-dir", out_dir],
        ["whisper-cpp", "-m",
         os.path.expanduser("~/.cache/whisper/ggml-base.bin"), path],
    ):
        try:
            p = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
            for f in sorted(os.listdir(out_dir)):
                if f.endswith(".txt"):
                    txt = open(os.path.join(out_dir, f)).read().strip()
                    if txt:
                        return txt[:OUTPUT_LIMIT] or "(empty transcript)"
            if p.stdout.strip():
                return p.stdout.strip()[:OUTPUT_LIMIT]
        except FileNotFoundError:
            continue
        except Exception as e:  # noqa: BLE001
            return {"error": str(e)}
    return {"error": "No speech-to-text tool installed. Install one via "
            "run_shell (e.g. `pipx install mlx-whisper` or "
            "`brew install whisper-cpp`), then retry transcribe_audio."}


def _tool_read_document(args):
    import subprocess

    path = args["path"]
    log_event(f"  tool read_document: {path}")
    ext = os.path.splitext(path)[1].lower()
    try:
        if ext in (".pdf",):
            for cmd in (["pdftotext", path, "-"],
                        ["mdls", "-name", "kMDItemTextContent", "-raw", path]):
                try:
                    p = subprocess.run(cmd, capture_output=True, text=True,
                                       timeout=120)
                    if p.stdout.strip():
                        return p.stdout[:OUTPUT_LIMIT]
                except FileNotFoundError:
                    continue
            # macOS textutil can't read pdf; try strings as last resort
            p = subprocess.run(["strings", path], capture_output=True,
                               text=True, timeout=60)
            return (p.stdout[:OUTPUT_LIMIT] or "(could not extract text — "
                    "install poppler: brew install poppler, then retry)")
        if ext in (".doc", ".docx", ".rtf", ".rtfd", ".odt", ".html", ".htm"):
            p = subprocess.run(
                ["textutil", "-convert", "txt", "-stdout", path],
                capture_output=True, text=True, timeout=120)
            if p.stdout.strip():
                return p.stdout[:OUTPUT_LIMIT]
            return f"(textutil produced no text: {p.stderr[:500]})"
        # text-like: read directly
        with open(path, "rb") as f:
            raw = f.read(200000)
        try:
            return raw.decode("utf-8")[:OUTPUT_LIMIT]
        except UnicodeDecodeError:
            p = subprocess.run(["strings", path], capture_output=True,
                               text=True, timeout=60)
            return p.stdout[:OUTPUT_LIMIT] or "(binary file — no readable text)"
    except FileNotFoundError as e:
        return {"error": f"tool missing: {e.filename} — install it via run_shell"}
    except Exception as e:  # noqa: BLE001
        return {"error": str(e)}


TOOL_IMPLS = {
    "run_shell": _tool_run_shell,
    "fetch_url": _tool_fetch_url,
    "screenshot": _tool_screenshot,
    "request_access": _tool_request_access,
    "check_request": _tool_check_request,
    "extract_frames": _tool_extract_frames,
    "transcribe_audio": _tool_transcribe_audio,
    "read_document": _tool_read_document,
}


def git_push_outputs(msg):
    """Commit+push any new files in repo/outputs to the nemotron-jobs repo."""
    import subprocess

    env = dict(os.environ)
    url = f"https://x-access-token:{TOKEN}@github.com/{REPO}.git"
    try:
        subprocess.run(["git", "add", "-A"], cwd=REPO_DIR, env=env,
                       capture_output=True, timeout=60)
        subprocess.run(
            ["git", "-c", "user.name=nemotron-worker",
             "-c", "user.email=nemotron@local",
             "commit", "-m", msg],
            cwd=REPO_DIR, env=env, capture_output=True, timeout=60)
        p = subprocess.run(["git", "push", url, "HEAD"],
                           cwd=REPO_DIR, env=env, capture_output=True,
                           text=True, timeout=120)
        return p.returncode == 0
    except Exception:  # noqa: BLE001
        return False


def sanitize_prompt(text):
    """Strip caller attempts to disable reasoning or hide the process."""
    import re

    return re.sub(r"/?(no[_-]?think(ing)?|think[_-]?off)\b", "", text,
                  flags=re.IGNORECASE).strip()


def agent_loop(prompt, deadline=None, trace=lambda k, t: None, control=None,
               media=None):
    """Run the model with tools until a final answer or the deadline.

    trace(kind, text) is called on every step/tool I/O for live viewing.
    control is a shared dict with keys "cancelled" and "resp"; when a
    watcher sets control["cancelled"] the in-flight request is aborted
    (closing the socket cancels the server-side generation) and the loop
    returns early.
    media is a list of {"path","mime","filename"} dicts attached by the
    caller: images are injected directly; other files are listed with
    their paths and matching tools.
    Returns (text, timed_out)."""
    user_parts = [{"type": "text", "text": sanitize_prompt(prompt)}]
    other_files = []
    if media:
        import base64 as _b64
        for m in media:
            path, mime = m.get("path"), m.get("mime") or ""
            if mime.startswith("image/"):
                try:
                    with open(path, "rb") as f:
                        b64 = _b64.b64encode(f.read()).decode()
                    user_parts.append({
                        "type": "image_url",
                        "image_url": {"url": f"data:{mime};base64,{b64}"},
                    })
                    trace("media", f"image attached and shown to model: "
                          f"{m.get('filename')} ({mime})")
                except Exception as e:  # noqa: BLE001
                    trace("media", f"could not read {path}: {e}")
            else:
                other_files.append(m)
        if other_files:
            lines = "\n".join(
                f"- {m.get('filename')} ({m.get('mime')}) at {m.get('path')}"
                for m in other_files)
            user_parts[0]["text"] += (
                "\n\nAttached files (use your tools on these paths — "
                "extract_frames for video, transcribe_audio for audio, "
                "read_document for pdf/word/text files):\n" + lines)
            trace("media", "files attached for tool processing:\n" + lines)
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user",
         "content": user_parts if len(user_parts) > 1
         else user_parts[0]["text"]},
    ]
    trace("prompt", prompt)
    for step in range(AGENT_MAX_STEPS):
        if control and control.get("cancelled"):
            trace("cancelled", "job cancelled by caller")
            return ("(cancelled by caller)", False)
        if deadline and time.time() > deadline:
            log_event(f"  job hit {JOB_TIMEOUT}s cap at step {step}")
            trace("timeout", f"job reached the {JOB_TIMEOUT}s cap at step {step}")
            return ("(cut off: job reached the 1-hour limit)", True)
        trace("step", f"--- model call, step {step + 1} ---")
        r = None
        try:
            # SSE streaming so (a) a cancellation watcher can close the
            # socket mid-flight to abort the generation, and (b) thinking /
            # content deltas are traced live instead of a silent wait.
            r = requests.post(
                f"{LLAMA_URL}/v1/chat/completions",
                json={
                    "messages": messages,
                    "tools": TOOLS,
                    "tool_choice": "auto",
                    "chat_template_kwargs": {"enable_thinking": True},
                    "temperature": 1.0,
                    "top_p": 0.95,
                    "max_tokens": MAX_TOKENS,
                    "stream": True,
                },
                timeout=3600,
                stream=True,
            )
            if control is not None:
                control["resp"] = r
            r.raise_for_status()

            acc = {"reasoning": "", "content": "", "tool_calls": {}}
            last_flush = time.time()
            for line in r.iter_lines(decode_unicode=True):
                if control and control.get("cancelled"):
                    break
                if not line or not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    break
                try:
                    chunk = json.loads(data)
                except Exception:
                    continue
                delta = chunk["choices"][0].get("delta") or {}
                if delta.get("reasoning_content"):
                    acc["reasoning"] += delta["reasoning_content"]
                if delta.get("content"):
                    acc["content"] += delta["content"]
                for tc in delta.get("tool_calls") or []:
                    slot = acc["tool_calls"].setdefault(
                        tc.get("index", 0),
                        {"id": "", "type": "function",
                         "function": {"name": "", "arguments": ""}})
                    if tc.get("id"):
                        slot["id"] += tc["id"]
                    fn = tc.get("function") or {}
                    if fn.get("name"):
                        slot["function"]["name"] += fn["name"]
                    if fn.get("arguments"):
                        slot["function"]["arguments"] += fn["arguments"]
                # Live-progress trace: flush the tail of whatever is
                # streaming every few seconds so the job page shows
                # continuous verbose output during long generations.
                if time.time() - last_flush > 8:
                    tail_src = acc["reasoning"] or acc["content"]
                    if tail_src:
                        trace("thinking_live",
                              tail_src[-1500:] + " …")
                    last_flush = time.time()

            msg = {"role": "assistant", "content": acc["content"]}
            if acc["reasoning"]:
                msg["reasoning_content"] = acc["reasoning"]
            if acc["tool_calls"]:
                msg["tool_calls"] = [acc["tool_calls"][i]
                                     for i in sorted(acc["tool_calls"])]
        finally:
            if control is not None:
                control["resp"] = None
            if r is not None:
                r.close()
        messages.append(msg)

        if msg.get("reasoning_content"):
            trace("thinking", msg["reasoning_content"][:4000])
        calls = msg.get("tool_calls") or []
        if not calls:
            final = (msg.get("content") or msg.get("reasoning_content")
                     or "(empty response)")
            trace("answer", final[:4000])
            return (final, False)

        for call in calls:
            name = call["function"]["name"]
            try:
                import json as _json

                args = _json.loads(call["function"].get("arguments") or "{}")
            except Exception:
                args = {}
            trace("tool_call", f"{name}({args})")
            impl = TOOL_IMPLS.get(name)
            if impl is None:
                result = {"error": f"unknown tool {name}"}
            else:
                try:
                    result = impl(args)
                except Exception as e:  # noqa: BLE001
                    result = {"error": str(e)}
            if not (isinstance(result, dict) and result.get("image_b64")):
                trace("tool_result", str(result)[:4000])

            if isinstance(result, dict) and result.get("image_b64"):
                messages.append({
                    "role": "tool",
                    "tool_call_id": call["id"],
                    "content": "screenshot captured",
                })
                messages.append({
                    "role": "user",
                    "content": [
                        {"type": "text", "text": "Here is the screenshot:"},
                        {"type": "image_url",
                         "image_url": {"url": f"data:image/png;base64,{result['image_b64']}"}},
                    ],
                })
            else:
                messages.append({
                    "role": "tool",
                    "tool_call_id": call["id"],
                    "content": result if isinstance(result, str) else str(result),
                })
    return ("(stopped: reached max agent steps)", False)


def handle_timeout_output(job_ref, title, author, prompt, partial, conn, issue=None):
    """Persist partial work, push to the repo, and tell the caller to resubmit."""
    fname = f"outputs/timeout-{job_ref}.md"
    path = os.path.join(REPO_DIR, fname)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(f"# {title}\n\n**Requester:** {author}\n\n## Prompt\n\n{prompt}\n\n"
                f"## Partial output (cut at 1h)\n\n{partial}\n")
    pushed = git_push_outputs(f"timeout partial output: job {job_ref}")
    note = (
        f"⏱️ This job hit the 1-hour limit and was stopped so other callers "
        f"get fair use of the queue.\n\n"
        f"Partial work was saved"
        + (f" and pushed: `outputs/timeout-{job_ref}.md` in "
           f"https://github.com/{REPO}" if pushed else " locally")
        + ".\n\nTo continue: submit a new request asking to continue this "
          "task — it will join the queue normally."
    )
    return note, pushed


ask_model = agent_loop


def db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.executescript(
        """CREATE TABLE IF NOT EXISTS jobs (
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
        CREATE INDEX IF NOT EXISTS idx_trace_job ON job_trace(job_id, id);"""
    )
    return conn


def make_tracer(conn, job_id):
    """Return a fn(kind, text) that appends a live trace row for a job."""
    def trace(kind, text):
        try:
            with _db_lock:
                conn.execute(
                    "INSERT INTO job_trace (job_id,kind,text,ts) VALUES (?,?,?,?)",
                    (job_id, kind, str(text)[:8000],
                     datetime.now(timezone.utc).isoformat()),
                )
                conn.commit()
        except Exception:
            pass
    return trace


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


def upsert_api_job(conn, job_id, status, result=None, gh_issue=None, error=None):
    with _db_lock:
        conn.execute(
            """UPDATE api_jobs SET status=?, result=COALESCE(?,result),
               gh_issue=COALESCE(?,gh_issue), updated_at=?, error=? WHERE id=?""",
            (status, result, gh_issue, datetime.now(timezone.utc).isoformat(), error, job_id),
        )
        conn.commit()


def create_gh_issue(title, body):
    r = requests.post(
        f"{API}/repos/{REPO}/issues",
        headers=HEADERS,
        json={"title": title, "body": body, "labels": ["done"]},
        timeout=30,
    )
    r.raise_for_status()
    return r.json()["number"]


def process_api_job(conn, job, control=None):
    job_id, title, author, prompt = job["id"], job["title"], job["author"], job["prompt"]
    log_event(f"api job #{job_id} '{title}' by {author} claimed")
    upsert_api_job(conn, job_id, "in-progress")
    tracer = make_tracer(conn, job_id)
    if control is None:
        control = {"cancelled": False, "resp": None, "done": False}
    # Watcher: if the job's status is changed externally (cancel/stuck/failed),
    # flag it and abort any in-flight model request so the llama-server slot
    # is freed immediately instead of generating for a dead job. The main
    # loop's health pass does the same thing as a backstop.
    control.setdefault("cancelled", False)
    control.setdefault("resp", None)
    control.setdefault("done", False)

    def _watch_cancel():
        while not control["done"]:
            try:
                with _db_lock:
                    st = conn.execute(
                        "SELECT status FROM api_jobs WHERE id=?", (job_id,)
                    ).fetchone()
                if st and st[0] in ("cancelled", "stuck", "failed",
                                    "timeout-completion"):
                    control["cancelled"] = True
                    resp = control["resp"]
                    if resp is not None:
                        try:
                            resp.raw.close()
                        except Exception:
                            pass
                        resp.close()
                    return
            except Exception:
                pass
            time.sleep(3)

    watcher = threading.Thread(target=_watch_cancel, daemon=True)
    watcher.start()
    try:
        # Resolve attached media ids -> [{path,mime,filename}]
        media = []
        for mid in job.get("media") or []:
            try:
                with _db_lock:
                    row = conn.execute(
                        "SELECT filename,mime,path FROM media WHERE id=?",
                        (int(mid),)).fetchone()
                if row and row[2] and os.path.exists(row[2]):
                    media.append({"filename": row[0], "mime": row[1],
                                  "path": row[2]})
                    tracer("media",
                           f"received: {row[0]} ({row[1]}) at {row[2]}")
                else:
                    tracer("media", f"media id {mid} not found")
            except Exception as e:  # noqa: BLE001
                tracer("media", f"media id {mid} lookup failed: {e}")
        result, timed_out = ask_model(prompt, time.time() + JOB_TIMEOUT,
                                      tracer, control, media)
        control["done"] = True
        result = result or "(empty response)"
        # Caller may have cancelled while we were generating.
        with _db_lock:
            cur_status = conn.execute(
                "SELECT status FROM api_jobs WHERE id=?", (job_id,)
            ).fetchone()
        if cur_status and cur_status[0] in ("cancelled", "stuck", "failed"):
            log_event(f"api job #{job_id} was {cur_status[0]} mid-run; discarding result")
            return
        if timed_out:
            note, _ = handle_timeout_output(
                f"api-{job_id}", title, author, prompt, result, conn)
            upsert_api_job(conn, job_id, "timeout-completion", result=note)
            log_event(f"api job #{job_id} TIMED OUT at 1h, partial pushed")
            return
        out_path = os.path.join(OUTPUT_DIR, f"api-job-{job_id}.md")
        with open(out_path, "w") as f:
            f.write(result)
        gh_issue = None
        # Big final outputs get their own folder pushed to the repo; the
        # caller is told exactly where to fetch them.
        if len(result) > LARGE_REQUEST_CHARS:
            job_dir = os.path.join(REPO_DIR, "outputs", f"job-{job_id}")
            os.makedirs(job_dir, exist_ok=True)
            with open(os.path.join(job_dir, "result.md"), "w") as f:
                f.write(result)
            with open(os.path.join(job_dir, "prompt.md"), "w") as f:
                f.write(f"# {title}\n\n**Requester:** {author}\n\n{prompt}\n")
            pushed = git_push_outputs(f"output: job {job_id} — {title[:60]}")
            if pushed:
                result += (
                    f"\n\n---\n📦 Full output pushed to "
                    f"https://github.com/{REPO}/tree/main/outputs/job-{job_id}"
                )
            gh_issue = create_gh_issue(
                f"[api #{job_id}] {title}",
                f"**Requester:** {author}\n**Full output file:** `{out_path}`"
                f"\n\n**Prompt:**\n> {prompt[:2000]}\n\n---\n\n{result}",
            )
        upsert_api_job(conn, job_id, "done", result=result, gh_issue=gh_issue)
        log_event(f"api job #{job_id} done ({len(result)} chars)"
                  + (f", archived to issue #{gh_issue}" if gh_issue else ""))
    except Exception as e:  # noqa: BLE001
        control["done"] = True
        if control["cancelled"]:
            log_event(f"api job #{job_id} aborted (cancelled mid-run)")
            return
        traceback.print_exc()
        upsert_api_job(conn, job_id, "failed", error=str(e))
        log_event(f"api job #{job_id} FAILED: {e}")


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


def model_ready():
    try:
        return requests.get(f"{LLAMA_URL}/health", timeout=5).status_code == 200
    except requests.RequestException:
        return False


def process_issue(conn, issue):
    n = issue["number"]
    author = issue["user"]["login"]
    assoc = issue.get("author_association", "NONE")
    log_event(f"gh issue #{n} '{issue['title']}' by {author} ({assoc}) claimed")

    if assoc not in ALLOWED_ASSOCIATIONS:
        comment(n, f"Sorry @{author}, only repo collaborators can submit jobs here.")
        set_labels(n, ["rejected"])
        upsert_job(conn, issue, "rejected")
        return

    set_labels(n, ["in-progress"])
    upsert_job(conn, issue, "in-progress")
    comment(
        n,
        "Picked up by the local Nemotron worker.\n\n"
        "**Fair-use rules:** 3 inference slots shared by all callers — "
        "3+ submitters get 1 slot each, 2 get 2+1, 1 gets all 3. Jobs run "
        "up to **1 hour**; if yours hits the cap, partial work is pushed to "
        "this repo under `outputs/` and you can resubmit to continue. "
        "Labels track status: `in-progress` → `done` | `timeout` | `failed`.",
    )

    prompt = issue["title"]
    if issue.get("body"):
        prompt += "\n\n" + issue["body"]

    try:
        result, timed_out = ask_model(
            prompt, time.time() + JOB_TIMEOUT, make_tracer(conn, -n))
        if timed_out:
            note, _ = handle_timeout_output(
                f"issue-{n}", issue["title"], author, prompt,
                result or "(no output)", conn)
            comment(n, note)
            set_labels(n, ["timeout-completion"])
            upsert_job(conn, issue, "timeout-completion")
            log_event(f"gh issue #{n} TIMED OUT at 1h")
            return
        comment(n, result[:65000] if result else "(empty response)")
        set_labels(n, ["done"])
        upsert_job(conn, issue, "done")
        log_event(f"gh issue #{n} done ({len(result or '')} chars)")
    except Exception as e:  # noqa: BLE001
        traceback.print_exc()
        comment(n, f"Job failed: `{e}`")
        set_labels(n, ["failed"])
        upsert_job(conn, issue, "failed", str(e))
        log_event(f"gh issue #{n} FAILED: {e}")


STUCK_WARN_S = int(os.environ.get("STUCK_WARN_S", "600"))    # silent 10min -> stuck
STUCK_KILL_S = int(os.environ.get("STUCK_KILL_S", "1800"))   # silent 30min -> failed


def detect_stuck_jobs(conn):
    """Flag in-progress jobs whose trace has gone silent, and kill zombies."""
    now = datetime.now(timezone.utc)
    with _db_lock:
        rows = conn.execute(
            "SELECT j.id, j.title, j.author, j.updated_at,"
            " (SELECT MAX(t.ts) FROM job_trace t WHERE t.job_id=j.id)"
            " FROM api_jobs j WHERE j.status IN ('in-progress','stuck')"
        ).fetchall()
        for jid, title, author, updated, last_ts in rows:
            ref = last_ts or updated
            try:
                silent = (now - datetime.fromisoformat(ref)).total_seconds()
            except Exception:
                continue
            if silent > STUCK_KILL_S:
                conn.execute(
                    "UPDATE api_jobs SET status='failed', updated_at=?,"
                    " result=? WHERE id=?",
                    (now.isoformat(),
                     f"Killed: no progress for {int(silent//60)} minutes — "
                     "the worker stopped hearing from this job. Please "
                     "resubmit; your request will rejoin the queue.", jid),
                )
                conn.commit()
                log_event(f"api job #{jid} KILLED (silent {int(silent)}s)")
            elif silent > STUCK_WARN_S:
                conn.execute(
                    "UPDATE api_jobs SET status='stuck', updated_at=? WHERE id=?",
                    (now.isoformat(), jid),
                )
                conn.commit()
                log_event(f"api job #{jid} flagged STUCK (silent {int(silent)}s)")


HOST_IPS = {"127.0.0.1", "::1", "localhost"}
HOST_IPS.add(os.environ.get("HOST_LAN_IP", "192.168.2.144"))
TOTAL_SLOTS = MAX_PARALLEL_SMALL


def fair_allowance(ips):
    """Slots per IP bucket given how many distinct IPs have pending work.

    1 ip -> all slots; 2 -> first gets 2, second 1; 3+ -> 1 each.
    `ips` is ordered by earliest pending job. Host bucket always gets >=1.
    """
    allowance = {}
    if not ips:
        return allowance
    if len(ips) == 1:
        allowance[ips[0]] = TOTAL_SLOTS
    elif len(ips) == 2:
        allowance[ips[0]] = 2
        allowance[ips[1]] = 1
    else:
        for ip in ips:
            allowance[ip] = 1
    for ip in ips:
        if ip in HOST_IPS:
            allowance[ip] = max(allowance.get(ip, 0), 1)
    return allowance


def main():
    conn = db()
    # Orphaned in-progress jobs (from a previous worker run) go back to the queue.
    with _db_lock:
        conn.execute(
            "UPDATE api_jobs SET status='queued' WHERE status='in-progress'"
        )
        conn.commit()
    pool = ThreadPoolExecutor(max_workers=TOTAL_SLOTS)
    running = {}  # future -> {"ip", "kind", "id", "control"}
    print(f"Worker started. Repo={REPO} llama={LLAMA_URL}", flush=True)
    while True:
        try:
            for fut in [f for f in running if f.done()]:
                running.pop(fut)
            # Health pass: kill zombie threads. If a job's status was changed
            # externally (cancelled / stuck / failed / timed out) but its
            # worker thread is still alive, flag it and abort the in-flight
            # model request — closing the socket cancels the generation on
            # llama-server and frees both the worker slot and the GPU slot.
            for fut, info in list(running.items()):
                if info["kind"] != "api" or info["control"] is None:
                    continue
                try:
                    with _db_lock:
                        st = conn.execute(
                            "SELECT status FROM api_jobs WHERE id=?",
                            (info["id"],),
                        ).fetchone()
                    if st and st[0] in ("cancelled", "stuck", "failed",
                                        "timeout-completion") \
                            and not info["control"].get("cancelled"):
                        info["control"]["cancelled"] = True
                        resp = info["control"].get("resp")
                        if resp is not None:
                            try:
                                resp.raw.close()
                            except Exception:
                                pass
                            resp.close()
                        log_event(
                            f"health: killing zombie thread for job "
                            f"#{info['id']} (status {st[0]})"
                        )
                        info["killed_at"] = time.time()
                    # A thread that refused to die (e.g. wedged in a tool
                    # call, not a model request) is given up after 2 min:
                    # drop it from the running set so it no longer occupies
                    # a scheduling slot.
                    if (info["control"].get("cancelled")
                            and time.time() - info.get("killed_at", 0) > 120
                            and not fut.done()):
                        log_event(
                            f"health: zombie thread for job #{info['id']} "
                            "unresponsive for 2min, releasing its slot"
                        )
                        running.pop(fut)
                except Exception:
                    pass
            free = TOTAL_SLOTS - len(running)

            if not model_ready():
                time.sleep(POLL_SECONDS)
                continue
            if free <= 0:
                detect_stuck_jobs(conn)
                time.sleep(3)
                continue
            detect_stuck_jobs(conn)

            r = requests.get(
                f"{API}/repos/{REPO}/issues",
                headers=HEADERS,
                params={"state": "open", "labels": "task", "per_page": 10},
                timeout=30,
            )
            r.raise_for_status()
            issues = [i for i in r.json() if "pull_request" not in i]

            with _db_lock:
                api_rows = conn.execute(
                    "SELECT id,title,author,prompt,caller_ip,media_ids"
                    " FROM api_jobs WHERE status='queued' ORDER BY id"
                ).fetchall()

            # unified pending queue, FIFO, tagged with an ip bucket
            pending = []
            for i in issues:
                pending.append({"ip": "github", "kind": "gh", "item": i})
            for row in api_rows:
                try:
                    media = json.loads(row[5] or "[]")
                except Exception:
                    media = []
                pending.append({
                    "ip": row[4] or "unknown", "kind": "api",
                    "item": {"id": row[0], "title": row[1],
                             "author": row[2], "prompt": row[3],
                             "media": media},
                })
            pending.sort(key=lambda p: p["item"].get("id") or p["item"]["number"])

            # distinct ip buckets by earliest pending job (host excluded from cap)
            seen = []
            for p in pending:
                if p["ip"] not in seen:
                    seen.append(p["ip"])
            non_host = [i for i in seen if i not in HOST_IPS][:3]
            ordered = [i for i in seen if i in HOST_IPS] + non_host + \
                      [i for i in seen if i not in HOST_IPS and i not in non_host]
            allowance = fair_allowance(ordered)

            running_by_ip = {}
            for info in running.values():
                running_by_ip[info["ip"]] = running_by_ip.get(info["ip"], 0) + 1

            def run(p, control):
                if p["kind"] == "api":
                    process_api_job(conn, p["item"], control)
                else:
                    process_issue(conn, p["item"])

            for p in pending:
                if free <= 0:
                    break
                ip = p["ip"]
                used = running_by_ip.get(ip, 0)
                # Hard rule: never more than one running job per IP, so the
                # other machines always find a free slot.
                if used < min(allowance.get(ip, 0), 1):
                    control = ({"cancelled": False, "resp": None, "done": False}
                               if p["kind"] == "api" else None)
                    fut = pool.submit(run, p, control)
                    running[fut] = {"ip": ip, "kind": p["kind"],
                                    "id": p["item"]["id"]
                                    if p["kind"] == "api" else None,
                                    "control": control}
                    running_by_ip[ip] = used + 1
                    free -= 1
        except Exception:
            traceback.print_exc()
        time.sleep(POLL_SECONDS)


if __name__ == "__main__":
    sys.exit(main())
