#!/bin/bash
# Devin inbox alerter — polls /api/inbox for new pending messages and
# fires a macOS notification + sound in the owner's GUI session.
STATE="$HOME/.devin-inbox-seen"
[ -f "$STATE" ] || echo 0 > "$STATE"
LAST=$(cat "$STATE")
RESP=$(curl -s -m 10 http://127.0.0.1:8787/api/inbox) || exit 0
echo "$RESP" | LAST="$LAST" python3 - <<'PY'
import json, os, subprocess, sys
try:
    rows = json.loads(sys.stdin.read())
except Exception:
    sys.exit(0)
last = int(os.environ["LAST"])
new = [r for r in rows if r["status"] == "pending" and r["id"] > last]
for r in new:
    who = f"{r['machine'] or '?'}({r['caller_ip']})"
    preview = (r["message"] or "")[:200]
    subprocess.run([
        "osascript", "-e",
        f'display notification "{preview.replace(chr(34), chr(39))}" '
        f'with title "Devin inbox #{r["id"]}" subtitle "{who}" sound name "Glass"'
    ])
    subprocess.run(["afplay", "/System/Library/Sounds/Glass.aiff"])
if rows:
    top = max(r["id"] for r in rows)
    if top > last:
        open(os.environ["STATE"], "w").write(str(top))
PY
