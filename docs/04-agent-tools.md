# The Agent Loop & Tools

Every job runs an agent loop (max `AGENT_MAX_STEPS`=25 steps, ~28 tok/s,
`MAX_TOKENS`=32768 per call). Each step the model may emit tool calls;
results are appended and it loops until a final answer.

| Tool | What it does |
|---|---|
| `run_shell` | Bash on the Mac as `nemotron` — installs (`brew`/`pip`/`npm`), file I/O, AppleScript, `open` URLs/apps. Max 900 s per call. |
| `fetch_url` | GET a URL, return text. |
| `screenshot` | Capture the Mac's screen — returned as an image the model sees. |
| `extract_frames` | Sample N frames from a video → one tiled image the model sees (needs ffmpeg; model can install it). |
| `transcribe_audio` | Speech→text via whisper / mlx-whisper / whisper-cpp; model installs one if missing. |
| `read_document` | Text from pdf (pdftotext/textutil/strings), Word/rtf/html (textutil), text files, `strings` fallback. |
| `request_access` | File an escalation request (command + reason) → human approves/denies on the dashboard. |
| `check_request` | Poll an escalation request's outcome. |

## Forced verbosity

- `enable_thinking: true` on every call; `/no_think` and similar
  directives are stripped from prompts.
- `"stream": true` always — thinking and output tokens stream into the
  live trace (`thinking_live` flushes every ~8 s).
- The system prompt requires step-by-step reasoning and forbids hiding
  its process.
