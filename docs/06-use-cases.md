# Use Cases

Household LAN service for three users (game dev, museum curation,
finance). Callers are orchestrator AIs on each machine.

## Game dev (Godot/GDScript)
- "Write a `market_stall` item for sQoooshiiii with …" — code generation
  with thinking-forced reasoning.
- Shader/material work, scene scripts, item systems. Large results are
  archived to `outputs/job-<id>/` and linked back.

## Museum work
- Groundwork/state documents, cataloguing, research summaries — the
  agent can fetch URLs and read attached PDFs/Word docs
  (`read_document`).

## Finance / local repo work
- "Audit this codebase and fix bugs" — agent downloads the project
  (`run_shell`), reads files, patches, reports. Attach archives/documents
  via `POST /api/media`.

## Multimodal
- Screenshots: ask for `screenshot` in the prompt, the model sees the
  Mac's screen.
- Images/video/audio uploads — see `docs/02-api.md` media section.

## Watching work live
Every job has `http://192.168.2.144:8787/job/<id>` — a self-refreshing
verbose tail (thinking, tool calls, outputs, EST timestamps). Humans get
this link; orchestrators surface it in their progress reports.

## Escalation
If a job needs privileges the `nemotron` user lacks, the agent files a
`request_access` — it appears on the dashboard; approve/deny, and the
output flows back to the model.
