# Nemotron Job Service — Architecture

A self-hosted **NVIDIA Nemotron 3.5 Super VL 120B-A12B** running on a
MacBook Pro (M4 Max, 128 GB unified memory), exposed as a LAN job service
with fair-use scheduling, live per-job tracing, and an agentic tool loop.

## Components

| Component | Process | Runs as | Purpose |
|---|---|---|---|
| `llama-server` | llama.cpp HTTP server | `nemotron` | Serves the model on `http://127.0.0.1:8080` |
| `worker.py` | Python daemon | `nemotron` | Polls queues, runs the agent loop, pushes outputs |
| `dashboard.py` | Flask app | `nemotron` | REST API + web dashboard on `http://192.168.2.144:8787` |
| `approver.py` | Python daemon | owner user | Executes human-approved escalation commands |
| `monitor.sh` | Watchdog loop | owner user | Auto-starts/restarts all services |
| `jobs.db` | SQLite | shared | `api_jobs`, `jobs`, `job_trace`, `access_requests`, `media` |

## Model serving

- GGUF `UD-Q4_K_XL` (~84.5 GB, 3 shards) + `mmproj-BF16.gguf` vision
  projector, stored on microSD (`/Volumes/exmicroSD/models/`).
- Launch flags: `-ngl 99 -c 131072 --parallel 3 --cont-batching
  --context-shift --flash-attn on --cache-type-k q8_0 --cache-type-v q8_0`
- 43,776 tokens of context per slot, ~28 tok/s, 3 inference slots.
- GPU wired memory limit raised via `sudo sysctl
  iogpu.wired_limit_mb=114688` (per-session, resets on reboot).

## Privilege model

- Everything user-facing runs as the **non-admin `nemotron` user** — no
  sudo, home `/Users/nemotron/nemotron-runner`.
- `approver.py` runs as the owner and executes only commands the human
  marked `approved` (see access-escalation flow).
- A virtualenv inside the runner dir provides `requests` + `flask`.

## Storage priority

Outputs (`NEMOTRON_OUTPUT_DIR`) choose the first volume with >15 GB free:
microSD → LaCie → main disk. Large results also get pushed to this repo
under `outputs/job-<id>/`.
