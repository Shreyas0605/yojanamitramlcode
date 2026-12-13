# Security Audit — YojanaMitra

Scope: isolated local instance (`127.0.0.1:5057`, `DATABASE_URL=sqlite:///audit_test.db`), authorized
black-box testing with a normal user account, a pending local-admin account and anonymous probes.
No load or destructive tests were run against the production database.

Severity scale: **Critical** (remote takeover / auth bypass), **High** (data exposure or DoS),
**Medium** (weakened defence), **Low** (hardening), **Info**.

## Findings

### S1 — `/api/check-eligibility` is unauthenticated and takes minutes — HIGH (mitigated, not removed)
- **Reproduction**: `POST /api/check-eligibility {"age":30,"income":100000,"occupation":"farmer"}` with no cookie.
- **Actual**: HTTP 200 after 134 s / 207 s / 244 s / >400 s (measurements across runs), body
  `{"conflicts": [], "has_conflicts": false, "questions": [], "schemes": []}` — a full O(4411-scheme)
  scan that returns nothing useful for the payload. While it runs, unrelated requests are starved.
- **Impact**: any anonymous client can occupy a worker for 3–7 minutes; several requests degrade the
  whole app. Confirmed in-run: 42 unrelated GETs failed to connect while a scan was in flight.
- **Root cause**: the legacy per-scheme engine (`app/engine_compat.Orchestrator.evaluate_single_scheme`)
  is ~200× slower than the v2 engine and performs a per-scheme clarification query that raised on the
  guest `TempUser` (no `id`) for every scheme — 4,411 exceptions and 4,411 queries per request.
- **Fixed**: removed the per-scheme clarification query for guests (`TempUser.id = None`,
  `user_disqualifications=set()`), and added a single-flight lock so only one scan runs at a time
  (second concurrent request gets `429`).
- **Still open**: unauthenticated access and the multi-minute latency. This is an architectural
  decision — see *Recommended remediation*.

### S2 — Login had no brute-force protection — MEDIUM (fixed)
- **Reproduction**: 12 consecutive `POST /api/login` with wrong passwords → 12 × `401`, elapsed 0 s.
- **Fixed**: in-process sliding window (default 10 failures/IP and 5 failures/email per 300 s →
  `429 Too many failed login attempts`). Verified: attempts 11 and 12 return `429`.
- **Limitation**: state is per process; multi-worker deployments need a shared limiter (Redis or a
  reverse-proxy limit). Tunable with `LOGIN_RATE_MAX_PER_IP`, `LOGIN_RATE_MAX_PER_EMAIL`,
  `LOGIN_RATE_WINDOW_S`.

### S3 — Registration accepted arbitrary email / 1-character password / non-numeric mobile — MEDIUM (fixed)
- **Reproduction**: `POST /api/register {"name":"A","email":"not-an-email","password":"1","mobile":"abc"}` → `201`.
- **Fixed**: email format + length, password ≥ 8 characters, mobile digit/length checks (same rules
  the local-admin endpoint already enforced). Verified 400 for each, 201 for a valid payload.

### S4 — Missing standard security headers — LOW (fixed)
- **Reproduction**: `GET /api/health` → no `X-Content-Type-Options`, `X-Frame-Options`, CSP.
- **Fixed**: added `X-Content-Type-Options: nosniff`, `X-Frame-Options: SAMEORIGIN`,
  `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy`.
- **CSP intentionally not added**: every page uses inline scripts/handlers, so a strict policy would
  require a nonce/hash migration. Tracked as follow-up.

### S5 — Session cookie lacks `Secure` in non-production — LOW (accepted for dev)
- **Reproduction**: `Set-Cookie: session=…; HttpOnly; Path=/`.
- **Assessment**: `HttpOnly` and `SameSite=Lax` are set; `Secure` is enabled when `RENDER` /
  `FLASK_ENV=production`. Correct for local HTTP; must be confirmed as `Secure` on a TLS deployment.

### S6 — Legacy entry point runs Flask with `debug=True, use_reloader=True` on port 5000 — HIGH
- **Evidence**: `app.py` `__main__` → `app.run(debug=True, use_reloader=True, host='0.0.0.0', port=5000)`.
- **Impact**: if this entry point is ever used in production, the Werkzeug interactive debugger is
  exposed (RCE once the PIN/console is reached) and the `PORT` env var is ignored (breaks Platform
  deploys). The provided `gunicorn`/`Procfile` path does not enable debug.
- **Not changed**: the `__main__` block is the documented local dev entry point and the deploy files
  use gunicorn. Recommend `debug=bool(os.getenv('FLASK_DEBUG'))` and `port=int(os.getenv('PORT', 5000))`.
- **Verified in the isolated run**: `debug=False` server does not leak tracebacks
  (`GET /nonexistent-trigger-error-path` → clean 404).

### S7 — `SECRET_KEY` regenerated each start when unset — MEDIUM
- **Evidence**: two separate processes produced different keys (`a3180e78…`, `816c2a62…`).
- **Impact**: restart logs every user out. Production raises a clear error if unset (good), but the
  dev default silently invalidates sessions.
- **Recommendation**: persist a generated dev key (`.flask-secret`) or document `SECRET_KEY`.

### S8 — Database connection failure surfaces a raw SQLAlchemy traceback — LOW
- **Reproduction**: `DATABASE_URL=sqlite:////nonexistent_dir/x.db python -c "from app import app"` →
  `sqlalchemy.exc.OperationalError … unable to open database file` with a full stack trace.
- **Impact**: startup diagnostics, not a remote leak. Recommend catching and printing a one-line
  actionable error.

## Checks that passed

| Check | Result |
|---|---|
| SQL injection on login (`' OR 1=1--`) | `401`, parameterised ORM queries |
| SQL injection via profile attributes | normalised/rejected, no error surface |
| Reflected XSS in `/api/chat` | payload not echoed raw (stripped/escaped) |
| Path traversal `GET /../etc/passwd` | 404 |
| Encoded traversal `GET /static/..%2F..%2Fapp.py` | 404 |
| IDOR `GET /api/view-document/1` (other user's doc) | 401/403 |
| IDOR `GET /api/v2/center/users/1/profile` | 403 `local_admin_only` |
| Mass assignment `isAdmin:true` on register | ignored (`isAdmin` false) |
| Admin endpoints as normal user | 403 on `/api/admin/users`, `/api/admin/stats`, `/api/admin/pending-schemes`, `/api/v2/admin/requirements/status` |
| Admin endpoints as pending local admin | 403 |
| Center endpoints anonymous | 403 `local_admin_only` |
| Google auth with invalid credential | 400/401 |
| 200 KB request body | handled (200), no crash |
| Malformed JSON on chat/register/login/audit/eligibility | 400/401/404, no 500 |
| Unauthenticated profile read | 401 |
| Logout | session cleared, subsequent `/api/user` → 401 |
| Debug traceback in response | none (debug disabled server) |

## Not tested / blocked

- **Admin OTP approval flow** (main-admin Google Authenticator, pending-scheme approve/reject):
  BLOCKED — no `ADMIN_EMAIL`/`ADMIN_PASSWORD`/TOTP secret is configured in this environment
  (`Admin seed skipped`). Permission boundaries were verified with negative tests instead.
- **CSRF**: the app is a same-site cookie API with no CSRF tokens on state-changing endpoints.
  `SameSite=Lax` blocks cross-site POSTs in modern browsers, but a token would be required for full
  assurance. Rated LOW/MEDIUM, not exploited in scope.
- **TLS / HSTS / cookie `Secure`**: requires a deployed HTTPS host.
- **File upload validation** beyond authentication checks: upload path requires an authenticated user
  and image processing; only the auth boundary was verified.

## Recommended remediation (in order)

1. Replace the `/api/check-eligibility` body with `pipeline.classify_all` (or require a session) and
   delete the archived callers (`static/index.html.backup`, `index_b68767d_utf8.html`) — removes the
   multi-minute unauthenticated scan.
2. Move the login limiter to a shared store before running more than one worker.
3. Add CSP via nonces once inline handlers are externalised.
4. Adopt `debug=env` / `PORT` in the `__main__` block; persist a dev `SECRET_KEY`.
