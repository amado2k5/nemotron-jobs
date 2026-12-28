# nemotron-jobs

Job queue for a locally-hosted **NVIDIA Nemotron 3.5 Super VL 120B-A12B**
running on a MacBook Pro (M4 Max, 128GB unified memory).

## Submit a job

Open an issue, apply the `task` label, and write your request in the issue
body. The worker on the host machine picks it up within ~20 seconds, runs it
through the model, and posts the result as a comment.

| Label | Meaning |
| --- | --- |
| `task` | Queued — waiting for the worker |
| `in-progress` | The worker has claimed it |
| `done` | Result posted as a comment |
| `failed` | Worker hit an error (see comments) |
| `rejected` | Submitter isn't an authorized collaborator |

Only the repo owner and collaborators can run jobs. Ask the owner to add you:

```bash
gh api repos/amado2k5/nemotron-jobs/collaborators/YOUR_USERNAME -X PUT
```

## Status dashboard

The host machine serves a live dashboard at `http://<host-LAN-IP>:8787`
showing every job, its status, and model health. (Must be on the same
network or VPN as the host.)

## Runner components (host side)

- `worker.py` — polls this repo for `task` issues, calls the local
  llama-server OpenAI-compatible API, posts results back.
- `dashboard.py` — Flask status page reading the worker's SQLite job DB.
- `run.sh` — starts llama-server (GGUF on external storage), worker and
  dashboard together.

Model weights are **not** in this repo; they live on the host's external
drive (`unsloth/NVIDIA-Nemotron-3.5-Super-VL-120B-A12B-GGUF`, UD-Q4_K_XL).
