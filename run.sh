#!/usr/bin/env bash
# Start the Nemotron job runner: llama-server + worker + dashboard.
set -euo pipefail
cd "$(dirname "$0")"

MODEL_DIR=/Volumes/exmicroSD/models/nemotron-3.5-super-vl
MODEL=$(ls "$MODEL_DIR"/UD-Q4_K_XL/*-00001-of-*.gguf | head -1)
MMPROJ="$MODEL_DIR/mmproj-BF16.gguf"
export LLAMA_URL=http://127.0.0.1:8080
export DASHBOARD_PORT=8787

# Storage priority: microSD -> LaCie -> main disk. First with >15GB free wins.
for d in /Volumes/exmicroSD /Volumes/LaCie /; do
  avail=$(df -m "$d" | awk 'NR==2{print $4}')
  if [ "${avail:-0}" -gt 15360 ]; then
    export NEMOTRON_OUTPUT_DIR="$d/nemotron-outputs"
    break
  fi
done
mkdir -p "$NEMOTRON_OUTPUT_DIR"
echo ">> output dir: $NEMOTRON_OUTPUT_DIR"

echo ">> llama-server: $MODEL"
llama-server -m "$MODEL" --mmproj "$MMPROJ" \
  -ngl 99 -c 98304 --parallel 3 --cont-batching --context-shift \
  --port 8080 --host 127.0.0.1 \
  > llama-server.log 2>&1 &
echo "   log: llama-server.log (first load from microSD is slow)"

echo ">> worker + dashboard on :$DASHBOARD_PORT"
python3 worker.py    > worker.log 2>&1 &
python3 dashboard.py > dashboard.log 2>&1 &

sleep 1
IP=$(ipconfig getifaddr en0 2>/dev/null || echo localhost)
echo "Dashboard: http://$IP:$DASHBOARD_PORT"
echo "Logs: tail -f llama-server.log worker.log dashboard.log"
echo "Submit a job: open an issue labeled 'task' at https://github.com/amado2k5/nemotron-jobs"
wait
