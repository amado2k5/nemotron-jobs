# Setup From Scratch — Step by Step

Reproduce the whole Nemotron job service on a fresh Apple-silicon Mac.
Target hardware: M4 Max / 128 GB unified memory (any Mac that can fit the
model in wired GPU memory works; smaller Macs need a smaller GGUF quant).

## 1. Storage & GPU memory

1. Put the model on fast external storage if the main disk is tight —
   we use a microSD at `/Volumes/exmicroSD`.
   `mkdir -p /Volumes/exmicroSD/models/nemotron-3.5-super-vl`
2. Raise the GPU wired-memory limit so Metal can map ~87 GB:
   `sudo sysctl iogpu.wired_limit_mb=114688`
   (per-session — resets on reboot; monitor.sh re-applies it).
3. Grant passwordless sudo to your own user (needed for the sysctl):
   `echo "$USER ALL=(ALL) NOPASSWD: ALL" | sudo tee /etc/sudoers.d/nemotron
   && sudo chmod 440 /etc/sudoers.d/nemotron`

## 2. Download the model

```
hf download unsloth/NVIDIA-Nemotron-3.5-Super-VL-120B-A12B-GGUF \
  UD-Q4_K_XL/* mmproj-BF16.gguf \
  --local-dir /Volumes/exmicroSD/models/nemotron-3.5-super-vl
```
~87 GB total: 3 shards + the vision projector (mmproj — required for
images/screenshots/frames).

## 3. Install llama.cpp & tools

```
brew install llama.cpp ffmpeg git gh
# optional but recommended: whisper for audio
pipx install mlx-whisper   # or: brew install whisper-cpp
brew install poppler       # pdftotext for PDFs
```

## 4. Create the service user

```
sudo sysadminctl -addUser nemotron -password '<pw>' -admin no
```
All daemons run as `nemotron` (non-admin, no sudo) — blast-radius
containment. The approver daemon runs as YOU and executes only approved
commands.

## 5. Lay down the code

```
sudo mkdir -p /Users/nemotron/nemotron-runner && \
sudo chown -R nemotron:staff /Users/nemotron/nemotron-runner
sudo -u nemotron git clone https://github.com/amado2k5/nemotron-jobs \
  /Users/nemotron/nemotron-runner/repo
# copy worker.py dashboard.py approver.py monitor.sh run.sh in
sudo -u nemotron /usr/bin/python3 -m venv /Users/nemotron/nemotron-runner/venv
sudo -u nemotron /Users/nemotron/nemotron-runner/venv/bin/pip install \
  requests flask
sudo chown -R nemotron:staff /Users/nemotron/nemotron-runner && \
sudo chmod -R g+w /Users/nemotron/nemotron-runner
```

## 6. Secrets/auth

- `gh auth login` as YOUR user — the worker reads `GH_TOKEN=$(gh auth
  token)` at launch; pushes use a token-embedded URL.
- Repo collaborators on client machines need invites accepted if they
  use the GitHub issue path (REST path needs nothing).

## 7. First launch

```
# as nemotron
cd /Users/nemotron/nemotron-runner
llama-server -m /Volumes/exmicroSD/models/nemotron-3.5-super-vl/UD-Q4_K_XL/NVIDIA-Nemotron-3.5-Super-VL-120B-A12B-UD-Q4_K_XL-00001-of-00003.gguf \
  --mmproj /Volumes/exmicroSD/models/nemotron-3.5-super-vl/mmproj-BF16.gguf \
  -ngl 99 -c 131072 --parallel 3 --cont-batching --context-shift \
  --flash-attn on --cache-type-k q8_0 --cache-type-v q8_0 \
  --port 8080 --host 127.0.0.1 >> llama-server.log 2>&1 &
GH_TOKEN=$(gh auth token) ./venv/bin/python worker.py >> worker.log 2>&1 &
./venv/bin/python dashboard.py >> dashboard.log 2>&1 &
# as owner user:
python3 approver.py >> approver.log 2>&1 &
bash monitor.sh >> monitor.log 2>&1 &   # watchdog: restarts everything
```
`--mlock` is unsupported in current llama.cpp builds — do not add it.

## 8. Verify

```
curl http://127.0.0.1:8080/health            # {"status":"ok"} (model load ~1 min)
curl http://192.168.2.144:8787/healthz       # ok
curl -X POST http://192.168.2.144:8787/api/jobs -H 'Content-Type: application/json' \
  -d '{"title":"smoke","prompt":"Say hi","author":"me","machine":"<host>","ip":"<lan ip>"}'
open http://192.168.2.144:8787               # dashboard
open http://192.168.2.144:8787/job/<id>      # live verbose trace
```

## 9. Hand clients the prompt

Send each machine's AI `ORCHESTRATOR-PROMPT.md` (repo root). It covers
submit/poll/cancel/ask, media upload, the live-trace URL, and the
one-job-per-IP rule.

## 10. Permissions worth granting (optional)

- Screen Recording → Python (screenshots return real images).
- Automation/Accessibility if you want the agent driving GUI apps in the
  nemotron user session.
