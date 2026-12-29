Now I have the full picture of the code. Let me analyze for bugs:

### BUG ANALYSIS

**1. strategies.py - `eval_filtered_orb` stop/target calculation bug (line ~66-73)**

For LONG:
```python
stop = mid
target = entry + 1.5 * max(entry - stop, entry * 0.002)
```
`entry - stop` where stop = mid < entry, so entry - stop > 0. OK that's fine for long.

For SHORT:
```python
stop = mid
target = entry - 1.5 * max(stop - entry, entry * 0.002)
```
`stop - entry` where mid > entry for short (entry < or_l < mid), so stop - entry > 0. OK fine.

Wait, actually for a short: entry < or_l < or_h, mid = (or_h+or_l)/2. stop = mid which is ABOVE entry. stop - entry > 0. Good.

**2. strategies.py - `eval_tsmom_noise` potential division issue:**
`sigma = sum(moves) / len(moves) if moves else 0.005` - fine.

**3. strategies.py - `eval_bb_rsi2`**:
The live_signal stop uses `round(entry * (0.992 if pos == 1 else 1.008), 4)` - this is a fixed stop not computed in the loop. That's a minor inconsistency but not a bug per se.

**4. data_feed.py timezone/market-hours:**
- `fetch_symbol_bars`: filters bars to `(9, 30) <= (dt_et.hour, dt_et.minute) < (16, 0)`. This includes the 15:30 slot. Good.
- The `start` date is `days` ago in UTC. For 30Min bars, this might not include enough trading days if there are weekends/holidays. For a 60-day lookback, starting 60 days ago in UTC should give plenty of trading days. OK.

**5. backtester.py - 70/30 IS/OOS split:**
`split_idx = max(1, int(len(days) * 0.70))` - idx < split_idx is IS. That's fine.

**6. backtester.py - `_eval_friction`:**
```python
pf = (sum(wins) / sum(losses)) if sum(losses) > 0 else (9.99 if wins else 0.0)
```
PF calculation. OK.

**7. trader.py bugs:**

a) `run_trading_cycle` entry cutoff: `if not dry_run and slot_tuple >= config.ENTRY_CUTOFF_ET:` â ENTRY_CUTOFF_ET = (15, 15). The trader runs every 30 min from 10:00 to 15:30. So at 15:30, slot >= (15,15) â entries skipped. Good. But wait â the scheduler runs trader at 10:00, 10:30, ..., 15:30. At 15:30 the flatten hasn't happened yet (flatten at 15:50). So entries at 15:30 are correctly skipped due to cutoff. Good.

b) Circuit breaker: `if (snap["daily_pnl_pct"] or 0.0) <= config.DAILY_CIRCUIT_BREAKER_PCT:` â DAILY_CIRCUIT_BREAKER_PCT = -2.0. So if daily_pnl_pct <= -2.0, trip. Good. But `snap["daily_pnl_pct"] or 0.0` â if daily_pnl_pct is 0.0, `0.0 or 0.0` = 0.0, fine. If None, `None or 0.0` = 0.0. OK.

c) `allowed_risk_pct`: 
- count == 0 â 0.65
- count == 1 â max(0.0, 1.25 - 0.65) = 0.60
- count >= 2 â 0.0
This matches "correlated cap 1.25%/max 2 positions". Good. Test asserts allowed_risk_pct(1) == 0.6. Good.

d) Position sizing:
```python
risk_dollars = equity * (risk_pct / 100.0)
raw_qty = int(risk_dollars / stop_dist)
```
This is standard risk-based sizing. OK.

e) **BUG: Idempotency / client_order_id** â `coid = f"k_{date_str}_{slot_key}_{sym}_{strat_id[:12]}_{desired[:1]}"`. `slot_key` is based on the current 30-min slot. Since trader runs every 30 minutes, if the same signal persists across two cycles within the same slot... actually slot_key changes every 30 min. But there's a subtle issue: if the trader runs at 10:00 and submits an order, then runs again at 10:30 with the same position still open â it would try to submit a NEW order with a different coid (different slot_key). That could result in duplicate positions! Wait, but `existing = open_positions.get(sym)` â if there's already a position, it goes to the "Exit existing position" branch, not the entry branch. So that's handled.

But what about: submit order at 10:00, order is still open (not filled) at 10:30. Then the code would submit another order with a new coid. That's a potential duplicate order issue. However, the code checks `open_positions` which only includes filled positions, not open orders. Hmm. But the smoke test doesn't test this. This is a potential bug but maybe out of scope. Let me note it.

f) **BUG: `run_trading_cycle` fetches fresh bars with `days=35`** and then computes live signals over the whole dataset. `evaluate_strategy_over_dataset` returns `latest_signals` for the LAST day of each symbol. But there's a subtle issue: the last day in the data might be today (partial day) or a previous day. If today is a trading day and we have partial bars, the signal is computed as-of the latest bar. OK.

But there's a market-hours edge case: the trader runs at 10:00 ET. The data fetched includes today's bars up to now (10:00). The signal is computed. Fine.

g) **BUG: `flatten_all_positions`** uses `tc.close_all_positions(cancel_orders=True)`. This closes ALL positions including non-correlated ones. But universe is only QQQ/SPY/IWM/NVDA so that's fine.

h) **BUG: In `run_trading_cycle`, when `desired == "FLAT"` and there's an existing position, it closes. Good. When `desired != cur_side` (opposite), it closes and... then `continue` â it does NOT open the new position in the same cycle! Look at the code:

```python
if existing:
    cur_side = ...
    if desired == "FLAT" or desired != cur_side:
        if dry_run: ...
        else:
            tc.close_position(sym)
            ...
            correlated_open = max(0, correlated_open - 1)
            actions_taken.append(...)
        continue   # <-- skips new entry
```

So if signal flips from LONG to SHORT, it closes the long but does NOT open the short in the same cycle. It would wait until the next cycle. But next cycle, `existing` would be gone (position closed), so it would open the short. That's actually a one-cycle delay, not necessarily a bug, but could be considered one. Actually wait â after `tc.close_position(sym)`, the position might not be closed instantly. Next cycle, `open_positions` might still show it. Hmm, this is a minor issue. Let me note it but it's arguably by design (close first, re-enter next cycle).

i) **BUG: trader entry at 15:30 slot** â scheduler runs trader at 15:30. slot_tuple = (15, 30). ENTRY_CUTOFF = (15, 15). So entries skipped at 15:30. But the strategy's live signal at 15:30 bar... The data includes the 15:30 bar. The strategy evaluates and may produce a BUY signal at 15:30. But trader skips entry due to cutoff. OK that's intended.

j) **CRITICAL BUG: trader `run_trading_cycle` â market_open check ordering.** The mandatory flatten check:
```python
if slot_tuple >= config.FLATTEN_TIME_ET and snap["market_open"] and not dry_run:
    return flatten_all_positions(...)
```
FLATTEN_TIME = (15, 50). The trader's last scheduled run is 15:30. So the trader NEVER runs at 15:50! The flatten is handled by a separate scheduler job `trader.flatten_all_positions` at 15:50. So that's fine â there are two jobs. OK.

But wait, there's an issue: the trader runs at 15:30 (last cycle), and the flatten job at 15:50. Between 15:30 and 15:50, positions are held. That's fine.

k) **BUG: `get_account_snapshot` daily_pnl uses `acct.equity - acct.last_equity`**. That's fine for daily PnL.

l) **mportant: trader `run_trading_cycle` doesn't handle the case where the market is closed gracefully for the entry cutoff.** Actually it does.

m) **Big bug candidate: In `run_trading_cycle`, after computing `data_map, data_hash = await data_feed.refresh_market_bars(...)`, it calls `strategies.evaluate_strategy_over_dataset(strat["evaluator"], data_map)` which returns `live_signals`. But this re-evaluates ALL days including history â fine.

n) **data_feed `refresh_market_bars` writes cache**. Good.

**8. scheduler bugs in app.py:**

- Trader cron: `hour="10-15", minute="0,30"` â runs at 10:00, 10:30, ..., 15:00, 15:30. Good, matches "10:00 - 15:30 ET every 30 min".
- But there's a gap: at 15:30, entries are blocked by cutoff (>= 15:15). Fine.
- Flatten at 15:50. Good.

**9. sandbox.py escapes:**

Let me analyze the sandbox for escapes:
- `FORBIDDEN_SUBSTRINGS` checks for "os.", "sys.", "subprocess", "socket", "httpx", "requests", "urllib", "alpaca", "shutil", "pathlib", "pickle", "sqlite3", "importlib", "APCA_API", "GEMINI_API", "dotenv", ".env".
- But it checks substrings in the raw code. A candidate could do `"os"` + path tricks, or use `__import__('os')` â but `__import__` is in FORBIDDEN_NAMES as a call and identifier. However, `getattr` is forbidden too.

Potential escapes:
1. `import os` â blocked by "os." substring? No! `import os` doesn't contain "os." â it contains "os" but the substring is "os." with a dot. So `import os` would NOT match "os." substring. BUT the AST Import check: `root = alias.name.split(".")[0]` = "os", which is not in ALLOWED_IMPORTS â "Disallowed import: 'os'". So `import os` is blocked by AST. Good.

2. `from os import path` â root = "os" â blocked. Good.

3. What about `import os.path`? root = "os" â blocked. Good.

4. Substring "os." would catch `os.system` etc. but AST catches imports first.

5. What about using `__builtins__` or `().__class__.__bases__[0].__subclasses__()` for sandbox escape? The FORBIDDEN_NAMES doesn't include `__class__`, `__bases__`, `__subclasses__`, `__builtins__`, `getattr` (yes getattr is forbidden). 

A classic escape: `(1).__class__.__bases__[0].__subclasses__()` to find `warnings.catch_warnings` or `linecache` etc. to get to `os`/`system`. This uses attribute access, not calls to forbidden names. The AST walker checks `ast.Call` nodes where func is a Name in FORBIDDEN_NAMES. Attribute calls like `x.__subclasses__()` would be `ast.Call` with func `ast.Attribute` â not caught by the `isinstance(node.func, ast.Name)` check! And `ast.Name` check for FORBIDDEN_NAMES only catches bare names like `eval`, `open`, etc.

So a candidate could do:
```python
[].__class__.__bases__[0].__subclasses__()  # to get os module and call system
```
This is a real sandbox escape vector! The AST sandbox is not robust against Python's introspection escape hatches.

Also, `compile` is forbidden but the candidate could build code strings and... no, `eval`/`exec`/`compile` are blocked.

But the `__subclasses__` attack is real. Let me think about whether to fix this. The task says "sandbox escapes" should be audited and fixed. I should add guards against dunder attribute access (`__` in attribute names) to block introspection escapes.

Also, the substring check `FORBIDDEN_SUBSTRINGS` includes "importlib" but a candidate could do `import importlib` â AST Import check catches root "importlib" not allowed. Good.

But what about `from typing import ...` â typing is allowed. Could typing be used for escape? Not really.

What about `ast` module itself? `import ast` â root "ast" not in ALLOWED_IMPORTS â blocked. Good, so candidates can't even re-parse.

The main realistic escape is dunder-based introspection: `(1).__class__`, `().__class__.__bases__`, etc. Let me add a check that forbids attribute names starting with `__` (dunder) and forbids `ast.Attribute` nodes with `__` attr. Also forbid `ast.Name` nodes with id starting/ending with `__` like `__import__` (already in FORBIDDEN_NAMES) but also `__builtins__`.

Let me add:
- In AST walker, for `ast.Attribute`, if `node.attr` starts with `__`, error "Dunder attribute access blocked".
- Also check `ast.Name` ids that start with `__`.

This blocks the classic escape. Good.

**10. SQL problems in db.py:**
- `get_conn` uses `check_same_thread=False` and creates a new connection per call. With `with get_conn() as conn:` â the connection is committed/closed at context exit. SQLite in FastAPI/async context â multiple concurrent requests could hit "database is locked" but with default timeout it's usually OK. Not a critical bug.
- `record_trade_event` has `client_order_id TEXT UNIQUE` and catches IntegrityError â returns False. Good for idempotency.
- `save_backtest_run` uses INSERT OR REPLACE. OK.

**11. researcher.py:**
- `_summarize_with_gemini` tries `GEMINI_FALLBACK_MODEL` first, then `GEMINI_MODEL`. Order seems reversed (should try primary first) but not a bug.
- The Alpaca news endpoint `v1beta1/news` with `symbols` param. OK.

**12. innovator.py:**
- `run_innovator_cycle` targets `leaderboard[:max_targets]` â top strategies including passing ones. The comment says "Target the top strategies and all failing strategies" but it only takes top max_targets. Minor inconsistency, not a bug.
- After staging candidates, re-runs full backtest. Good.

**13. strategies.py - `eval_filtered_orb` off-by-one:**

The ORB strategy checks `slot <= (11, 30)` for entry. Slots are 9:30, 10:00, ..., 15:30. The loop starts at `today_bars[1:]` (10:00). Entry allowed until 11:30. OK.

EOD flatten at `slot >= (15, 30)` â the 15:30 bar is included in flatten. The bars data includes up to 15:30 (filter `< (16, 0)`). So at the 15:30 bar, if in position, it flattens. Good.

**14. strategies.py - `eval_vwap_pullback`:**
Loop starts at `i=2` (3rd bar, 10:30). Entry `slot < (14, 30)`. EOD at `>= (15, 30)`. OK.

**15. strategies.py - `eval_tsmom_noise`:**
Entry `slot < (15, 0)`. EOD at `>= (15, 30)`. OK. But note: for the trailing exit, when `pos == 1`, `stop = max(vwap, upper)` is recomputed every bar, and exit if `b["c"] < stop`. This is a trailing stop that can only move up (since upper is fixed and vwap may rise). OK.

**16. strategies.py - `eval_bb_rsi2`:**
The live_signal stop: `round(entry * (0.992 if pos == 1 else 1.008), 4)`. This is set AFTER the loop based on final pos, but `entry` is the entry price. OK, it's a fixed 0.8% stop. Not a bug but the stop doesn't reflect intra-trade exits. Fine.

**17. CRITICAL: data_feed slot assignment and market hours filter.**

`if (9, 30) <= (dt_et.hour, dt_et.minute) < (16, 0):` â includes 9:30 through 15:30. 13 slots. Good.

But wait â there's a subtle bug with `datetime.fromisoformat(b["t"].replace("Z", "+00:00"))`. In Python < 3.11, `fromisoformat` doesn't handle "Z" but they replace it with "+00:00". OK. Then `.astimezone(config.ET)`. Good.

**18. backtester `_eval_friction` equity calc:**
```python
eq *= max(0.01, 1.0 + r)
```
This compounds returns. For a -0.05 return, eq *= 0.95. OK. max 0.01 floor prevents negative. Fine.

**19. trader `run_trading_cycle` â the `dry_run` path with `existing` position:**

```python
if existing:
    ...
    if dry_run:
        actions_taken.append({"symbol": sym, "action": "DRY_CLOSE", ...})
    else:
        tc.close_position(sym)
        ...
    continue
```
OK.

**20. BUG: `run_trading_cycle` â `entry cutoff` check happens AFTER computing risk and before entry, but the check `if not dry_run and slot_tuple >= config.ENTRY_CUTOFF_ET` is inside the `if desired in ("BUY", "SELL") and not existing:` block. Good.

**21. BUG: The trader fetches `days=35` bars for live signals but the strategy might need 14-day history (tsmom). 35 days is enough. OK.

**22. BUG: `app.py` startup bootstrap calls `backtester.run_full_backtest()` which requires Alpaca keys. If keys missing, logs warning. OK.

**23. BUG: `trader.flatten_all_positions` is a sync function but added as a scheduler job. AsyncIOScheduler can run sync functions (runs in thread pool). OK. But it's referenced as `trader.flatten_all_positions` â fine.

**24. BUG: In `run_trading_cycle`, when `contract` is missing and keys exist, it runs a full backtest (which fetches bars, then later fetches bars AGAIN for live signals). Double fetch. Inefficiency, not a bug.

**25. BUG: `evaluate_strategy_over_dataset` latest_signals uses the LAST day's signal. But if the last day in data is a weekend/holiday with no bars... no, by_day only has trading days. OK. But if today's data is partial (e.g., trader runs at 10:00, today has bars 9:30, 10:00), the "last day" is today with partial bars. The signal is computed as-of the latest bar. Good â that's the intent.

**26. data_feed `refresh_market_bars` â no handling of the case where Alpaca returns fewer bars than expected (e.g., data feed 'iex' free tier has 15-min delay but still returns bars). OK.

**27. Now, the BIG one: `trader.run_trading_cycle` â order submission and position check race.**

Actually let me focus on concrete, real bugs to fix:

**Bug 1 (sandbox escape):** Dunder attribute introspection not blocked. Need to add AST guards for `__` dunder access.

**Bug 2 (trader):** `run_trading_cycle` â when a position exists and signal flips to opposite direction, it closes but doesn't re-enter (one-cycle delay). Actually, this is acceptable by design.