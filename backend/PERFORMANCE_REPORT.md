# Performance Report — YojanaMitra

Environment: Windows, Python 3.10, Flask dev server (threaded, `debug=False`), SQLite
(`instance/audit_test.db`, 4,411 schemes / 21,470 conditions), localhost. LLM provider: NVIDIA
(remote). Numbers from `scripts/audit/integrity_perf.py` → `scripts/audit/integrity_perf.json`,
plus targeted measurements.

## Single-request latency (median of the audit run)

| Endpoint | Time | Status |
|---|---|---|
| `GET /api/health` | 7 ms | PASS |
| `GET /api/config` | 8 ms | PASS |
| `GET /api/schemes/1` | 11 ms | PASS |
| `GET /api/v2/profile` | 16 ms | PASS |
| `GET /api/v2/attributes` | 27 ms | PASS |
| `GET /api/schemes?limit=20` | 91 ms | PASS |
| `GET /api/conditions` | 117 ms (first call, built from DB) | PASS |
| `GET /api/v2/schemes/search?q=scholarship` | 518 ms | acceptable (linear name scan over 4.4k) |
| `GET /api/v2/matches` (4,397 schemes, deterministic) | 2,154 ms | PASS |
| `POST /api/v2/matches` (first run, cold analysis) | 71 s | FAIL for interactive UX (background extraction) |
| `POST /api/v2/matches` (warm profile) | 10–15 s | acceptable-ish |
| `POST /api/check-eligibility` (legacy guest scan) | 134 s → 207 s → 244 s → 298 s | **FAIL** |
| Scheme index build at startup | 4.7–6.4 s (async warm-up, logged) | PASS |

## Concurrency — `GET /api/v2/profile` (SQLite, threaded dev server)

| Concurrent users | Total | Mean | p95 | Max | Errors |
|---|---|---|---|---|---|
| 1 | 235 ms | 29 ms | 29 ms | 29 ms | 0 |
| 5 | 354 ms | 53 ms | 60 ms | 64 ms | 0 |
| 10 | 452 ms | 69 ms | 78 ms | 85 ms | 0 |
| 25 | 768 ms | 115 ms | 159 ms | 199 ms | 0 |

Reads scale linearly with no errors or lock timeouts at 25 concurrent users. Writes were not load
tested (deliberately; the isolated DB is single-file SQLite).

## Bottleneck analysis

### 1. `/api/check-eligibility` — 300 s, unauthenticated (HIGH)
Measured path: `Scheme.query.all()` (4,411 rows) → `Orchestrator.evaluate_single_scheme(...,
use_cache=False)` per scheme. Two compounding causes found in the server log:

```
app.engine_compat - WARNING - Answer-aware check failed: 'TempUser' object has no attribute 'id'
```
repeated once per scheme (4,411 times per request), each attempt also opening an app context and a
DB query. That is the dominant constant overhead; `use_cache=False` disables the candidate cache.

Fixes applied: `TempUser.id = None`, pass `user_disqualifications=set()` (skip 4,411 queries),
single-flight lock (concurrent request → `429`), plus the registration/header/rate-limit work.
Post-fix measured wall time is still ~300 s for a full scan: the engine itself is ~200× slower than
the v2 classifier (2.1 s for the same catalogue). **Remaining recommendation (architectural, not
applied):** reimplement the endpoint on `pipeline.classify_all` and map its response to the legacy
keys, or delete it — the only callers are archived pages (`static/index.html.backup`,
`index_b68767d_utf8.html`).

### 2. First `POST /api/v2/matches` — up to 71 s
`run_matches(sync_budget_s=20)` waits for LLM extraction of candidate schemes (`_wait_for`) and then
runs inference + consolidation. The 20 s budget is a lower bound: the wait can overrun while a batch
finishes, and inference runs if `elapsed < budget + 25`. Background extraction continues afterwards
(queued schemes), which is correct but makes the first request slow.
Recommendation: show `analysis_in_progress` in the UI (already in the payload) and default the client
to `GET /api/v2/matches` (2.1 s) on first load.

### 3. Startup
`pipeline.INDEX.ensure()` builds 4,397 entries in 4.7–6.4 s, warmed asynchronously 2 s after boot
(`YM_WARM_INDEX=1`). The first matching request after a cold boot pays this cost once.

### 4. Server unavailability under sustained load (transient)
During the audit, 42 consecutive GETs failed to connect while a multi-minute eligibility scan was in
flight (retried sweep: 0 failures). This is the dev server's thread pool being occupied by the
blocking scan, not a code error in the read paths. The single-flight lock caps it to one scan.

## Memory / CPU

Not instrumented beyond wall-clock: no swap pressure observed; the scheme index holds ~4.4k entries
in memory. With 25 concurrent readers the process stayed responsive. A production run should measure
RSS and DB connection counts under gunicorn with multiple workers.

## Recommendations (prioritized)

1. Replace or remove `/api/check-eligibility` (biggest single win: 300 s → ~2 s).
2. Default the dashboard to the deterministic `GET /api/v2/matches`; keep POST for "analyse now".
3. Tighten `sync_budget_s` handling so a POST cannot exceed its declared budget.
4. Add an index on `scheme.name` (or cache) if search latency matters; 518 ms is currently acceptable.
5. Run under gunicorn (Procfile) with `--workers`, and move the login limiter to a shared store.
