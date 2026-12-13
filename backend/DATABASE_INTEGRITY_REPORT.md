# Database Integrity Report — YojanaMitra

Database: isolated `instance/audit_test.db` (SQLite, seeded from the bundled catalogue; production
DB untouched). Measurements from `scripts/audit/integrity_perf.py` → `scripts/audit/integrity_perf.json`.

## Schema

29 tables. Core: `scheme`, `conditions`, `pending_scheme`, `scheme_source`, `scrape_log`,
`user`, `user_document`, `question_answers`, `user_profile_attributes`, `eligibility_results`,
`scheme_clarifications`, `scheme_flags`, `scheme_translation`, `feedback`, `application_feedback`,
`admin`, `admin_notification`, `local_admin_access`, `main_admin_authenticator`, `center_activity`.
v2 engine: `ym_user_attribute`, `ym_user_attribute_history`, `ym_attribute_definition`,
`ym_attribute_pair`, `ym_scheme_requirements`, `ym_inference`, `ym_match_run`, `ym_questionnaire_sheet`,
`ym_migration`.

## Integrity results

| Check | Result | Verdict |
|---|---|---|
| `PRAGMA foreign_key_check` | 0 violations | PASS |
| Conditions with no parent scheme | 0 | PASS |
| `ym_user_attribute` rows with no user | 0 | PASS |
| `ym_scheme_requirements` rows with no scheme | 0 | PASS |
| Schemas total / active | 4,411 / 4,397 | PASS |
| Duplicate scheme names (case-insensitive) | 1 pair | LOW |
| Schemes without conditions | 8 | INFO |
| Missing title / description / eligibility | 0 / 0 / 0 | PASS |
| Conditions total | 21,470 (4,403 schemes) | PASS |
| Conditions with blank `field` | 0 | PASS |
| Conditions with non-JSON `value` | 576 | INFO (stored as raw strings; `parsed_value` falls back to text) |
| Pending (unapproved) schemes | 0 | PASS |
| `user_profile_attributes` rows | 0 | PASS (legacy table unused, as intended) |
| `ym_user_attribute_history` rows | 2 | PASS |
| Legacy columns vs v2 store (sampled 50 users × 3 fields) | 0 mismatches | PASS |
| Unapproved schemes reachable by matching | no — matching reads `scheme where is_active=1`; staging lives in `pending_scheme` | PASS |

## Attribute write-path inventory

The audit searched every write touching user attributes.

| File | Function | Table | Operation | Uses central store? | Intentional |
|---|---|---|---|---|---|
| `ymcore/store.py` | `set_attributes` → `_apply` | `ym_user_attribute` (+ `ym_user_attribute_history`) | upsert + archive | **yes (canonical)** | yes |
| `ymcore/store.py` | `_archive` | `ym_user_attribute_history` | insert on change/clear | yes | yes |
| `ymcore/store.py` | `_apply` | legacy `user` columns | mirror of profile fields | yes | yes |
| `ymcore/api.py` | `put_profile`, `answers` | via `set_attributes` | write | yes | yes |
| `ymcore/pipeline.py` | `submit_answers` | via `set_attributes` | write | yes | yes |
| `ymcore/sheets.py` | `scan` / review | via `set_attributes` | write | yes | yes |
| `ymcore/questionnaire.py` | (build only) | — | read-only | n/a | yes |
| `app/engine/questions.py` | `process_answer` | `QuestionAnswer` (`question_answers`) | direct insert | **no** | legacy, dead path |
| `app.py` `/api/user/answer`, `/api/user/batch-answer` | legacy answers | via `_ym_save_legacy_answers` → `set_attributes` | write | yes (mapped) | yes |

**Finding (carried over, still open):** `app/engine/questions.py::process_answer` writes directly to
the legacy `QuestionAnswer` table instead of `set_attributes`. It is only reachable through the
legacy engine path, not through `/api/v2/*`; no live caller was found in the audited flows. Left
unchanged (removing it is an architectural decision), documented here. `user_profile_attributes`
stays empty because the migrator (`ymcore/migrate.py`) has already moved those rows.

## Round-trip verification (live, isolated DB)

Create → read → update → read → archive → verify history, performed through the HTTP API:

1. Register a user (`POST /api/register`) → 201.
2. `PUT /api/v2/profile` with 7 attributes (`gender`, `state`, `occupation`, `annual_income`,
   `caste`, `age`, `education`) → 200; all values normalised (`female`, `kerala`, `farmer`,
   `12th pass` → `higher_secondary`).
3. `GET /api/v2/profile` → the same values, each as a fact object
   (`value`, `display`, `kind`, `source`, `confirmed_at`, `stale`, `conflict`).
4. `PATCH` one field (`annual_income` 150000 → 300000) → 200; `gender`/`state` preserved.
5. `GET /api/v2/profile/history` → non-empty after updates (archival rows written by `_archive`).
6. Wrong-type value (`age: "not-a-number"`) → 400; invalid enum (`gender: "martian"`) → 400 — no
   partial write.
7. Malformed JSON body → 400 (fixed in this audit; previously a silent 200 no-op).
8. Legacy columns mirrored: `user.gender/state/occupation` matched the v2 store for all sampled users.

Concurrency: 25 parallel profile reads all returned 200, no lock errors (SQLite WAL not enabled but
reads are served from separate connections; writes are serialised by the single-flight per-user
match lock and short transactions).

## Observations / risks

- **SQLite in deployment**: `app.py` refuses sqlite when `RENDER`/`VERCEL`/production is set — good.
  Local sqlite has no busy-timeout tuning; concurrent writes can raise "database is locked" under
  load. Not observed at 25 concurrent readers.
- **576 raw-string condition values** are legal data (text targets like `"High School"`), not
  corruption; consumers use `parsed_value` with a text fallback.
- **8 schemes without conditions** evaluate as `possible` (never eligible) — correct fail-safe.
- **1 duplicate scheme name** — harmless (different ids), but worth a dedupe review in ingestion.
- No partially written records were found after failed requests (registration validation, profile
  validation and answer validation all short-circuit before the commit).
