# Complete Testing Report — YojanaMitra

Audit date: 2026-12-02. Environment: Windows, Python 3.10, Flask, SQLite.
All live testing ran against an isolated database (`DATABASE_URL=sqlite:///audit_test.db` /
`audit_final2.db`) on `127.0.0.1:5057`; the production `instance/yojanamitra.db` was never opened for
writes. No existing uncommitted work was reverted.

## Executive summary

The application is functionally healthy on its modern path. After fixes, the full automated suite is
**116/116 passing** (baseline: 106 passed / 8 failed), Cypress is **11/11**, the unauthenticated route
sweep has **zero 5xx**, profile writes round-trip correctly through one central store, matching is
deterministic, and all AI features read the same snapshot.

Two things block a production recommendation:
1. `/api/check-eligibility` is unauthenticated, takes ~300 s, returns an empty result, and can starve
   the server (HIGH). It is legacy and unused by live pages; the fix is a port to the v2 engine or
   removal — an architectural decision left to the owner.
2. The `__main__` entry point hard-codes `debug=True`, `use_reloader=True`, `port=5000` (HIGH if used
   to serve; the gunicorn/Procfile path is unaffected).

Secondary gaps: no CSRF tokens (SameSite=Lax mitigation), no CSP, per-process login limiter, legacy
readiness path still reads `get_profile_dict`, `SECRET_KEY` random per dev start.

## Architecture overview

- **Backend**: single Flask app (`app.py`, 7,684 lines, 148 rules) plus `ymcore` (v2 engine) and
  `app/engine_compat.py` (legacy engine). Blueprint `/api/v2/*` from `ymcore/api.py`.
- **Frontend**: static HTML in `static/` (`index`, `auth`, `dashboard`, `profile_setup`, `admin`,
  `local_admin`, `all_schemes`) calling the JSON API.
- **Database**: SQLAlchemy, 29 tables. SQLite locally; PostgreSQL supported (`postgres://` rewrite).
- **Matching**: `ymcore/pipeline.py` (`INDEX` → `classify_all` → `logic.compare`), requirement sets in
  `ym_scheme_requirements` + structured conditions in `conditions`.
- **AI**: `ymcore/llm.py` router (Gemini/NVIDIA). Used for requirement extraction, inference,
  consolidation, chat, contextual AI, document/sheet vision. Eligibility itself is deterministic.
- **Background**: `scheduler.py` (weekly scrape), extraction queue (`ymcore/extraction.QUEUE`).
- **Tests**: `tests/` (116 tests incl. new conditions test), `slm/tests/` (28), `cypress/e2e/`
  (smoke + UI), audit harness in `scripts/audit/`.

## Coverage

| Metric | Value |
|---|---|
| Registered rules | 148 |
| API routes | 132 (54 GET, 67 POST, 4 DELETE, 6 mixed) |
| API routes exercised (live) | 132 classified; 54 GET swept; 41 with a user session; 12 admin negative |
| Test cases executed (total) | **313** |
| Unit/integration (pytest) | 116 |
| Cypress E2E | 11 |
| Live HTTP audit | 70 |
| Route sweep | 54 |
| Admin/local-admin targeted | 12 |
| Startup/config variants | 6 |
| DB integrity checks | 26 |
| Performance measurements | 18 |

## Results

### Automated suites

| Suite | Result |
|---|---|
| `pytest tests/ slm/tests/` | **116 passed, 0 failed** (342 s) |
| `slm/tests/test_slm.py` alone | 28 passed (was 24 passed / 4 failed) |
| `tests/test_conditions_endpoint.py` (new) | 2 passed |
| `npx cypress run` (smoke + UI) | **11 passed, 0 failed** (9 s) |

### Live HTTP audit (post-fix)

| Phase | Pass | Fail | Skip |
|---|---|---|---|
| Auth | 20 | 1 (cookie `Secure` on HTTP — expected) | 0 |
| Profile | 12 | 0 | 0 |
| Matching | 7 | 0 | 0 |
| Readiness | 6 | 0 | 1 (no clarification questions for the probed scheme) |
| AI | 8 | 0 | 0 |
| Security | 8 | 1 (`check-eligibility`) | 0 |
| Route sweep | 54 | 0 | 0 |
| **Total** | **66** | **3*** | **1** |

\*The count of 3 includes a duplicate note (`check-eligibility` listed as a designed-fail marker and its
measurement). Real distinct failures: `check-eligibility` (HIGH, architectural) and session-cookie
`Secure` (LOW, dev-only).

### Database

0 FK violations, 0 orphans, 0 missing titles/descriptions/eligibility, 4,411 schemes (4,397 active),
21,470 conditions, 0 legacy/v2 mismatches, `user_profile_attributes` unused as intended. See
`DATABASE_INTEGRITY_REPORT.md`.

### Performance

Deterministic matching over 4,397 schemes: **2.1 s**. Profile read 16 ms, 25 concurrent readers
p95 **159 ms**, 0 errors. First `POST /api/v2/matches` 71 s (LLM warm-up); legacy guest scan ~300 s.
See `PERFORMANCE_REPORT.md`.

## Bugs discovered

| # | Issue | Severity | Status |
|---|---|---|---|
| 1 | `unknown` readiness downgraded to `warning` | Medium | Fixed |
| 2 | `request.json` crashes (5 endpoints) | Medium | Fixed |
| 3 | `/api/conditions` permanent 503 | High (feature dead) | Fixed |
| 4 | Child/dependent questions dropped | High (wrong questionnaire) | Fixed |
| 5 | `applies_when` variants → false `possible` | High (wrong match) | Fixed |
| 6 | SLM tests can't read gz datasets | Medium (CI red) | Fixed |
| 7 | Malformed JSON = silent success on profile | Low | Fixed |
| 8 | No registration validation | Medium (security) | Fixed |
| 9 | No login brute-force protection | Medium | Fixed |
| 10 | Missing security headers | Low | Fixed |
| 11 | Guest scan: 4,411 exceptions/request, no guard | High | Partly fixed |
| 12 | `check-eligibility` unauthenticated, ~300 s, empty | High | **Open (architectural)** |
| 13 | `debug=True`/fixed port in `__main__` | High (deploy) | **Open (documented)** |
| 14 | Legacy readiness reads `get_profile_dict` | Medium (consistency) | **Open (documented)** |
| 15 | `SECRET_KEY` random per dev start | Low | **Open (documented)** |
| 16 | No CSRF tokens / CSP | Low–Medium | **Open (documented)** |
| 17 | `app/engine/questions.py` direct attribute write | Low (dead path) | **Open (documented)** |
| 18 | 8 schemes without conditions, 1 duplicate name | Info | Reported |
| 19 | DB failure prints raw traceback | Low | Reported |

Details and before/after evidence: `BUGS_FIXED.md`, `SECURITY_AUDIT.md`.

## Remaining issues

- `/api/check-eligibility`: still unauthenticated and multi-minute. Options (owner decision):
  (a) port to `pipeline.classify_all`, (b) require a session, (c) remove it and the archived callers.
- `app.py` `__main__`: debug/reload/port. Use gunicorn (already in `Procfile`) or make it env-driven.
- Legacy readiness/deep-analysis profile source; no contradictory results observed for mirrored fields,
  but inferred/dynamic facts are invisible to it.
- CSP/CSRF hardening; shared rate-limit store for multi-worker.
- `/api/v2/matches` POST budget overrun (71 s vs 20 s declared).

## Blocked / not tested

| Item | Reason |
|---|---|
| Admin OTP approval, pending-scheme approve/reject, main-admin TOTP | **BLOCKED** — no `ADMIN_EMAIL`/`ADMIN_PASSWORD`/TOTP secret configured (`Admin seed skipped`) |
| Google OAuth happy path | **BLOCKED** — requires a real Google credential; invalid-token rejection was tested |
| MyScheme scraper run (network, pagination, staging approval) | **NOT TESTED** — would hit the external site and write catalogue data; staging isolation and schema were inspected only |
| TLS/HSTS/cookie `Secure` | **BLOCKED** — local HTTP |
| Load beyond 25 concurrent readers | **NOT TESTED** — deliberately bounded |

## Production readiness

**NOT production-ready.** Functionally solid on the v2 path with a green automated suite, but the
unauthenticated 300-second scan and the debug-mode entry point must be addressed first. Full checklist:
`PRODUCTION_READINESS_CHECKLIST.md`.

## Reproduce

```bash
# isolated server
DATABASE_URL="sqlite:///audit_final2.db" python -c "from app import app; app.run(host='127.0.0.1', port=5057, debug=False, use_reloader=False, threaded=True)"

# automated suites
DATABASE_URL="sqlite:///final_regression.db" python -m pytest tests/ slm/tests/ -q
npx cypress run --config baseUrl=http://127.0.0.1:5057

# live audit, route sweep, integrity/performance
python scripts/audit/live_audit.py
python scripts/audit/route_sweep.py
python scripts/audit/integrity_perf.py instance/audit_final2.db
python scripts/audit/build_matrix.py
```

Artifacts: `scripts/audit/audit_results.json`, `route_sweep.json`, `integrity_perf.json`,
`api_matrix.md`.
