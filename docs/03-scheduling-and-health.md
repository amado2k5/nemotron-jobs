# Scheduling, Fair Use & Health

## Fair-share scheduling

3 inference slots; at most 3 caller IPs (host excluded):

| Active IPs | Slot allocation |
|---|---|
| 1 | all 3 slots |
| 2 | first job's IP gets 2, other gets 1 |
| 3+ | 1 each; extra IPs wait |

Hard rule: never more than one running job per IP — a machine can never
starve the others. New IP arriving gets the next free slot (running jobs
are never preempted).

## Job lifecycle

`queued → in-progress → done | timeout-completion | failed | cancelled`

- **timeout-completion**: 1-hour cap (`JOB_TIMEOUT`). Partial output is
  committed to `outputs/timeout-api-<id>.md` and pushed; caller is told
  to resubmit a continuation.
- **stuck**: watchdog (`detect_stuck_jobs`) marks a job `stuck` when its
  trace is silent >10 min (`STUCK_WARN_S`), `failed` after 30 min
  (`STUCK_KILL_S`) with a resubmit message.
- **cancelled**: caller-initiated; also enforced mid-run.

## Zombie-killing health loop

Every scheduler cycle (~20 s) plus a per-job 3 s watcher:

1. Job status externally changed (cancelled/stuck/failed/timeout) but
   thread alive → set `cancelled`, close the in-flight HTTP socket.
   Closing the SSE stream aborts the server-side generation — both the
   worker slot and the GPU slot free immediately.
2. Thread still alive 2 min after kill (wedged in a tool call) → its
   scheduling slot is released so the queue is never blocked.
3. Worker restart → orphaned `in-progress` jobs reset to `queued`.

All model calls stream (`"stream": true`) — required for both live
tracing and mid-flight aborts.

## Auto-recovery

`monitor.sh` re-checks every 60 s: starts llama-server when the model is
present, restarts worker/dashboard if they die, posts restart notices to
issue #1 so clients know to reconnect/resubmit.
