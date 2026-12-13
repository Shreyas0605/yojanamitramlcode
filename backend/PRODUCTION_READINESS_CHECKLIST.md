# Production Readiness Checklist — YojanaMitra

Legend: **PASS** (verified by execution), **FAIL** (verified defect), **BLOCKED** (environment/credential
unavailable), **NOT TESTED** (out of scope in this run).

## Application baseline

| Item | Status | Evidence |
|---|---|---|
| Clean Python import | PASS | 148 rules imported |
| `py_compile` on changed modules | PASS | `app.py`, `ymcore/api.py`, `pipeline.py`, `questionnaire.py` |
| Route registration | PASS | 148 rules / 132 API |
| Database initialization | PASS | 29 tables, migrations applied, catalogue seeded |
| Starts without AI credentials | PASS | 148 routes with Gemini/NVIDIA/Anthropic unset |
| Startup time | PASS | index 4.7–6.4 s, warmed asynchronously |
| `PORT` env honoured | FAIL | `__main__` hard-codes `port=5000` |
| Debug mode off in deploy | FAIL (entry point) | `app.run(debug=True, use_reloader=True)`; gunicorn path OK |
| `SECRET_KEY` stable across restarts | FAIL | random per process when unset |
| DB failure produces a controlled error | FAIL | raw SQLAlchemy traceback |
| Static file serving | PASS | landing/auth/profile/dashboard served |

## Authentication & authorization

| Item | Status | Evidence |
|---|---|---|
| Registration (valid/duplicate/missing/unicode) | PASS | 201 / 400 / 400 / 201 |
| Registration input validation | PASS | email/password/mobile rejected with 400 |
| Login (valid/invalid/nonexistent/malformed) | PASS | 200 / 401 / 401 / 401 |
| SQL injection on login | PASS | parameterised, 401 |
| Session creation / persistence | PASS | cookie set, `/api/user` 200 |
| Logout invalidates session | PASS | `/api/user` 401 after logout |
| Session cookie flags | PASS (dev) | HttpOnly + SameSite=Lax; `Secure` only in production |
| Brute-force protection | PASS | 429 after 10 failures/IP in 5 min |
| CSRF protection | FAIL | no tokens; SameSite=Lax mitigates |
| Admin endpoints blocked for users | PASS | 403 on stats/users/pending |
| Center endpoints blocked for anonymous | PASS | 403 `local_admin_only` |
| Local-admin approval gate | PASS | pending → 403 on login |
| Admin OTP / approval workflow | BLOCKED | no admin/TOTP configured |
| Google OAuth live flow | BLOCKED | needs real credential; invalid token rejected |
| IDOR on documents / center profiles | PASS | 401/403 |

## Profile & attribute integrity

| Item | Status | Evidence |
|---|---|---|
| 57 mapped form fields normalised | PASS | live PUT/PATCH incl. case/whitespace variants |
| Single write path (`set_attributes`) | PASS | inventory in `DATABASE_INTEGRITY_REPORT.md` |
| Legacy columns mirrored | PASS | 0 mismatches in sample |
| `user_profile_attributes` unused | PASS | 0 rows |
| History/archival | PASS | `/api/v2/profile/history` non-empty after updates |
| Invalid enum / wrong type rejected | PASS | 400, no partial write |
| Malformed JSON rejected | PASS | 400 |
| No direct writers bypassing the store | FAIL (low) | `app/engine/questions.py::process_answer` (legacy, unreachable from v2) |

## Scheme data

| Item | Status | Evidence |
|---|---|---|
| Scheme count | PASS | 4,411 total / 4,397 active |
| Required fields present | PASS | 0 missing title/description/eligibility |
| Conditions data | PASS | 21,470 rows, 4,403 schemes |
| Broken relationships | PASS | 0 orphans, 0 FK violations |
| Staging cannot reach matching | PASS | matching reads active schemes only; `pending_scheme` separate |
| Scraper end-to-end | NOT TESTED | external network / catalogue writes |
| Duplicate schemes | FAIL (low) | 1 duplicate name |
| Schemes without conditions | INFO | 8 (evaluated as `possible`, never eligible) |

## Matching & readiness

| Item | Status | Evidence |
|---|---|---|
| Deterministic matching over full catalogue | PASS | 2.1 s, 4,397 schemes, no per-scheme LLM |
| No duplicate ids across buckets | PASS | unique check |
| Match vs scheme detail agreement | PASS | sampled scheme agrees |
| Empty / partial profile handled | PASS | no crash, questions generated |
| Readiness init/verdict | PASS | auth gate, 404/400 cases, taxonomy |
| Unknown never downgraded to warning | PASS | guard present in both blocks |
| Saved answers reused across endpoints | PASS | snapshot-based |
| Legacy readiness reads v2 snapshot | FAIL | still `get_profile_dict` |

## AI

| Item | Status | Evidence |
|---|---|---|
| All AI features on the shared LLM router | PASS | grep + live calls |
| Chatbot grounded in user snapshot | PASS | snapshot context builder |
| Prompt injection | PASS | no system-prompt leakage |
| PII stripped for contextual AI | PASS | code + response review |
| AI cannot override deterministic eligibility | PASS | verdicts from `logic.compare` |
| Chat latency | PASS | ~2.5 s |
| Missing provider fallback | PASS | graceful message, matching unaffected |

## Security

| Item | Status | Evidence |
|---|---|---|
| SQLi / XSS / traversal / IDOR | PASS | probes returned 401/403/404 |
| Mass assignment | PASS | `isAdmin` ignored |
| Oversized payload | PASS | 200 KB handled |
| Security headers | PASS (partial) | nosniff/no-frame/referrer added; CSP missing |
| Unauthenticated expensive endpoint | FAIL | `/api/check-eligibility` ~300 s, empty result |
| Error information leakage | PASS | no traceback with debug off |

## Performance & operations

| Item | Status | Evidence |
|---|---|---|
| Profile read p95 @25 users | PASS | 159 ms, 0 errors |
| Matching latency | PASS | 2.1 s deterministic |
| First POST matches within budget | FAIL | 71 s vs 20 s declared |
| Legacy eligibility scan | FAIL | ~300 s |
| Background extraction queue | PASS | queues, recovers, labelled `analysis_in_progress` |
| Startup index warm-up | PASS | async, non-blocking |
| Log noise | PASS (after fix) | no more 4,411 warnings per guest scan |

## Testing & regression

| Item | Status | Evidence |
|---|---|---|
| Full pytest suite | PASS | 116/116 |
| SLM suite | PASS | 28/28 |
| Cypress smoke | PASS | 5/5 |
| Cypress UI flows | PASS | 6/6 |
| No regressions from fixes | PASS | baseline 106→116, failures 8→0 |
| Test data isolation | PASS | isolated DBs only; production DB untouched |

## Recommendation

**Do not deploy to production in the current state.** The modern application path (registration,
profile, deterministic matching, AI chat, readiness) is verified and now green, but two HIGH items
must be resolved first:

1. Remove, authenticate, or re-implement `/api/check-eligibility` — it is an anonymous 5-minute
   full-catalogue scan that returns no usable data.
2. Make the server entry point production-safe (`debug=False`, honour `PORT`) or guarantee gunicorn is
   the only entry point.

Then address, in order: legacy readiness on the v2 snapshot, shared login rate limiter, CSP/CSRF,
`SECRET_KEY` persistence, and the `POST /api/v2/matches` budget. With those done, the application is a
reasonable candidate for a staged production rollout.
