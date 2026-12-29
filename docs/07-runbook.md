# Runbook

## Locations
- Code + logs + venv: `/Users/nemotron/nemotron-runner/`
- Model: `/Volumes/exmicroSD/models/nemotron-3.5-super-vl/`
- Outputs (priority microSD→LaCie→main): `…/nemotron-outputs/`
- This repo checkout: `/Users/nemotron/nemotron-runner/repo`

## Logs
`events.log` job lifecycle · `worker.log` agent internals ·
`dashboard.log` HTTP · `llama-server.log` model load/inference ·
`monitor.log` watchdog. Live per-job trace: SQLite `job_trace` +
`/job/<id>` page.

## Common operations
- Restart everything: `pkill -f 'llama-server -m'; pkill -f 'worker.py';
  pkill -f 'dashboard.py'` — monitor.sh relaunches all (model reload
  takes ~1 min from microSD).
- Raise GPU limit after reboot: `sudo sysctl iogpu.wired_limit_mb=114688`.
- Check slots: `curl localhost:8080/slots` · health: `/health` and
  `http://192.168.2.144:8787/healthz`.
- Cancel a stuck job: `POST /api/jobs/<id>/cancel` from the host.

## Tunables (env)
`MAX_TOKENS` 32768 · `AGENT_MAX_STEPS` 25 · `SHELL_TIMEOUT` 300 ·
`JOB_TIMEOUT` 3600 · `STUCK_WARN_S` 600 · `STUCK_KILL_S` 1800 ·
`POLL_SECONDS` 20 · `NEMOTRON_OUTPUT_DIR`, `NEMOTRON_MEDIA_DIR`.

## Known limits
- `--mlock` unsupported in this llama.cpp build.
- Screenshots need Screen Recording permission for the `nemotron` user;
  AppleScript only drives the `nemotron` GUI session.
- Repo is public — keep private for finance-sensitive work.

## Devin inbox alerts
`inbox_alert.sh` runs every 15 s via LaunchAgent
`com.nemotron.devin-inbox` (owner's GUI session): new pending
`/api/inbox` messages trigger a notification + Glass sound. Watermark:
`~/.devin-inbox-seen`; log: `~/.devin-inbox-alert.log`.
Reload: `launchctl bootout gui/$(id -u) ~/Library/LaunchAgents/com.nemotron.devin-inbox.plist`
then re-`bootstrap`.
