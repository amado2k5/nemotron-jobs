# kestrel: audit, fix bugs, add improvements (retry 1)

**Requester:** devin

You are improving "Kestrel Local", a 100% local paper-only multi-agent trading system written in Python (FastAPI + APScheduler + SQLite + Alpaca paper API + Google Gemini). It runs 30-minute intraday strategies on QQQ/SPY/IWM/NVDA.

STEP 1 - GET THE CODE:
Download the repo zip: https://files.catbox.moe/r0byk6.zip
Extract it (top-level folder "kestrel-local" containing app.py, config.py, run.py, requirements.txt, and subfolders agents/, storage/, tests/, web/). Work inside that folder.

ARCHITECTURE:
- app.py: FastAPI + APScheduler ET cron jobs and REST API; web/index.html dashboard.
- agents/data_feed.py: 30m Alpaca bars -> per-ET-day dicts, cache, data_hash.
- agents/strategies.py: 4 builtin strategies; contract evaluate_symbol_day(today_bars, history_days) -> {"trade_returns": [...], "live_signal": {"action","entry","stop","target","reason"}}; 70/30 IS/OOS split.
- agents/backtester.py: ranks by net_return_pct at 1x/2x friction; gates trades>=8, PF2x>=1.05, positive return; writes active_strategy.json; appends ledger/experiments.jsonl.
- agents/trader.py: Alpaca PAPER only; 0.65% risk/trade; correlated cap 1.25%/max 2 positions; -2.0% daily circuit breaker; 15:15 ET entry cutoff; 15:50 ET flatten; idempotent client_order_ids.
- agents/innovator.py + agents/sandbox.py: Gemini writes candidate strategies; AST sandbox allows only math/statistics/collections/typing imports and blocks eval/exec/open/os/sys/httpx/etc.
- agents/researcher.py: news sweep (Alpaca News + Google RSS) with Gemini summaries.
- storage/db.py: SQLite (settings, backtest_runs, trade_events, news_items, agent_logs).

STEP 2 - BUILD:
A) Audit for real bugs: timezone/market-hours edge cases, slot off-by-ones, risk-sizing math, scheduler gaps, exceptions that could kill the trading loop, sandbox escapes, SQL problems. Fix what you find.
B) Add 1-2 scoped improvements consistent with the design (e.g., a new builtin strategy following the evaluator contract, a missing endpoint, a risk guardrail). Do NOT weaken paper-only invariants (PAPER_ONLY=True, paper=True) or sandbox restrictions.
C) Verify: python -m py_compile on touched files; run tests/smoke_test.py if deps install quickly (pip install -r requirements.txt).

STEP 3 - DELIVER:
- Save a unified diff of all changes as kestrel-improvements.patch and paste the FULL patch inline in your final response (split across messages if needed; also give the absolute path).
- End with a concise summary: bugs fixed, features added, files changed, review notes.
