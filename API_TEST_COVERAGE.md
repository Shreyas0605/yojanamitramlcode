# API Test Coverage — YojanaMitra

Generated from the live Flask route table (`scripts/audit/build_matrix.py`) and executed against an
isolated instance (`DATABASE_URL=sqlite:///audit_test.db`, `127.0.0.1:5057`).

## Summary

| Metric | Value |
|---|---|
| Total registered Flask rules | 148 |
| API routes (`/api/*`) | 132 |
| Non-API (static/HTML) rules | 16 |
| Routes exercised by the unauthenticated GET sweep | 54 / 54 GET routes |
| Routes exercised with an authenticated user session | 41 |
| Routes exercised with admin/local-admin (negative tests) | 12 |
| Mutating routes exercised directly | 14 (register, login, logout, profile PUT/PATCH, answers, matches POST, audit-init, audit-verdict, chat, contextual-ai, check-eligibility, local-admin register/login, strict-audit) |
| 5xx responses in the final sweep | 0 |

Anonymous-sweep status codes (final): `200` × 12, `400` × 1, `401` × 25, `403` × 16, `503` × 0.

Auth classification is derived from the view's guard and confirmed by probing:

| Guard | Routes |
|---|---|
| User session (`/api/v2/*`, profile, answers, matches, chat, readiness) | 51 |
| Admin (`/api/admin/*`, `/api/v2/admin/*`) | 42 |
| Local admin / center (`/api/v2/center/*`, `/api/local-admin/me|login`) | 13 |
| Public (health, config, schemes list/detail, register/login, conditions, public-stats) | 26 |

## What was verified per group

| Group | Evidence |
|---|---|
| Auth (`/api/register`, `/api/login`, `/api/logout`, `/api/user`, `/api/auth/google`) | 22 live cases: valid/duplicate/missing/malformed/unicode, SQLi payload, wrong password, nonexistent account, session set/clear, cookie flags, unauth 401, invalid Google credential rejected 400/401 |
| Profile (`/api/v2/profile`, `/history`, `/answers`, `/attributes`) | 12 live cases: full PUT, GET round-trip, case/whitespace normalization, single-field PATCH preserving others, invalid enum 400, null/empty, unicode, wrong type 400, history non-empty, malformed JSON 400 |
| Matching (`POST/GET /api/v2/matches`, `/progress`) | 7 live cases incl. duplicate-id check, bucket coverage (>1000 schemes), cross-check against `/api/v2/schemes/<id>/eligibility`, latency measured |
| Readiness (`/api/chat/audit-init`, `/api/chat/audit-verdict`) | 7 live cases: auth gate, query→scheme resolution, verdict taxonomy, invalid scheme 404, missing scheme_id 400, malformed JSON |
| AI (`/api/chat`, `/api/contextual-ai`, `/api/current-ai`) | 8 live cases: valid/empty/oversized prompts, Kannada input, prompt-injection probe, empty body |
| Admin | 12 negative cases: normal user and pending local admin get 403 on stats/users/pending-schemes; anonymous gets 403 on `/api/v2/admin/requirements/status` and `/api/v2/center/*` |
| Local admin | register validation (400 invalid email/weak password), 201 valid, 409 duplicate, 403 login before approval, 401 `/me` |
| Legacy endpoints | `check-eligibility` measured (see performance), `recommendations`, `recommendations_old`, `classify`, `documents*`, `feedback*`, `translate*` probed for auth/status |
| Sheets/OMR | covered by unit tests (`tests/test_ymcore.py`), not by the live sweep (requires image upload) |

## Endpoint-by-endpoint matrix

`Anonymous probe` is the status returned to an unauthenticated GET (mutating routes are not probed
to avoid side effects; they were tested individually where listed above).

| # | Method | Path | Auth | Anonymous probe | View function |
|---|--------|------|------|------------------|---------------|
| 1 | GET | `/api/admin/accuracy` | admin | 403 (anon GET) | `get_accuracy_analytics` |
| 2 | GET | `/api/admin/local-admin-requests` | admin | 403 (anon GET) | `admin_local_admin_requests` |
| 3 | POST | `/api/admin/local-admin-requests/<int:request_id>/decision` | admin | not probed (mutating) | `admin_decide_local_admin_request` |
| 4 | GET | `/api/admin/local-admin-security` | admin | 403 (anon GET) | `admin_local_admin_security_status` |
| 5 | POST | `/api/admin/local-admin-security/confirm` | admin | not probed (mutating) | `admin_local_admin_totp_confirm` |
| 6 | POST | `/api/admin/local-admin-security/reset` | admin | not probed (mutating) | `admin_local_admin_totp_reset` |
| 7 | POST | `/api/admin/local-admin-security/setup` | admin | not probed (mutating) | `admin_local_admin_totp_setup` |
| 8 | GET | `/api/admin/local-admins` | admin | 403 (anon GET) | `admin_list_local_admins` |
| 9 | POST | `/api/admin/local-admins/<int:access_id>/access` | admin | not probed (mutating) | `admin_set_local_admin_access` |
| 10 | POST | `/api/admin/login` | admin | not probed (mutating) | `admin_login` |
| 11 | GET | `/api/admin/me` | admin | 401 (anon GET) | `check_admin_session` |
| 12 | GET | `/api/admin/notifications` | admin | 403 (anon GET) | `get_admin_notifications` |
| 13 | POST | `/api/admin/notifications/<int:notification_id>/mark-read` | admin | not probed (mutating) | `mark_notification_read` |
| 14 | GET | `/api/admin/pending-schemes` | admin | 403 (anon GET) | `get_pending_schemes` |
| 15 | PUT | `/api/admin/pending-schemes/<int:scheme_id>` | admin | not probed (mutating) | `update_pending_scheme` |
| 16 | POST | `/api/admin/pending-schemes/<int:scheme_id>/approve` | admin | not probed (mutating) | `approve_pending_scheme` |
| 17 | POST | `/api/admin/pending-schemes/<int:scheme_id>/reject` | admin | not probed (mutating) | `reject_pending_scheme` |
| 18 | POST | `/api/admin/pending/approve-all` | admin | not probed (mutating) | `approve_all_pending_schemes` |
| 19 | POST | `/api/admin/pending/batch-approve` | admin | not probed (mutating) | `batch_approve_pending_schemes` |
| 20 | POST | `/api/admin/pending/batch-reject` | admin | not probed (mutating) | `batch_reject_pending_schemes` |
| 21 | POST | `/api/admin/pending/reject-all` | admin | not probed (mutating) | `reject_all_pending_schemes` |
| 22 | POST | `/api/admin/schemes/bulk-delete` | admin | not probed (mutating) | `bulk_delete_schemes` |
| 23 | GET | `/api/admin/scrape-logs` | admin | 401 (anon GET) | `get_scrape_logs` |
| 24 | GET | `/api/admin/scrape-sources` | admin | 401 (anon GET) | `get_scrape_sources` |
| 25 | POST | `/api/admin/scrape-sources` | admin | not probed (mutating) | `create_scrape_source` |
| 26 | DELETE | `/api/admin/scrape-sources/<int:source_id>` | admin | not probed (mutating) | `delete_scrape_source` |
| 27 | GET | `/api/admin/scrape-status` | admin | 401 (anon GET) | `get_scrape_status` |
| 28 | GET | `/api/admin/stats` | admin | 403 (anon GET) | `admin_get_stats` |
| 29 | POST | `/api/admin/stop-scrape` | admin | not probed (mutating) | `stop_scraping` |
| 30 | POST | `/api/admin/trigger-scrape` | admin | not probed (mutating) | `trigger_manual_scrape` |
| 31 | GET | `/api/admin/users` | admin | 403 (anon GET) | `admin_get_users` |
| 32 | DELETE | `/api/admin/users/<int:user_id>` | admin | not probed (mutating) | `admin_delete_user` |
| 33 | POST | `/api/admin/users/delete-test` | admin | not probed (mutating) | `admin_delete_test_users` |
| 34 | GET | `/api/ai-status` | public | 200 (anon GET) | `ai_status` |
| 35 | POST | `/api/ai/distill-questions` | public | not probed (mutating) | `distill_questions_api` |
| 36 | POST | `/api/auth/google` | public | not probed (mutating) | `google_auth` |
| 37 | POST | `/api/chat` | user session | not probed (mutating) | `chat` |
| 38 | POST | `/api/chat/audit-init` | user session | not probed (mutating) | `audit_init` |
| 39 | POST | `/api/chat/audit-verdict` | user session | not probed (mutating) | `audit_verdict` |
| 40 | POST | `/api/check-eligibility` | public | not probed (mutating) | `check_eligibility` |
| 41 | POST | `/api/classifier/deep-analysis` | user session | not probed (mutating) | `run_deep_analysis` |
| 42 | GET | `/api/classify` | user session | 401 (anon GET) | `api_classify_schemes` |
| 43 | GET | `/api/conditions` | public | 200 (anon GET) | `get_all_conditions` |
| 44 | GET | `/api/config` | public | 200 (anon GET) | `get_config` |
| 45 | POST | `/api/contextual-ai` | public | not probed (mutating) | `contextual_ai` |
| 46 | GET | `/api/current-ai` | public | 200 (anon GET) | `get_current_ai` |
| 47 | POST | `/api/deep-eligibility-search` | user session | not probed (mutating) | `deep_eligibility_search` |
| 48 | GET | `/api/documents` | user session | 401 (anon GET) | `get_user_documents` |
| 49 | POST | `/api/documents/<int:doc_id>` | user session | not probed (mutating) | `delete_document` |
| 50 | GET | `/api/documents/cross-validate` | user session | 401 (anon GET) | `cross_validate_documents` |
| 51 | POST | `/api/documents/sync-profile` | user session | not probed (mutating) | `sync_profile_from_vault` |
| 52 | POST | `/api/documents/upload` | user session | not probed (mutating) | `upload_document` |
| 53 | POST | `/api/feedback` | user session | not probed (mutating) | `submit_feedback` |
| 54 | POST | `/api/feedback/<int:feedback_id>` | user session | not probed (mutating) | `submit_outcome` |
| 55 | GET | `/api/feedback/all` | user session | 401 (anon GET) | `get_my_feedback` |
| 56 | GET | `/api/feedback/pending` | user session | 401 (anon GET) | `get_pending_followups` |
| 57 | POST | `/api/generate-resolve-questions` | user session | not probed (mutating) | `generate_resolve_questions` |
| 58 | GET | `/api/health` | public | 200 (anon GET) | `health_check` |
| 59 | POST | `/api/local-admin/login` | local admin | not probed (mutating) | `local_admin_login` |
| 60 | GET | `/api/local-admin/me` | local admin | 401 (anon GET) | `local_admin_me` |
| 61 | POST | `/api/local-admin/register` | public | not probed (mutating) | `local_admin_register` |
| 62 | POST | `/api/login` | public | not probed (mutating) | `login` |
| 63 | GET,POST | `/api/logout` | user session | not probed (mutating) | `logout` |
| 64 | POST | `/api/portal-helper/start` | public | not probed (mutating) | `api_start_portal_helper` |
| 65 | GET | `/api/predictive/lifecycle` | user session | 200 (anon GET) | `lifecycle_forecast` |
| 66 | GET | `/api/profile` | user session | 401 (anon GET) | `get_profile_for_desktop` |
| 67 | POST | `/api/profile` | user session | not probed (mutating) | `save_profile` |
| 68 | GET | `/api/public-stats` | public | 200 (anon GET) | `public_stats` |
| 69 | POST | `/api/readiness/re-evaluate` | user session | not probed (mutating) | `readiness_reevaluate` |
| 70 | GET | `/api/recommendations` | user session | 401 (anon GET) | `classifier_recommendations` |
| 71 | POST | `/api/recommendations/readiness-reclassify` | user session | not probed (mutating) | `readiness_reclassify` |
| 72 | POST | `/api/recommendations/refresh-with-readiness` | user session | not probed (mutating) | `refresh_recommendations_with_readiness` |
| 73 | GET | `/api/recommendations_old` | user session | 401 (anon GET) | `get_recommendations` |
| 74 | POST | `/api/register` | public | not probed (mutating) | `register` |
| 75 | POST | `/api/resolve-questions` | user session | not probed (mutating) | `resolve_questions_bulk` |
| 76 | GET | `/api/schemes` | public | 200 (anon GET) | `get_schemes` |
| 77 | POST | `/api/schemes` | public | not probed (mutating) | `create_scheme` |
| 78 | GET | `/api/schemes/<int:scheme_id>` | public | 200 (anon GET) | `get_scheme` |
| 79 | PUT | `/api/schemes/<int:scheme_id>` | public | not probed (mutating) | `update_scheme` |
| 80 | DELETE | `/api/schemes/<int:scheme_id>` | public | not probed (mutating) | `delete_scheme` |
| 81 | GET,POST | `/api/schemes/<int:scheme_id>/readiness-ai` | user session | not probed (mutating) | `analyze_scheme_readiness_ai` |
| 82 | POST | `/api/schemes/<int:scheme_id>/translate` | public | not probed (mutating) | `translate_scheme` |
| 83 | GET | `/api/schemes/verified-cache` | user session | 401 (anon GET) | `get_verified_cache` |
| 84 | POST | `/api/schemes/verified-cache` | user session | not probed (mutating) | `save_verified_cache` |
| 85 | DELETE | `/api/schemes/verified-cache` | user session | not probed (mutating) | `delete_verified_cache` |
| 86 | GET | `/api/test-notifications` | public | 400 (anon GET) | `test_notifications` |
| 87 | POST | `/api/toggle-ai` | public | not probed (mutating) | `toggle_ai_provider` |
| 88 | POST | `/api/translate-text` | public | not probed (mutating) | `translate_text_api` |
| 89 | GET | `/api/user` | user session | 401 (anon GET) | `get_current_user` |
| 90 | POST | `/api/user/answer` | user session | not probed (mutating) | `submit_question_answer` |
| 91 | POST | `/api/user/batch-answer` | user session | not probed (mutating) | `submit_batch_answers` |
| 92 | GET | `/api/user/eligibility-verdicts` | user session | 401 (anon GET) | `get_user_eligibility_verdicts` |
| 93 | POST | `/api/v2/admin/questionnaire-sheets/bulk-scan` | admin | not probed (mutating) | `ymcore.admin_bulk_scan_sheets` |
| 94 | POST | `/api/v2/admin/requirements/extract` | admin | not probed (mutating) | `ymcore.admin_extract` |
| 95 | GET | `/api/v2/admin/requirements/status` | admin | 403 (anon GET) | `ymcore.admin_status` |
| 96 | POST | `/api/v2/admin/users/<int:user_id>/answers` | admin | not probed (mutating) | `ymcore.admin_feed_user_answers` |
| 97 | GET | `/api/v2/admin/users/<int:user_id>/eligible-schemes` | admin | 403 (anon GET) | `ymcore.admin_user_eligible_schemes` |
| 98 | GET | `/api/v2/admin/users/<int:user_id>/questionnaire` | admin | 403 (anon GET) | `ymcore.admin_user_questionnaire` |
| 99 | POST | `/api/v2/admin/users/<int:user_id>/sheets` | admin | not probed (mutating) | `ymcore.admin_create_user_sheet` |
| 100 | GET | `/api/v2/admin/users/<int:user_id>/sheets/<code>/page/<int:page>.png` | admin | 403 (anon GET) | `ymcore.admin_user_sheet_page` |
| 101 | POST | `/api/v2/admin/users/<int:user_id>/sheets/scan` | admin | not probed (mutating) | `ymcore.admin_scan_user_sheets` |
| 102 | POST | `/api/v2/answers` | user session | not probed (mutating) | `ymcore.answers` |
| 103 | GET | `/api/v2/attributes` | public | 200 (anon GET) | `ymcore.attributes_catalogue` |
| 104 | GET | `/api/v2/center/dashboard` | local admin | 403 (anon GET) | `center_dashboard_data` |
| 105 | POST | `/api/v2/center/questionnaire-sheets/bulk-scan` | local admin | not probed (mutating) | `center_bulk_scan_sheets` |
| 106 | GET,POST | `/api/v2/center/users` | local admin | not probed (mutating) | `center_beneficiaries` |
| 107 | POST | `/api/v2/center/users/<member_id>/answers` | local admin | not probed (mutating) | `center_feed_user_answers` |
| 108 | GET | `/api/v2/center/users/<member_id>/eligible-schemes` | local admin | 403 (anon GET) | `center_user_eligible_schemes` |
| 109 | GET,PUT | `/api/v2/center/users/<member_id>/profile` | local admin | not probed (mutating) | `center_beneficiary_profile` |
| 110 | POST | `/api/v2/center/users/<member_id>/profile-scan` | local admin | not probed (mutating) | `center_scan_beneficiary_profile` |
| 111 | GET | `/api/v2/center/users/<member_id>/questionnaire` | local admin | 403 (anon GET) | `center_user_questionnaire` |
| 112 | POST | `/api/v2/center/users/<member_id>/sheets` | local admin | not probed (mutating) | `center_create_user_sheet` |
| 113 | GET | `/api/v2/center/users/<member_id>/sheets/<code>/page/<int:page>.png` | local admin | 403 (anon GET) | `center_user_sheet_page` |
| 114 | POST | `/api/v2/center/users/<member_id>/sheets/scan` | local admin | not probed (mutating) | `center_scan_user_sheets` |
| 115 | GET | `/api/v2/health` | public | 200 (anon GET) | `ymcore.health` |
| 116 | POST | `/api/v2/matches` | user session | not probed (mutating) | `ymcore.run_matches` |
| 117 | GET | `/api/v2/matches` | user session | 401 (anon GET) | `ymcore.get_matches` |
| 118 | GET | `/api/v2/matches/progress` | user session | 401 (anon GET) | `ymcore.matches_progress` |
| 119 | GET | `/api/v2/profile` | user session | 401 (anon GET) | `ymcore.get_profile` |
| 120 | PATCH,POST,PUT | `/api/v2/profile` | user session | not probed (mutating) | `ymcore.put_profile` |
| 121 | GET | `/api/v2/profile/history` | user session | 401 (anon GET) | `ymcore.profile_history` |
| 122 | GET | `/api/v2/schemes/<int:scheme_id>/eligibility` | user session | 401 (anon GET) | `ymcore.scheme_eligibility` |
| 123 | GET | `/api/v2/schemes/search` | public | 200 (anon GET) | `ymcore.scheme_search` |
| 124 | POST | `/api/v2/sheets` | user session | not probed (mutating) | `ymcore.create_sheet` |
| 125 | GET | `/api/v2/sheets` | user session | 401 (anon GET) | `ymcore.list_sheets` |
| 126 | GET | `/api/v2/sheets/<code>` | user session | 401 (anon GET) | `ymcore.get_sheet` |
| 127 | GET | `/api/v2/sheets/<code>/page/<int:page>.png` | user session | 401 (anon GET) | `ymcore.sheet_page` |
| 128 | POST | `/api/v2/sheets/scan` | user session | not probed (mutating) | `ymcore.scan_sheet` |
| 129 | POST | `/api/v2/strict-audit/answer` | user session | not probed (mutating) | `ymcore.strict_audit_answer` |
| 130 | POST | `/api/v2/strict-audit/start` | user session | not probed (mutating) | `ymcore.strict_audit_start` |
| 131 | POST | `/api/validate-document` | user session | not probed (mutating) | `validate_document` |
| 132 | GET | `/api/view-document/<int:doc_id>` | user session | 401 (anon GET) | `view_document` |
