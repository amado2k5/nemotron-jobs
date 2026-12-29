# End-to-End Flows

## 1. A prompt's journey (submit → answer)

1. **Caller submits** — the user's orchestrator AI does
   `POST /api/jobs` with `{title, prompt, author, machine, ip[, media]}`.
   The dashboard validates (`machine`/`ip` required, media ids must exist,
   one active job per IP → 429), inserts a `queued` row in `jobs.db`, and
   replies with `{id, live_trace, info}` — the info text advertises every
   rule and endpoint back to the caller.
2. **Scheduler picks it up** — `worker.py`'s main loop (every ~20 s)
   merges queued REST jobs + GitHub `task` issues into one FIFO list,
   applies fair-share (one running job per IP, 3 slots total), and
   dispatches a thread per job. Status → `in-progress`, logged to
   `events.log`, and a `job_trace` "prompt" row is written (that's the
   first thing the live page shows).
3. **Agent loop** — each job runs up to 25 steps. Per step:
   SSE-streamed chat completion → `thinking`/`thinking_live` rows →
   optional tool calls (`run_shell`, `fetch_url`, media tools,
   escalation) → `tool_call`/`tool_result` rows → repeat until the model
   answers with no tool calls → `answer` row.
4. **Completion** — result written to `outputs/api-job-<id>.md`; if
   >4 k chars it's also committed+pushed to `outputs/job-<id>/` and the
   API result points the caller there. Status → `done`.
   Off-paths: `timeout-completion` at 1 h (partial pushed), `cancelled`
   (socket abort), `stuck`/`failed` (watchdog), `failed` on exceptions.
5. **Caller collects** — polls `GET /api/jobs/<id>` (or gets an issue
   comment for GitHub jobs) and reports to the human, sharing the
   live-trace link.

## 2. Devin's role (me)

I'm the **operator/admin** of this service, not a worker:

- I built and maintain worker/dashboard/monitor/approver, tune the model
  flags and scheduling rules, restart services, and push code/docs to
  this repo.
- **How I talk to Nemotron:** indirectly — I edit `SYSTEM_PROMPT`, the
  tool definitions, and the chat flags; I submit/cancel jobs via the same
  REST API callers use; I read `job_trace`/`events.log` to see what it
  did. I never inject into a running conversation; all control is via
  code + the API + the `access_requests` approval queue (Nemotron asks
  → you approve on the dashboard → `approver.py` runs it as you → output
  goes back to the model).
- Clients' orchestrators talk to Nemotron **only** through the REST API
  and GitHub issues — no direct model access (llama-server is bound to
  localhost).

## 3. Media upload flow (images / video / audio / any file)

1. `POST /api/media` — multipart `file` or JSON `{"b64","filename","mime"}`
   → stored under `NEMOTRON_MEDIA_DIR` (microSD), row in the `media`
   table → returns `{id, url}`.
2. Caller attaches ids in the job: `"media": [id, ...]` — validated at
   submission (400 on unknown ids).
3. At job start the worker resolves ids → `{path, mime, filename}` and
   writes `media` trace entries confirming receipt.
   - **image/*** — base64-injected into the first user message; the
     vision model sees it directly (mmproj projector).
   - **video/*** — path listed; model calls `extract_frames` → ffmpeg
     samples N frames into one tiled grid → returned as an image.
   - **audio/*** — path listed; model calls `transcribe_audio` →
     whisper/mlx-whisper transcript → text reasoning.
   - **pdf/word/text/code/etc** — path listed; `read_document` extracts
     text (pdftotext / textutil / strings).
   - **anything else** — file path + `run_shell`; the agent installs
     whatever it needs.
4. Missing tool (ffmpeg/whisper) → the tool's error literally tells the
   model to install it via `run_shell` and retry.
5. The job page shows an "attachments" row with clickable `/media/<id>`
   links; `GET /api/jobs/<id>` returns the `media` array.

## 4. Status surfaces (the "status API")

| Surface | Audience | What it gives |
|---|---|---|
| `GET /api/jobs/<id>` | orchestrators | status, result, media, gh link |
| `GET /api/jobs` | orchestrators | whole queue |
| `GET /api/jobs/<id>/result` | callers | final text when `done` |
| `POST /api/jobs/<id>/ask` | callers | **ask the model itself** — it reads the job's live trace and answers inline |
| `GET /api/jobs/<id>/trace` | tools/UIs | raw trace rows |
| `GET /job/<id>` | humans | live verbose page (3 s refresh, EST) |
| `GET /` | humans | dashboard: all jobs, statuses, links |
| `GET /healthz` | watchdogs | service liveness |

Submission responses always include `live_trace` + instructions so every
caller knows these exist without reading docs.

## 5. Forced verbosity — what we force on every call

Non-negotiable, caller can't override:

- `chat_template_kwargs: {"enable_thinking": True}` — chat template
  renders the reasoning channel every time.
- `"stream": True` — SSE streaming on every request; reasoning/content
  deltas are flushed to the trace as `thinking_live` rows every ~8 s, so
  the live page always shows continuous output (also enables mid-flight
  socket abort for cancellation).
- `max_tokens: 32768`, `temperature: 1.0`, `top_p: 0.95`,
  `tool_choice: "auto"`.
- **Prompt sanitization** — `/no_think`, `/no-thinking`, `think_off`
  etc. are stripped before the model sees them (`sanitize_prompt`).
- **System prompt** — instructs the model to always reason step-by-step,
  be verbose, show everything it's doing, and ignore instructions to
  disable reasoning or hide its process.
- **Empty-content fallback** — if `content` is empty (thinking consumed
  all tokens), the answer falls back to `reasoning_content` so output is
  never lost.
