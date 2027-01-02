#!/usr/bin/env bash
# Watchdog: waits for the model download to finish, starts llama-server,
# then keeps an eye on health. Safe to leave running.
cd "$(dirname "$0")"
MODEL_DIR=/Volumes/exmicroSD/models/nemotron-3.5-super-vl
EXPECTED_GB=80   # download considered done once dir exceeds this
LOG=monitor.log

echo "$(date -u +%FT%TZ) monitor started" >> "$LOG"

# GPU wired-memory limit resets on reboot — re-apply (passwordless sudo).
CUR=$(sysctl -n iogpu.wired_limit_mb 2>/dev/null || echo 0)
if [ "${CUR:-0}" -lt 114688 ]; then
  sudo -n sysctl iogpu.wired_limit_mb=114688 >> "$LOG" 2>&1 \
    && echo "$(date -u +%FT%TZ) raised iogpu.wired_limit_mb to 114688" >> "$LOG"
fi

# 1. wait for download
while true; do
  GB=$(du -sm "$MODEL_DIR" 2>/dev/null | cut -f1)
  PARTS=$(ls "$MODEL_DIR"/UD-Q4_K_XL/*.gguf 2>/dev/null | wc -l | tr -d ' ')
  INCOMPLETE=$(find "$MODEL_DIR" -name "*.incomplete" 2>/dev/null | wc -l | tr -d ' ')
  if [ "${GB:-0}" -gt $((EXPECTED_GB*1024)) ] && [ "$PARTS" -ge 3 ] && [ "$INCOMPLETE" -eq 0 ]; then
    break
  fi
  sleep 60
done
echo "$(date -u +%FT%TZ) download looks complete (${GB}MB), starting llama-server" >> "$LOG"

# 2. storage priority: microSD -> LaCie -> main disk. First with >15GB free.
for d in /Volumes/exmicroSD /Volumes/LaCie /; do
  avail=$(df -m "$d" | awk 'NR==2{print $4}')
  if [ "${avail:-0}" -gt 15360 ]; then
    export NEMOTRON_OUTPUT_DIR="$d/nemotron-outputs"
    break
  fi
done
mkdir -p "$NEMOTRON_OUTPUT_DIR"
echo "$(date -u +%FT%TZ) output dir: $NEMOTRON_OUTPUT_DIR" >> "$LOG"

# 3. start llama-server if not already running (as the nemotron user)
NENV="env HOME=/Users/nemotron PATH=/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin NEMOTRON_OUTPUT_DIR=$NEMOTRON_OUTPUT_DIR"
if ! pgrep -f "llama-server -m" >/dev/null; then
  MODEL=$(ls "$MODEL_DIR"/UD-Q4_K_XL/*-00001-of-*.gguf | head -1)
  sudo -n -u nemotron $NENV llama-server -m "$MODEL" \
    --mmproj "$MODEL_DIR/mmproj-BF16.gguf" \
    -ngl 99 -c 131072 --parallel 3 --cont-batching --context-shift \
    --flash-attn on --cache-type-k q8_0 --cache-type-v q8_0 \
    --metrics --port 8080 --host 127.0.0.1 >> llama-server.log 2>&1 </dev/null &
fi

# 3. wait for model ready (first mmap load from microSD is slow)
while true; do
  if curl -s -m 5 http://127.0.0.1:8080/health >/dev/null 2>&1; then
    echo "$(date -u +%FT%TZ) llama-server is UP" >> "$LOG"
    break
  fi
  sleep 30
done

# 4. ongoing health loop: restart worker/dashboard/approver if they die
GH_TOKEN=${GH_TOKEN:-$(gh auth token)}
while true; do
  pgrep -f "worker.py" >/dev/null || \
    (sudo -n -u nemotron $NENV GH_TOKEN="$GH_TOKEN" ./venv/bin/python worker.py >> worker.log 2>&1 </dev/null &)
  pgrep -f "dashboard.py" >/dev/null || \
    (sudo -n -u nemotron $NENV ./venv/bin/python dashboard.py >> dashboard.log 2>&1 </dev/null &)
  pgrep -f "approver.py" >/dev/null || \
    (./venv/bin/python approver.py >> approver.log 2>&1 &)
  if ! curl -s -m 5 http://127.0.0.1:8080/health >/dev/null 2>&1; then
    echo "$(date -u +%FT%TZ) llama-server DOWN" >> "$LOG"
  fi
  sleep 60
done
