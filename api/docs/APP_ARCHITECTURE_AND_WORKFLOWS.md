# YojanaMitra: Application Architecture and Workflows

This guide describes the implementation in this repository. It is written from the source code and deployment configuration, with special care to distinguish the newer `ymcore` eligibility system from older compatibility routes that remain in `app.py` and `app/engine/`.

## Contents

1. [What the app does](#what-the-app-does)
2. [Architecture at a glance](#architecture-at-a-glance)
3. [Technical stack](#technical-stack)
4. [Runtime and request lifecycle](#runtime-and-request-lifecycle)
5. [Main user workflows](#main-user-workflows)
6. [Eligibility and readiness pipelines](#eligibility-and-readiness-pipelines)
7. [Scheme ingestion and requirement extraction](#scheme-ingestion-and-requirement-extraction)
8. [Documents and questionnaire sheets](#documents-and-questionnaire-sheets)
9. [Database: engine, tables, and stored data](#database-engine-tables-and-stored-data)
10. [External services and configuration](#external-services-and-configuration)
11. [Deployment and operations](#deployment-and-operations)
12. [Important implementation notes](#important-implementation-notes)

## What the app does

YojanaMitra helps a person discover government schemes that may fit their circumstances. The catalogue contains scheme descriptions, benefits, application links, and eligibility information. The application collects profile facts, evaluates scheme conditions, asks for missing information, and presents outcomes as eligible, possibly eligible, or ineligible. It also supports a document vault, scanned/printable questionnaire sheets, scheme administration, scheme scraping, and AI-assisted help/readiness features.

The app has evolved in place. The current eligibility engine is `ymcore/`, while older Flask routes and modules in `app/engine/` still support existing features and data. Consequently, “readiness,” “recommendations,” and “Find My Matches” are not necessarily the same backend workflow; see [Eligibility and readiness pipelines](#eligibility-and-readiness-pipelines).

## Architecture at a glance

```mermaid
flowchart TD
    Browser[Static HTML / CSS / JavaScript pages] --> Flask[Flask app.py]
    Electron[Electron Portal Helper, optional local utility] --> Flask
    Flask --> Auth[Sessions and route guards]
    Flask --> Legacy[Legacy app/engine routes]
    Flask --> Core[ymcore API and eligibility pipeline]
    Core --> Store[Canonical profile attribute store]
    Core --> Rules[Requirement sets and deterministic rule evaluator]
    Core --> LLM[Provider abstraction for extraction/inference]
    Core --> DB[(SQLite locally / PostgreSQL in deployment)]
    Legacy --> DB
    Scraper[scheme_scraper.py + scheduler.py] --> Pending[Pending scheme review]
    Pending --> DB
    Admin[Admin review and controls] --> Pending
    UI[ym_ui static host: pages, images, videos] -->|JSON /api requests| Flask
    Flask --> Static[ym_ui static host]
    Flask --> Services[Email, SMS, Google sign-in, media providers]
```

At a high level, the browser calls Flask routes. Flask serves the static interface and JSON APIs. The APIs use SQLAlchemy models shared through one Flask-SQLAlchemy database instance. The modern eligibility API delegates to `ymcore`; legacy routes use older models/engines where still wired. AI services help interpret scheme text or infer context, but deterministic matching and explicit user facts remain central to the modern eligibility result.

## Technical stack

| Area | What the project uses |
|---|---|
| Backend | Python, Flask, Flask-CORS, Flask-SQLAlchemy, SQLAlchemy |
| Current eligibility core | Internal `ymcore` Python package: attribute registry, normalization, profile store, rule evaluator, questionnaire builder, extraction/inference, API |
| Compatibility engine | Internal `app/engine/` modules: older eligibility, ranking, contextual reasoning, question generation, and AI routing |
| Frontend | Static HTML, CSS, and browser JavaScript in the sibling `ym_ui/` project, served by a static host and calling this API cross-origin (`UI_ORIGINS`, `PUBLIC_API_URL`). A React 18/CRA project also exists under `ym_ui/assets/yojanamitra-react/`, but the primary pages are plain static pages. |
| Desktop helper | Electron in `ym_ui/desktop_app/` |
| Database | SQLite by default for local development; PostgreSQL via `DATABASE_URL` for hosted deployments |
| Database access/migrations | Flask-SQLAlchemy / SQLAlchemy; `db.create_all()` plus additive `ymcore` schema/data migrations |
| AI clients | NVIDIA NIM/OpenAI-compatible client, Google Gemini, optional Anthropic; `ymcore/llm.py` also contains alternative provider support including FreeLLMAPI/DeepSeek-related implementations |
| Scraping and parsing | Requests and BeautifulSoup; project scraper and APScheduler |
| Image/sheet processing | Pillow, NumPy, OpenCV; structured/model-assisted sheet interpretation in the sheet workflow |
| Email / SMS / identity | SendGrid, Twilio, Google OAuth libraries, depending on environment configuration |
| Deployment | Gunicorn; Render service configuration and Vercel Python function configuration are present |
| Maintenance | Python scripts, including `scripts/build_requirement_sets.py`; Cypress dependency is present at the repository root |

The listed packages indicate integrations available in the codebase; a provider only works when its credentials and related configuration are supplied.

## Runtime and request lifecycle

1. `app.py` loads environment configuration, configures Flask, CORS, SQLAlchemy, and optional AI credentials, then declares the Flask routes and legacy database models.
2. During application initialization, `ymcore` model classes are defined against the same SQLAlchemy `db` object and the `ymcore` API blueprint is registered.
3. Database initialization calls SQLAlchemy `create_all` and the `ymcore` migration runner. The core migrations create new `ym_*` tables and import safe legacy profile values without dropping old tables.
4. Flask serves only JSON: it answers `/api/...` requests from the registered route handlers, and cross-origin access is limited by CORS to `UI_ORIGINS`. The web pages are static files in `ym_ui/`.
5. For modern eligibility requests, authenticated routes call `ymcore.api` and `ymcore.pipeline`. The pipeline reads canonical stored facts, evaluates scheme requirements, optionally queues AI-backed work, and returns a JSON response.
6. For other features, Flask may call the older engine, scraper, notification, document, or admin handlers directly.

The typical local start command is `python app.py`. The Render configuration starts `gunicorn --workers 1 --threads 8 --timeout 120 ... app:app`. The serverless Vercel entry point imports the Flask app through `api/index.py`/`app.py`.

## Main user workflows

### Account and profile

1. A user creates an account or signs in. The backend stores account data and a password hash (password handling is through Werkzeug/Flask utilities); Flask sessions are signed with `SECRET_KEY`.
2. Google sign-in and email/SMS flows are optional integrations and depend on their environment variables.
3. Profile pages collect demographic, household, education, income, location, occupation, and other facts relevant to scheme requirements.
4. The modern profile API validates and normalizes submitted values against the attribute registry, stores them in `ym_user_attribute`, keeps prior values in `ym_user_attribute_history`, and mirrors compatible values into legacy `User` columns.
5. Profile history and conflicts can be surfaced so a user can correct facts rather than having contradictions silently resolved.

### Find My Matches

1. The user opens the matches page and requests `/api/v2/matches` (the `ymcore` blueprint exposes `/api/v2/...` endpoints).
2. The API verifies the signed-in user, then `pipeline.run_matches` builds a profile snapshot and loads the current active scheme index.
3. The rule engine evaluates known facts against structured and reviewed scheme requirements.
4. If configured and allowed for that request, missing/stale scheme analyses can be queued for extraction and relevant unknown facts can be sent to evidence-backed inference.
5. The engine builds a shared questionnaire containing only unknowns that could change at least one scheme result. A single answer can resolve the same attribute for multiple schemes.
6. The response returns eligible, possible, and ineligible groups, unresolved questions, conflicts, fingerprints, and processing metadata. A compact result is persisted in `ym_match_run`.

### Answering questions and refreshing results

1. The browser posts answers to `/api/v2/answers` with a mode/context and a rerun preference.
2. Answers are normalized and stored as profile facts with source `questionnaire` or `strict_audit`; dependent values can be invalidated when their prerequisite changes.
3. The response can include an updated single-scheme verdict or a full match run. A fast rerun is deterministic; a full rerun can spend a bounded time on extraction/inference.
4. The GET matches endpoint is designed to serve a current deterministic re-evaluation without waiting for a new LLM call. Cached requirement extraction and inference may still be used if valid.

### Scheme detail and strict audit

The modern API also provides per-scheme eligibility/detail routes and a strict-audit flow. Both use the same canonical snapshot and rule evaluator. Strict audit asks focused follow-up questions for one scheme; submitted answers are recorded with their audit context, then the scheme is reevaluated.

### Document vault

Users can upload and manage supporting documents. The `UserDocument` record stores document metadata, extracted/OCR data and confidence information. The legacy model includes a `file_data` BLOB, so uploaded file bytes may be stored directly in the database rather than only as a filesystem path. The exact extraction path depends on the document route and enabled services. Do not assume that OCR-extracted values become verified eligibility facts automatically: the canonical attribute store tracks source and verification separately.

### Admin and local-center workflows

Admin routes provide scheme catalogue management, scraping controls, pending-candidate review, extraction status/operations, local-center access/activity, and notifications. Scraped candidates are kept pending until reviewed/approved; approvals convert them into catalogue records and related conditions. Admin access and local center access use separate models/route checks. A TOTP authenticator model is also present for main-admin authentication.

## Eligibility and readiness pipelines

### Current `ymcore` matching pipeline

The source-level pipeline is documented in `ymcore/pipeline.py` as:

```text
profile snapshot
  -> deterministic evaluation across active schemes
  -> optional full-text requirement extraction for candidate schemes
  -> optional evidence-backed inference for relevant unknown attributes
  -> eligible / possible / ineligible classification
  -> unified, relevance-filtered questionnaire
  -> persisted match run keyed to profile + requirement fingerprints
```

Important behavior:

- `ymcore/store.py` is the canonical read/write layer for profile facts. A snapshot combines explicit answers, deterministic derivations (for example age from date of birth), valid cached inferences, not-applicable facts, freshness, and conflicts.
- Old facts can become stale. Contradictory facts become unusable until clarified; the app does not silently choose one side.
- `ymcore/logic.py` evaluates normalized values and requirement trees deterministically. An unknown requirement generally leads to “possible” and a follow-up question rather than being treated as true.
- `ymcore/questionnaire.py` selects only applicable, unanswered, decision-relevant questions. Stale facts can produce confirmation questions; conflicts can produce clarification questions.
- Match runs store profile and requirement fingerprints. A cached result is considered current only when both match the current profile and scheme requirements.
- Requirement extraction runs asynchronously through a bounded queue and has progress/status support. It can spend a bounded synchronous budget on high-priority candidates, then leave other analyses queued.

### “Readiness” has more than one implementation

The code contains the legacy `/api/schemes/<id>/readiness-ai` route in `app.py`, which calls the legacy readiness/AI routing path and has provider fallback behavior. Other older recommendation, batch-evaluation, and eligibility endpoints also use `app/engine/` modules. The modern `ymcore` per-scheme eligibility and match routes use deterministic requirement evaluation and may optionally use extraction/inference as described above.

These paths coexist, so the label “readiness analysis” in the interface should not be interpreted as proof that it uses the same endpoint or logic as `/api/v2/matches`. When tracing or changing behavior, check the page’s JavaScript request URL and follow that route to its handler. The exact route wiring can change over time.

### AI provider pipeline

`ymcore/llm.py` centralizes structured AI calls for the current core. Its default provider order is NVIDIA, Gemini, Anthropic, then an alternate NVIDIA model; `YM_LLM_ORDER` can customize the order. Providers without credentials are skipped. Outputs are parsed and validated against Pydantic schemas, invalid responses may be retried with validation feedback, and provider circuit breakers suppress repeated calls to failing providers. Callers must handle an unavailable/invalid response explicitly.

The old `app/engine/ai_router.py` is a separate compatibility router, principally using NVIDIA and Gemini paths. Provider and model selection for one UI feature should be verified from its actual route rather than inferred from the modern core's defaults.

## Scheme ingestion and requirement extraction

### Scraping and admin review

1. `scheme_scraper.py` fetches configured government/public sources and parses pages using Requests/BeautifulSoup.
2. The scraper checks for duplicate/known schemes and saves candidate records in `PendingScheme` with source and processing metadata.
3. Scrape runs are recorded in `ScrapeLog`; admin notifications can be created for items needing review.
4. An administrator reviews a candidate and approves, rejects, or edits it. Approved schemes become catalogue `Scheme` records and may have structured `Condition` rows.
5. The scheduler code configures a weekly scrape for Sunday at 02:00. The app also has admin endpoints to start/stop scraping manually. `app.py` starts the scheduler in the development `__main__` path and in a Render process unless `YM_DISABLE_SCHEDULER=1`; Vercel's request-based function does not start this long-lived scheduler by default.

### Turning scheme text into requirements

1. The active scheme's descriptive text and legacy conditions are assembled into source units/chunks.
2. A text hash identifies the exact scheme-text version. If the text or conditions change, the old analysis no longer matches the current hash and the scheme can be reanalyzed.
3. The extraction pipeline asks a configured provider for a structured requirement set and supporting evidence. It validates attribute names/types, operators, quoted/source evidence, logic branches, and document requirements; it can run repair/verification steps when content is incomplete or invalid.
4. Results and review notes are persisted in `ym_scheme_requirements` with status, text hash, version, provider/model, JSON requirements/logic/documents, and errors/notes.
5. Incomplete/failed analysis is represented as needing review/pending; the modern engine is designed not to treat an unreviewed or incomplete analysis as proof of eligibility.
6. `scripts/build_requirement_sets.py` can precompute/retry analyses across active schemes. It supports dry-run, ranges, limits, provider selection, worker count, and force mode. This is distinct from scraping: scraping discovers candidates; extraction turns a catalogue scheme's text into eligibility requirements.

## Documents and questionnaire sheets

The sheet workflow has a dedicated API and `ymcore/sheets.py` module. It creates a printable sheet containing the exact question text and option letters, stores that version against a short code in `ym_questionnaire_sheet`, accepts scans, and attempts to interpret marked answers. Pillow/OpenCV are included for image work; uncertain results can be returned for user confirmation rather than blindly becoming profile facts. Confirmed answers then flow through the same canonical answer/profile store.

This design is useful because a scan is interpreted against the exact questions that were printed, not a newly generated questionnaire that may have changed since printing.

## Database: engine, tables, and stored data

### Database engine and schema lifecycle

- `app.py` owns the Flask-SQLAlchemy database instance and all old and new model classes share that instance.
- Local default: SQLite (`sqlite:///yojanamitra.db`; Flask-SQLAlchemy normally resolves the relative file beneath the instance directory).
- Hosted configuration expects a PostgreSQL `DATABASE_URL`; the app normalizes the older `postgres://` prefix and uses `psycopg2`.
- SQLAlchemy pool settings are configured for hosted use. The Render manifest starts one Gunicorn worker with eight threads.
- Startup creates missing model tables and runs additive `ymcore` migrations. Those migrations are tracked in `ym_migration`; they add core tables and preserve/import legacy data. The migration module explicitly avoids destructive alterations.

### Legacy and application tables

Exact column names can change, but these model families are declared in `app.py`:

| Model/table family | What it stores |
|---|---|
| `User` (`user`) | Account identity and authentication fields, contact details, legacy profile columns (demographic, household, education, occupation, income, location and related eligibility facts), profile/version fields, and older JSON/cache fields. Some columns are compatibility mirrors for the modern attribute store. |
| `UserDocument` | User-owned document metadata, extracted/OCR text or JSON, confidence/status information, and document bytes in a BLOB field (`file_data`). |
| `Scheme` | Scheme catalogue entries: names, summaries/descriptions, benefits, application/source links, state/category/activity fields, and older flat criteria/content fields. |
| `Condition` (`conditions`) | Legacy structured conditions associated with a scheme; these remain inputs to compatibility logic and are reviewed/merged into the modern effective requirements view. |
| `Admin`, `LocalAdminAccess`, `MainAdminAuthenticator`, `CenterActivity` | Administrator accounts/access, local-center authorization, main-admin authenticator/TOTP state, and center activity/audit records. |
| `SchemeSource`, `PendingScheme` | Scrape/source registry and candidate scheme data awaiting administrative decisions. |
| `ScrapeLog`, `AdminNotification` | Scrape job status/history and admin-facing notices. |
| `SchemeTranslation` | Cached translated scheme content, keyed by scheme and language. |
| `EligibilityResult`, `SchemeFlag`, `SchemeClarification` | Older eligibility cache/feedback flags/clarification data used by legacy workflows. |
| `UserProfileAttribute`, `QuestionAnswer` | Older free-form or question-specific user answers. The core migration preserves unmapped answers in history; unstructured labels do not automatically become eligibility facts. |
| `Feedback`, `ApplicationFeedback` | General user feedback and feedback about applications/outcomes. |

### Current `ymcore` tables

| Table | Stored data and purpose |
|---|---|
| `ym_user_attribute` | One current normalized fact per user and canonical attribute: JSON value, type, source, verification, collected/updated/confirmed timestamps, optional expiry and context. Unique by user + attribute. |
| `ym_user_attribute_history` | Replaced, invalidated, ambiguous, or unmapped prior values, including source, dates, reason, and context. |
| `ym_attribute_definition` | Dynamic attributes discovered from scheme requirements: label, type, prompt, options, units/ranges, TTL/help, merge target, source scheme, and usage count. |
| `ym_scheme_requirements` | Versioned requirement extraction for a scheme text hash: status, requirements/logic/document JSON, legacy-condition review, notes, summary, provider/model/error, and creation time. |
| `ym_inference` | Cached contextual inference keyed to a user/attribute, including inferred/unknown status, value, evidence, explanation, evidence fingerprint, provider, and creation time. It is not the same as a confirmed user response. |
| `ym_match_run` | Compact match summary/results/questionnaire plus profile and requirement fingerprints, status, user, and timestamp. Old match runs are trimmed by the pipeline. |
| `ym_attribute_pair` | A remembered equivalence or non-equivalence decision between two dynamic attributes, plus reason/provider/time. |
| `ym_questionnaire_sheet` | Printed question/option snapshot, user, scope, scan metadata, timestamp, and lookup code. |
| `ym_migration` | Migration identifier, apply time, and migration statistics/details. |

### Where data lives

- **User facts and eligibility history:** primarily relational database rows, especially `ym_user_attribute` and its history table for the current core.
- **Uploaded vault files:** database BLOB field is present in `UserDocument`; hosted deployments should use the configured persistent database because local instance storage may not survive restarts.
- **Scheme catalogue and extracted requirements:** database tables (`scheme`, `conditions`, `ym_scheme_requirements`), with hashes/versioning for requirements.
- **Static media and UI:** pages and media live in the `ym_ui/` project and are served by the static host. Files placed in a folder such as `ym_ui/videos/` are not automatically added to a database catalogue; front-end code must enumerate/reference them or consume a listing endpoint/manifest. This is relevant when adding videos dynamically.
- **Provider keys and deployment configuration:** environment variables / local ignored env files, not database records. Never place secrets in this guide or frontend code.
- **Exports/review artifacts:** repository `data/` or scripts may contain supplemental exports; the database is the runtime source of truth for user/profile and current scheme extraction state unless a specific feature explicitly reads an external file.

## External services and configuration

Configuration is loaded from process environment and `.env` in local development. AI-related variables include `NVIDIA_API_KEY`, `NVIDIA_INTEGRATED_API_KEY`, `GEMINI_API_KEY`, optional `ANTHROPIC_API_KEY`/`ANTHROPIC_AUTH_TOKEN`, and FreeLLMAPI-related settings. Model/order variables include `YM_LLM_ORDER` and provider-specific model names. Other integrations include Google OAuth, SendGrid, Twilio/SMS, and Cloudinary. `DATABASE_URL` and `SECRET_KEY` are central runtime settings.

The repository has a key configuration helper under `ymcore/key_config.py`; provider key values are refreshed from configured sources. Keep credentials in deployment secrets or ignored local files, and do not put them in code, static JavaScript, or documentation.

## Deployment and operations

- **Render:** `render.yaml` installs `requirements.txt`, starts Gunicorn with the Flask application, and uses `/api/health` as the health path. It expects environment-provided database and service credentials.
- **Vercel:** `vercel.json` configures a Python function for `app.py`, with a 120-second max duration and exclusions for local DB/uploads/tests. Request-based serverless functions are a poor fit for work that requires a durable always-running scheduler or long-lived background queue.
- **Database:** use persistent PostgreSQL in production. SQLite is convenient locally but should not be treated as a shared multi-instance production database.
- **Background work:** scheme extraction uses an in-process queue; scraping uses APScheduler and admin-triggered threads. In-process jobs are tied to the lifetime and topology of the web process. For multi-worker/serverless deployments, use a dedicated worker/queue and scheduler if reliable background execution is required.
- **Health and diagnostics:** `/api/health`, admin scraping status, extraction progress routes, app logs, and the scripts under `scripts/` are the main operational inspection points.

## Important implementation notes

1. **There are two generations of eligibility logic.** `ymcore` is the current canonical profile/rule pipeline, but `app/engine/` remains active for legacy endpoints. Trace the concrete request URL before diagnosing a page feature.
2. **The profile repository and `User` model coexist.** Modern user facts live in `ym_user_attribute`; legacy columns remain for compatibility and are mirrored where possible. Old free-form answers are preserved but are not automatically trusted facts.
3. **AI results are bounded by evidence and validation.** Extracted rules are versioned against scheme text. Inference is cached separately and fingerprinted to evidence. An unavailable model should leave the app with an explicit unknown/pending state rather than an implicit eligibility pass.
4. **A static file addition is not always discoverable automatically.** For videos/images, confirm whether the relevant page has a hard-coded asset list, a manifest, or an API that enumerates files.
5. **Database migrations are additive in `ymcore`.** The documented migration path creates new tables and imports validated legacy data while retaining original records; schema changes to the legacy tables are managed separately in `app.py` initialization code.
6. **Feature integration points:** Flask route registration is in `app.py` and `ymcore/api.py`; modern match behavior is in `ymcore/pipeline.py`; profile persistence is in `ymcore/store.py`; requirement extraction is in `ymcore/extraction.py`; provider behavior is in `ymcore/llm.py`; scraping is in `scheme_scraper.py`/`scheduler.py`; and sheet scan handling is in `ymcore/sheets.py`.

## Source files to start from

- `app.py` — Flask app, legacy models, auth, routes, and initialization.
- `ymcore/api.py` — modern `/api/v2` profile, matching, answer, sheet, and admin API routes.
- `ymcore/pipeline.py` — orchestration and persisted match results.
- `ymcore/store.py` — profile snapshots, normalization persistence, history, freshness, and conflicts.
- `ymcore/logic.py` — deterministic requirement evaluation.
- `ymcore/questionnaire.py` — missing-information question selection.
- `ymcore/extraction.py` — scheme requirement extraction and background queue.
- `ymcore/llm.py` — validated LLM provider chain.
- `ymcore/models.py` and `ymcore/migrate.py` — core schema and additive migrations.
- `ymcore/sheets.py` — printable answer sheets and scan interpretation.
- `app/engine/` — compatibility eligibility and AI routing modules.
- `scheme_scraper.py` and `scheduler.py` — scheme discovery and scheduling.
- `scripts/build_requirement_sets.py` — batch analysis of the scheme catalogue.
- `render.yaml`, `vercel.json`, `requirements.txt` — deployment and dependencies.
