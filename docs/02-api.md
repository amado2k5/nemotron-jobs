# REST API Reference

Base URL: `http://192.168.2.144:8787`

## Jobs

### `POST /api/jobs`
Submit a job. Body:

```json
{
  "title": "...", "prompt": "...", "author": "you",
  "machine": "<hostname>", "ip": "<your LAN IP>",
  "media": [1, 2]
}
```

`machine` and `ip` are **required** (macOS: `scutil --get LocalHostName`,
`ipconfig getifaddr en0`). The server also records the real source IP.

**Rules enforced at submission:**
- ONE active job per IP — a second POST while `queued`/`in-progress`
  returns `429` with the blocking job id.
- Jobs cap at 1 hour → `timeout-completion`, partial work pushed to
  `outputs/timeout-api-<id>.md`; resubmit to continue.

Response includes `id`, `live_trace` URL, and an `info` string describing
all rules and endpoints.

### `GET /api/jobs` · `GET /api/jobs/<id>` · `GET /api/jobs/<id>/result`
List jobs / job detail (includes `media` attachments with URLs) / final
result when `done`.

### `POST /api/jobs/<id>/cancel`
Cancel. Only the submitting IP (or the host) may cancel. Mid-run cancels
abort the in-flight model request immediately — the GPU slot is freed.

### `POST /api/jobs/<id>/ask` — body `{"question": "..."}`
Ask Nemotron about this job. The model sees the job's live trace and
replies inline (takes a minute or two — it thinks first).

### `GET /api/jobs/<id>/trace`
Raw live trace rows `{id, kind, text, ts, ts_est}`. Kinds: `prompt`,
`media`, `step`, `thinking`, `thinking_live`, `tool_call`, `tool_result`,
`answer`, `timeout`, `cancelled`, `status_question`, `status_reply`.

## Media

### `POST /api/media`
Upload any file. Multipart field `file`, or JSON
`{"b64": "...", "filename": "...", "mime": "..."}`.
Returns `{"id", "url", "mime", "size", "kind"}`; pass the id(s) in the
job's `media` list.

| Uploaded type | How the model gets it |
|---|---|
| `image/*` | Injected into the conversation — seen natively |
| `video/*` | `extract_frames` tool → ffmpeg-sampled frame grid image |
| `audio/*` | `transcribe_audio` tool → whisper transcript |
| pdf/doc/docx/rtf/html/text/code | `read_document` tool → extracted text |
| anything else | file path + `run_shell` — agent chooses |

### `GET /media/<id>` — serves the uploaded bytes.

## Status & pages

- `GET /` — dashboard (auto-refresh). Job rows link to live pages.
- `GET /job/<id>` — live verbose trace page, 3 s refresh, EST times.
- `GET /healthz`, `GET /api/requests` — health / pending access requests.
- `POST /api/requests/<id>/approve|deny` — human escalation decisions.

## Devin remote inbox

- `POST /api/inbox` — `{"message","safeword","machine"}` → message for the
  operator AI. Safe word required (`Halal2026`, env `DEVIN_SAFEWORD`) →
  401 otherwise. Returns `{"id","status":"pending"}`.
- `GET /api/inbox`, `GET /api/inbox/<id>` — read messages + replies.
- `POST /api/inbox/<id>/reply` — Devin writes the reply back
  (`status: answered`); sender polls `/api/inbox/<id>` for it.
