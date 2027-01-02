#!/usr/bin/env bash
# Start the Nemotron job runner as the non-admin 'nemotron' user:
# llama-server + worker + dashboard (as nemotron) + approver (as owner).
set -euo pipefail
cd "$(dirname "$0")"

MODEL_DIR=/Volumes/exmicroSD/models/nemotron-3.5-super-vl
MODEL=$(ls "$MODEL_DIR"/UD-Q4_K_XL/*-00001-of-*.gguf | head -1)
MMPROJ="$MODEL_DIR/mmproj-BF16.gguf"
export DASHBOARD_PORT=8787

# Storage priority: microSD -> LaCie -> main disk. First with >15GB free wins.
for d in /Volumes/exmicroSD /Volumes/LaCie /; do
  avail=$(df -m "$d" | awk 'NR==2{print $4}')
  if [ "${avail:-0}" -gt 15360 ]; then
    OUTPUT_DIR="$d/nemotron-outputs"; break
  fi
done
sudo -n mkdir -p "$OUTPUT_DIR" && sudo -n chown nemotron:staff "$OUTPUT_DIR" 2>/dev/null || true
echo ">> output dir: $OUTPUT_DIR"

GH_TOKEN=${GH_TOKEN:-$(gh auth token)}
NENV="env HOME=/Users/nemotron PATH=/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin NEMOTRON_OUTPUT_DIR=$OUTPUT_DIR"

echo ">> llama-server (as nemotron)"
sudo -n -u nemotron $NENV llama-server -m "$MODEL" --mmproj "$MMPROJ" \
  -ngl 99 -c 131072 --parallel 3 --cont-batching --context-shift \
  --flash-attn on --cache-type-k q8_0 --cache-type-v q8_0 \
  --metrics --port 8080 --host 127.0.0.1 >> llama-server.log 2>&1 </dev/null &

echo ">> worker + dashboard (as nemotron), approver (as $USER)"
sudo -n -u nemotron $NENV GH_TOKEN="$GH_TOKEN" ./venv/bin/python worker.py    >> worker.log    2>&1 </dev/null &
sudo -n -u nemotron $NENV                   ./venv/bin/python dashboard.py >> dashboard.log 2>&1 </dev/null &
                                             ./venv/bin/python approver.py  >> approver.log  2>&1 &

sleep 1
IP=$(ipconfig getifaddr en0 2>/dev/null || echo localhost)
echo "Dashboard: http://$IP:$DASHBOARD_PORT"
echo "Logs: tail -f llama-server.log worker.log dashboard.log approver.log events.log"
wait
