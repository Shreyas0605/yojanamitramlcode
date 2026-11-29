# YojanaMitra

Finds the government schemes a person is eligible for. Scheme texts are turned into eligibility rules by an
AI extraction pipeline, users answer only the questions their profile cannot already answer, and the engine
reports each scheme as eligible, possibly eligible or not eligible.

## Layout

| Path | What it is |
|---|---|
| `app.py` | Flask app: routes, models, admin, auth (entry point; `gunicorn app:app`) |
| `app/` | Older matching engine modules still used by `app.py` |
| `ymcore/` | Current engine: extraction pipeline, rule logic, questionnaire, profile store, LLM providers |
| `static/` | Frontend (plain HTML/JS pages; desktop and mobile landing pages are served by Flask) |
| `scripts/` | Maintenance scripts, e.g. `build_requirement_sets.py` (pre-builds rules for all schemes) |
| `tests/` | Automated tests (`python -m pytest -q tests`) |
| `stress_test/` | Extraction stress tests and the overhaul's engineering report (`stress_test/overhaul/ENGINEERING_REPORT.md`) |
| `desktop_app/` | Electron "Portal Helper" that `app.py` can launch locally |
| `api/index.py` | Serverless entry point (imports `app`) |
| `instance/yojanamitra.db` | SQLite database (Flask resolves `sqlite:///yojanamitra.db` into `instance/`) |
| `config.py`, `scheduler.py`, `scheme_scraper.py`, `contextual_resolver.py` | Modules imported by `app.py` |
| `*_registry.json`, `cloudinary_map.json` | Data files loaded by the engine and for CDN image URLs |

## Run locally

```
python -m venv venv
venv\Scripts\activate            # Windows (source venv/bin/activate elsewhere)
pip install -r requirements.txt
python app.py                    # http://localhost:5000
```

Settings come from a `.env` file in the project root (never commit it). See `.env.example` for the names used locally.

* `SECRET_KEY`: required in production (signs login sessions)
* `DATABASE_URL`: defaults to `sqlite:///yojanamitra.db`
* `NVIDIA_API_KEY`, optional `GEMINI_API_KEY`: AI providers
* `CLOUDINARY_*`, `TWILIO_*`, `SENDGRID_API_KEY`, `GOOGLE_CLIENT_ID`: media, SMS/OTP, email, Google sign-in

## Deploy

Render and Vercel both run the Flask app. Set `SECRET_KEY`, a persistent PostgreSQL `DATABASE_URL`, and
`NVIDIA_API_KEY` in each host's environment. Vault files are stored in the database so they persist across
instance restarts; uploads are limited to 15 MB. `render.yaml` contains the Render service setup and a database
health check. `vercel.json` configures the Flask function and excludes local databases, uploads, and tests.

Configure `ADMIN_EMAIL` and `ADMIN_PASSWORD` before the first database initialization to create the initial
administrator. Google login, email delivery, and SMS/OTP require their corresponding provider credentials;
they remain unavailable until those secrets are configured. Keep the same `SECRET_KEY` and `DATABASE_URL` on
both deployments if users need one shared account database and sessions.

The Vercel function is request based; the Render service is the better host for background scraping and other
long-running jobs. Deploying does not run the desktop Portal Helper on a server; it must run on the user's
computer.

## Rules for schemes

Rules are extracted once per scheme text and stored in `ym_scheme_requirements`; matching never re-analyses a
scheme whose text has not changed. To build or refresh them for the whole catalogue:

```
python scripts/build_requirement_sets.py --dry-run   # how many schemes need analysis
python scripts/build_requirement_sets.py             # resumable; re-run to retry incomplete/failed ones
```
