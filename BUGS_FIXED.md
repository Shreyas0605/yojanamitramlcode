# Bugs Fixed — YojanaMitra

All changes are additive/defensive; no subsystem was rewritten, no data fabricated, no test weakened.
Uncommitted user work (`static/auth.html`, `static/local_admin.html`, `static/profile_setup.html`) was
left untouched.

---

## 1. `unknown` readiness status was downgraded to `warning`
- **Problem**: missing eligibility data was reported as a warning instead of unknown.
- **Root cause**: both readiness normalisation blocks mapped any unrecognised status to `warning`.
- **Files**: `app.py` (`_READINESS_UNKNOWN_ONLY`, `_readiness_downgrade_unknown`).
- **Change**: `unknown` is preserved; the guard is applied in both blocks.
- **Regression test**: existing readiness tests in `tests/test_ymcore.py`; guard presence verified
  (5 references in `app.py`) after all later edits.
- **Before/after**: unknown → warning; now unknown → unknown.

## 2. Unsafe `request.json` crashed endpoints on malformed bodies
- **Problem**: `request.json` raises on a non-JSON or empty body → HTTP 500.
- **Root cause**: direct attribute access.
- **Files**: `app.py` — `/api/chat`, `/api/check-eligibility`, `/api/register`, `/api/login`,
  `/api/classifier/deep-analysis`.
- **Change**: `request.get_json(silent=True) or {}`.
- **Verified**: malformed JSON returns 400/401/404, never 500 (live audit).

## 3. `/api/conditions` always returned 503
- **Problem**: `GET /api/conditions` → `503 {"error": "Conditions data unavailable"}`; the dashboard's
  Phase-1 match grid silently rendered zero schemes.
- **Root cause**: the endpoint only read `all_extracted_conditions.json`, which is not shipped or
  generated anywhere; the same conditions exist in the `conditions` table (21,470 rows / 4,403 schemes).
- **Files**: `app.py` (`_conditions_from_db`, `get_all_conditions`).
- **Change**: file-first, then a DB-backed rebuild in the exact flat shape the client evaluator reads
  (`{scheme_id: {"conditions": {field: value/list/…}}}`), 24 h cache, `?refresh=1` to rebuild.
  Operators the client cannot represent (`neq`, `not_one_of`, `exists`, `gt`, …) set
  `custom_verification_required: true` so a scheme is never reported eligible on incomplete evidence.
  No values were invented — they are the persisted conditions.
- **Regression test**: `tests/test_conditions_endpoint.py` (2 tests).
- **Before/after**: 503 → 200 with 4,403 schemes (~120 ms first call).

## 4. Dependent/child questionnaire questions were dropped instead of gated
- **Problem**: 3 tests failed. When a parent answer was unknown, a dependent question (e.g.
  `ration_card_type`, child school class) was replaced by the parent question and never shown, and the
  AMR sheet omitted the dependent item.
- **Root cause**: `questionnaire.build` deleted the child slot in the dependency pass (and in the
  `num_children` pass) instead of emitting it with `show_if`.
- **Files**: `ymcore/questionnaire.py`.
- **Change**: keep the child, add its parent to the list, set
  `show_if = {attribute, op, value}` (inverted to `ne` for `form_hidden_if`); the child-count pass now
  sets `show_if = {num_children, gt, 0}`. Ordering already guarantees parent-before-child.
- **Regression tests**: `test_child_questions_wait_until_profile_confirms_a_child`,
  `test_questionnaire_dependency_show_if`, `test_sheet_generation_and_scan_mapping` (all previously
  failing; now pass).
- **Before/after**: 1 question → 2 questions with correct `show_if`.

## 5. `applies_when` variants were mistaken for a reused dynamic attribute
- **Problem**: `test_applies_when_definition_is_not_a_condition_for_everyone` failed —
  a plains FPO with 350 members was `possible` instead of `eligible`.
- **Root cause**: `evaluate_entry` marks a dynamic `x_*` attribute "ambiguous" when two requirements
  share it with different text. Here the two requirements were deliberate variants distinguished by
  `applies_when` (300 members for plains, 100 for hilly). Both were converted into verbatim condition
  questions → UNKNOWN → `possible`.
- **Files**: `ymcore/pipeline.py`.
- **Change**: collect each requirement's `applies_when` signature; only treat an attribute as
  ambiguous when text differs and the variants are fewer than the texts (i.e. no discriminator).
- **Regression test**: the existing extraction-v3 test (now passes).
- **Before/after**: `possible` → `eligible`.

## 6. SLM test suite could not read the shipped training data
- **Problem**: 4 failures in `slm/tests/test_slm.py` with `FileNotFoundError: synth_train.jsonl`.
- **Root cause**: the repository ships `synth_train.jsonl.gz` / `synth_train_v2.jsonl.gz` (3–5 MB);
  the test loader only opened the uncompressed name. Decompressed SHA-256 prefixes match
  `MANIFEST.sha256` exactly (`c7ca4480…`, `35c9b253…`), so the data is authentic.
- **Files**: `slm/tests/test_slm.py` (`jl` helper).
- **Change**: transparent `.gz` fallback (keeps the manifest integrity untouched).
- **Before/after**: 4 failed → 28 passed (`slm/tests/test_slm.py`).

## 7. Malformed JSON silently "succeeded" on profile save
- **Problem**: `PUT /api/v2/profile` with a non-JSON body returned `200 {"ok": true}` and saved
  nothing — a client could believe a save happened.
- **Files**: `ymcore/api.py` (`put_profile`).
- **Change**: missing/invalid body → `400 validation_failed`.
- **Verified**: live audit case "profile malformed JSON" now 400.

## 8. Registration accepted invalid email, 1-char password, non-numeric mobile
- **Problem**: `POST /api/register` created accounts with `email: "not-an-email"`, `password: "1"`,
  `mobile: "abc"`.
- **Files**: `app.py` (`register`).
- **Change**: email regex + 254-char cap, password ≥ 8, mobile 10–15 digits (same rules already used by
  the local-admin endpoint), mobile normalised before storage.
- **Verified**: 400 for each invalid payload, 201 for valid; Cypress smoke still 201.

## 9. No brute-force protection on login
- **Problem**: 12 consecutive wrong-password logins → 12 × 401 in <1 s.
- **Files**: `app.py` (`login`, `_login_rate_limited`, `_login_note_failure`).
- **Change**: in-process sliding window, 10 failures/IP and 5/email per 300 s → `429`; configurable via
  `LOGIN_RATE_MAX_PER_IP`, `LOGIN_RATE_MAX_PER_EMAIL`, `LOGIN_RATE_WINDOW_S`.
- **Verified**: attempts 11–12 return 429; valid logins unaffected (pytest 116 pass, Cypress 11 pass).

## 10. Missing security headers
- **Files**: `app.py` (`add_security_headers`).
- **Change**: `X-Content-Type-Options: nosniff`, `X-Frame-Options: SAMEORIGIN`, `Referrer-Policy`,
  `Permissions-Policy`. CSP deferred (inline scripts would break; documented).
- **Verified**: headers present on `/api/health`.

## 11. Guest eligibility scan: 4,411 exceptions + 4,411 queries per request, no concurrency guard
- **Problem**: `/api/check-eligibility` logged `Answer-aware check failed: 'TempUser' object has no
  attribute 'id'` once per scheme and allowed unlimited concurrent full scans.
- **Files**: `app.py` (`TempUser.id`, `no_prior_answers = set()` passed to
  `evaluate_single_scheme`, `_check_eligibility_lock`, `_check_eligibility_scan`).
- **Verified**: no warning spam in the server log after the change; a concurrent scan now returns 429.
- **Still open**: the endpoint remains unauthenticated and takes ~300 s — architectural fix documented
  in `SECURITY_AUDIT.md` / `PERFORMANCE_REPORT.md`.

---

## Test deltas

| Suite | Before | After |
|---|---|---|
| `pytest tests/ slm/tests/` | 106 passed, 8 failed (295 s) | **116 passed, 0 failed (342 s)** |
| Cypress smoke + UI | 5 passed (smoke only) | **11 passed, 0 failed** (smoke 5 + UI 6) |
| Live HTTP audit | 62 passed, 7 failed, 1 skipped | **66 passed, 3 failed, 1 skipped** |
| Unauthenticated GET sweep | 1 × 503 | **0 × 5xx** |

Remaining live-audit failures: `check-eligibility` (architectural, unchanged by design) and the
`Secure` cookie flag (expected on local HTTP). The skip is a scheme that returned no clarification
questions because it was already decidable.
