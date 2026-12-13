# YojanaMitra

YojanaMitra helps people discover Indian government schemes, check which requirements they meet, and see what information or documents they still need before applying. Applicants can check for themselves or get help from a local Cyber Center. Administrators review new schemes and maintain the catalogue.

## Run locally

Use Python 3.11, the version pinned for deployment in [`runtime.txt`](runtime.txt). From the repository root, run:

```powershell
py -3.11 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
Copy-Item .env.example .env
.venv\Scripts\python app.py
```

This repository is the **backend only** (https://github.com/Shreyas0605/yojanamitra_api). The browser UI is the separate [yojanamitra_ui](https://github.com/Shreyas0605/yojanamitra_ui) repository (checked out next to this one as `ym_ui/` for local development) and is served by any static file host. Start the API and point the UI at it:

```powershell
.venv\Scripts\python app.py                 # API on http://localhost:5000
npx serve ..\ym_ui -l 8080                   # UI on http://localhost:8080 (any static server works)
```

The UI calls the API at `http://localhost:5000` by default when it is served from localhost. Set it explicitly with `?api=http://host:port`, or edit `window.YM_API` in [`ym_ui/js/api-base.js`](../ym_ui/js/api-base.js). Startup creates missing tables and seeds an empty catalogue from the bundled data. Use the keys in [`.env.example`](.env.example) and [`api_keys.env.example`](api_keys.env.example) to configure integrations. Keep real credentials in your local environment or hosting provider's secret settings.

| Setting | What it enables |
| --- | --- |
| `UI_URL`, `UI_ORIGINS`, `PUBLIC_API_URL` | Where the UI is hosted. `UI_URL` is used for logout/post-access redirects, `UI_ORIGINS` lists the extra UI origins allowed to call the API with cookies (defaults to `UI_URL`), and `PUBLIC_API_URL` is advertised to the UI at `/api/config` so it can find the API. Cross-origin cookies use `SameSite=None; Secure`, so the API must be served over HTTPS. |
| `SECRET_KEY`, `DATABASE_URL` | Signed login sessions and the database connection. Use a stable secret and persistent PostgreSQL for hosting. Local development defaults to SQLite. |
| `ADMIN_EMAIL`, `ADMIN_PASSWORD` | Creates the initial administrator during database initialization. The admin panel is `admin.html` in the UI folder. |
| `NVIDIA_API_KEY`, `GEMINI_API_KEY`, `ANTHROPIC_API_KEY`, `FREELLMAPI_API_KEY` | Configured AI integrations. Supported providers vary by feature. `YM_LLM_ORDER` controls the fallback order in the current core. |
| `GOOGLE_CLIENT_ID` | Google sign-in. |
| `SENDGRID_API_KEY`, `FROM_EMAIL`, `TWILIO_*`, `SMS_GATEWAY_*`, `PUBLIC_APP_URL` | Email and SMS delivery and public links in messages. |
| `CLOUDINARY_*` | Optional media integration. |

## Features and their tech stacks

The UI is plain HTML, CSS and browser JavaScript in the [`ym_ui/`](../ym_ui) folder, served by a static host. It talks JSON to the Flask API in this repository. A legacy React landing-page project lives under [`ym_ui/assets/yojanamitra-react/`](../ym_ui/assets/yojanamitra-react).

| Feature | What people can do | Tech stack and entry points |
| --- | --- | --- |
| Accounts and sign-in | Register, sign in with a password or Google, and sign out. | Browser forms, Flask sessions, Werkzeug password hashing, Google Auth, `User` in [`app.py`](app.py). |
| Profile and answer history | Save personal, household, education and work details once. Reuse answers and review earlier values or conflicting facts. | Flask `/api/v2/profile`, Python attribute registry, normalization and SQLAlchemy in [`ymcore/store.py`](ymcore/store.py). |
| Scheme catalogue | Search and filter schemes, browse featured entries, see benefits and requirements, and open official application links. | Static pages, Flask `/api/schemes`, SQLAlchemy catalogue queries and Cloudinary media URLs in [`app.py`](app.py). |
| Translation | Change the interface language and request translations of scheme content. | JavaScript translation dictionaries and helpers, Flask translation routes, NVIDIA/Gemini and the `scheme_translation` cache. [Translation helpers](../ym_ui/js/ym-translation.js) |
| Find My Matches | See eligible, possibly eligible and ineligible schemes. Answer shared follow-up questions to update several results together. | Browser JavaScript, Flask `/api/v2/matches` and `/api/v2/answers`, Python rules and questionnaires, SQLAlchemy, optional AI extraction and inference. [Matching code](ymcore/pipeline.py) |
| Scheme details and Instant Strict Audit | See which rules pass or need more information. Answer focused follow-up questions for one scheme. | Flask `/api/v2/schemes/<id>/eligibility` and `/api/v2/strict-audit`, the Python rule evaluator and profile store. [Core API](ymcore/api.py) |
| Readiness Analysis | Review one scheme against the applicant's profile, documents and previous clarifications to see what is ready or missing. | Flask `/api/schemes/<id>/readiness-ai`, NVIDIA/Gemini integrations and a deterministic fallback in [`app.py`](app.py). |
| AI chat and contextual help | Ask questions about schemes and applications. Signed-in users can receive guidance based on their saved profile. | Browser chat and contextual-help scripts, Flask chat/context routes, NVIDIA and the app's AI clients. [Chat interface](../ym_ui/js/chatbot.js) |
| Lifecycle planning | See potential scheme opportunities as personal circumstances change. | Flask `/api/predictive/lifecycle` and Python profile and catalogue logic in [`app.py`](app.py). |
| My Vault and document checks | Upload images or PDFs, review extracted fields, correct them and choose what to sync to a profile. | Browser uploads, Flask, SQLAlchemy binary storage, Pillow, PyMuPDF and AI vision. The app limits request bodies to 15 MB. [Vault](../ym_ui/vault.html) · [Document processing](ymcore/sheets.py) |
| Printable questionnaires | Print questions, mark them by hand and scan completed sheets for review. | Flask sheet API, Pillow for rendering, OpenCV/NumPy for reading marks, PyMuPDF for PDF pages, and AI vision for supported text readings. [Sheet processing](ymcore/sheets.py) · [Mark reader](ymcore/omr.py) |
| Cyber Center | Approved operators can assist applicants, scan profile forms, manage printable and bulk-scanned questionnaires, and check scheme matches. | Static operator console, Flask `/api/v2/center`, SQLAlchemy access and activity records, document scanning and the shared eligibility engine. [Cyber Center](../ym_ui/local_admin.html) |
| Administration and access controls | Manage users and schemes, review pending schemes and center access requests, monitor scraping and extraction, and view feedback and match accuracy reports. Center access decisions use time-based one-time codes. | Static admin console, Flask route guards and role checks, Python TOTP, SQLAlchemy and the background scheduler. [Admin console](../ym_ui/admin.html) · [Server](app.py) |
| Notifications and feedback | Send scheme alerts and follow-up messages when delivery is configured. Collect feedback and application outcomes for admin review. | Flask, SQLAlchemy, SendGrid email, Twilio or a configured SMS gateway. [Server](app.py) |
| Portal Helper | Open an optional desktop companion while using an external scheme portal. | Electron, Node.js and a local HTTP bridge. The helper runs on the user's computer. [Desktop app](../ym_ui/desktop_app/main.js) |

## How the pipelines work

### 1. Discover and publish schemes

**Tech stack.** Python, Requests, Beautiful Soup, APScheduler, Flask and SQLAlchemy.

The app can load the [bundled catalogue](data/scheme_catalog.json.gz) into a new database. For updates, the scraper reads public scheme sources, checks for duplicates and saves new candidates to a review queue. App startup configures myScheme as the default and removes other saved scrape sources. An administrator can edit, approve or reject a candidate. Approval adds the scheme to the catalogue. The scheduler supports weekly runs, and the admin panel provides manual controls and logs. [Scraper](scheme_scraper.py) · [Scheduler](scheduler.py)

### 2. Turn scheme text into eligibility rules

**Tech stack.** Python `ymcore`, NVIDIA NIM through an OpenAI-compatible client, Gemini and other configured provider adapters, Pydantic, SQLAlchemy and JSON/JSONL archives.

1. Split the scheme text into traceable pieces and calculate a hash that identifies that version of the text.
2. Ask a model to identify requirements, exclusions, exceptions and required documents, and explain how the rules connect. An age requirement and a residency requirement might both be mandatory, while two education routes might be alternatives.
3. Validate rule types, source evidence and logic. Retry or flag gaps for review. An incomplete analysis cannot confirm eligibility.
4. Store the rules, source hash, provider, status and review notes. Matching can reuse a complete, validated DeepSeek archive record for the same text. The database supplies the current extraction when no qualifying archive record is available. Provider exports support audits and comparisons.

Run `python scripts/build_requirement_sets.py --dry-run` to count schemes needing analysis. Run `python scripts/build_requirement_sets.py` with configured provider credentials to build rule sets. The batch can resume after interruptions. [Extractor](ymcore/extraction.py) · [Batch script](scripts/build_requirement_sets.py) · [Extraction storage](EXTRACTION_STORAGE.md)

### 3. Match a profile and decide what to ask

**Tech stack.** Flask, Python `ymcore` attribute store, deterministic logic and questionnaire builder, SQLAlchemy and optional evidence-backed AI inference.

1. Build a current profile from saved answers and derived values, such as age from date of birth. Keep track of stale or conflicting facts.
2. Compare the profile with each scheme's rules. Mark each rule as met, unmet, unknown or inapplicable. If enabled, queue missing rule extraction or use evidence-backed inference for relevant unknowns.
3. Group schemes by verdict and show where information or scheme review is still needed. Ask only questions that could change a result. A shared answer can resolve the same requirement across multiple schemes.
4. Save answers and recalculate. A match results cache uses fingerprints of the profile and rules so a change in either can make the saved result stale. The same logic supports focused checks in Instant Strict Audit.

[Matching](ymcore/pipeline.py) · [Rule evaluation](ymcore/logic.py) · [Question builder](ymcore/questionnaire.py)

### 4. Check application readiness

**Tech stack.** Flask, the compatibility engine in `app/engine/`, NVIDIA and Gemini, and SQLAlchemy.

The readiness endpoint gathers the scheme criteria, the profile, vault document types and earlier clarifications. It produces a checklist of what appears satisfied, what may be missing and what requires a follow-up. It can fall back to the deterministic eligibility engine when the external AI path is unavailable. Current per-scheme eligibility and Instant Strict Audit use the matching pipeline above. [Architecture and route guide](docs/APP_ARCHITECTURE_AND_WORKFLOWS.md)

### 5. Scan documents and paper answers

**Tech stack.** Flask, SQLAlchemy, Pillow, PyMuPDF, OpenCV, NumPy, Pydantic and AI vision.

- **Vault and profile forms.** Prepare images or render PDF pages, extract candidate values with vision, then normalize and show them for review. Users or center operators can confirm and correct values before applying them to a profile.
- **Answer sheets.** Save the exact printed questions and choices under a sheet code. Use page markers to align the scan, read filled bubbles, and use supported vision transcription for written answers. Confirm uncertain readings before saving them through the shared answer store and rerunning eligibility.

[Sheet and vision processing](ymcore/sheets.py) · [Core sheet API](ymcore/api.py) · [Vault and center routes](app.py)

### 6. Offline extraction, evaluation and training

| Pipeline | What it does | Tech stack |
| --- | --- | --- |
| Provider batches and backfill | Run extraction for scheme ranges, resume runs, compare provider outputs and import previously built rule sets. | Python scripts, SQLAlchemy, SQLite/PostgreSQL, JSON/JSONL and provider adapters. [Batch runner](scripts/batch/parallel_extract.py) · [Backfill](backfill/README.md) |
| Source and rule audit | Check whether rules cover the source text, preserve exceptions and units, and generate answerable questions. Findings go to a review queue. | Python validation scripts and JSON reports. [Scheme pipeline guide](docs/SCHEME_PIPELINE_GUIDE.md) |
| Deterministic extractor | Find common eligibility statements with text patterns and send uncertain readings for review. Runs offline and writes independent audit artifacts. | Python standard library, read-only SQLite, JSON and `unittest`. [Extractor guide](deterministic_extractor/README.md) |
| LLM Eligibility Extractor | Run experiments against frozen copies of the catalogue. Extract rules, check evidence, review gaps, checkpoint each scheme and score against hand-labelled examples. | Python, BM25 retrieval, JSON Schema, NVIDIA/OpenAI, Anthropic and Gemini adapters, and pytest. [Standalone extractor](llm_eligibility_extractor/README.md) |
| Extraction and eligibility benchmarks | Score extracted rules against reference rules and simulate applicants to measure how extraction errors affect verdicts. | Python, JSON reference datasets, a rule scorer and an end-to-end simulator. [Benchmark guide](stress_test/overhaul/benchmark/README.md) · [Eligibility challenge](experiments/eligibility_challenge/REPORT.md) |
| YM-SLM training | Generate labelled examples, train a small transformer to write scheme rules, and score its outputs on held-out examples. This is a standalone experiment. | PyTorch, Hugging Face Tokenizers, NumPy, a project-specific rule format, and optional CUDA. [Model guide](slm/README.md) |
| Repair model pilot | Train and evaluate models that suggest corrections for known extraction errors. | Python, scikit-learn, TF-IDF, logistic regression and joblib. [Pilot evaluation](experiments/repair_model_pilot/TRAINING_EVALUATION_REPORT_V3.md) |

## Database and schema

Flask-SQLAlchemy and SQLAlchemy connect to SQLite locally (`instance/yojanamitra.db` by default) or PostgreSQL through `DATABASE_URL` on a host. The app creates missing tables on startup. The eligibility core runs additive schema and data migrations and tracks applied data migrations in `ym_migration`. Existing profile fields and compatible earlier answers are migrated into the canonical profile store. Several tables serialize structured values or rule trees as JSON in text columns, and the vault can store uploaded bytes in a binary column. [Application models and initialization](app.py) · [Core models](ymcore/models.py) · [Migrations](ymcore/migrate.py)

### Accounts, catalogue and operations

| Tables | Main fields and relationships |
| --- | --- |
| `user` | Account `id`, contact data, password hash and compatibility profile columns. A user can have many documents, profile facts, answers and match runs. |
| `user_document` | `id`, `user_id`, document type, file bytes, extracted fields and confidence or status. |
| `scheme`, `conditions` | `scheme` stores names, eligibility and application text, category, links and active state. Many `conditions` rows can reference a scheme by `scheme_id`. |
| `scheme_translation` | Translated content associated with a `scheme_id` and language. |
| `scheme_source`, `pending_scheme`, `scrape_log`, `admin_notification` | Source settings, candidates awaiting review, scrape history and admin notifications. Candidates and logs can reference a source. Notifications can reference a pending scheme and an administrator. |
| `admin`, `main_admin_authenticator`, `local_admin_access`, `center_activity` | Admin credentials, TOTP setup, one center-access record per operator account, and activity linking an operator to the assisted user. |
| `eligibility_results`, `scheme_flags`, `scheme_clarifications`, `user_profile_attributes`, `question_answers` | Compatibility data for verdicts, scheme flags, clarifications and older profile answers. `eligibility_results` is keyed by `user_id` and `scheme_id`. |
| `feedback`, `application_feedback` | Reported issues, application decisions and follow-up outcomes linked to users and schemes. |

### Current eligibility schema

| Table | Main fields and relationships |
| --- | --- |
| `ym_user_attribute` | One current fact per `(user_id, attr_id)`. Stores its value, type, source, verification and confirmation or expiry dates. |
| `ym_user_attribute_history` | Earlier, replaced or invalidated values, grouped by user and attribute, with the reason for the change. |
| `ym_attribute_definition` | Custom attribute definitions keyed by attribute ID, including question text, type, choices, units and optional limits. Standard definitions live in the Python registry. |
| `ym_attribute_pair` | Saved decisions about whether two dynamic attributes mean the same thing, keyed by their attribute pair. |
| `ym_scheme_requirements` | Versioned rules attached to `scheme_id` and `text_hash`, including logic, documents, extraction status, review notes, and the provider and model used. |
| `ym_inference` | One cached inference per `(user_id, attr_id)`, with evidence, status and a fingerprint of the inputs. Inferred values are tracked separately from confirmed facts. |
| `ym_match_run` | A user's saved match results and questionnaire, with profile and requirement fingerprints for deciding when they can be reused. |
| `ym_questionnaire_sheet` | A sheet keyed by its printed `code`, linked to a user, with the exact printed questions and scan history. |
| `ym_migration` | Migration identifier, time applied and execution details. |

## Testing and deployment

- **Backend tests.** Install pytest with `python -m pip install pytest`, then run `python -m pytest -q tests`. The test harness uses a temporary SQLite database and a scripted AI responder. [Test harness](tests/conftest.py)
- **Browser smoke test.** Install the root Node dependencies with `npm ci`. With Flask running on port 5000, use `npx cypress run --config baseUrl=http://127.0.0.1:5000` from the repo root. [Cypress configuration](cypress.config.js) · [Smoke test](cypress/e2e/smoke.cy.js)
- **Portal Helper.** With Node.js and npm available, run `npm --prefix desktop_app ci` followed by `npm --prefix desktop_app start`. [Electron package](desktop_app/package.json)
- **Render.** [`render.yaml`](render.yaml) installs Python dependencies, starts Gunicorn with `app:app` and checks `/api/health`. The long-running service can host the background scraper. A [GitHub Actions workflow](.github/workflows/keep_alive.yml) periodically pings the configured Render URLs.
- **Serverless entry point.** [`api/index.py`](api/index.py) exposes the Flask app for request-driven use. Run scheduled scraping and long-running batches on the web service or a separate runner.

See the [architecture and workflows guide](docs/APP_ARCHITECTURE_AND_WORKFLOWS.md) for route and storage details, and the [scheme pipeline guide](docs/SCHEME_PIPELINE_GUIDE.md) for rule validation and publication.
