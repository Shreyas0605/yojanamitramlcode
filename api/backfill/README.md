# Historical rule-set backfill

This is a one-time run of the existing extraction pipeline (`ymcore/extraction.py`, version `ym-req-v3`) over
every approved scheme. It uses the free NVIDIA API with the benchmarked `nemotron-3.5-super` model: no new
keys and no paid service. The production configuration (`render.yaml`, `.env`) is unchanged; the settings
below apply only to this batch process.

| Step | Command | Writes to |
|---|---|---|
| 1. Verified backup and working copy (adds the 162 schemes that exist only in the deploy catalog) | `venv\Scripts\python -I backfill\prepare_work_db.py` | `instance\*.backup-*.db`, `backfill\work.db` |
| 2. Backfill (resumable; re-run to continue) | `scripts\build_requirement_sets.py` with `DATABASE_URL=sqlite:///…/backfill/work.db`, `YM_LLM_ORDER=nvidia,nvidia_alt`, `YM_EXTRACTION_WORKERS=24`, `YM_LLM_CONCURRENCY=24` | `backfill\work.db` only |
| 3. Export, local import, report (repeatable) | `powershell -ExecutionPolicy Bypass -File backfill\finish.ps1` | `backfill\export\`, the local DB's two rule tables (after an automatic verified backup), `BACKFILL_REPORT.md`, `manual_review.csv` |

* **Progress:** `backfill\logs\build.log` shows `done / failed / remaining`.
* **To resume after an interruption** (the script skips finished schemes), use PowerShell with these
  settings:

  ```
  $env:DATABASE_URL='sqlite:///C:/Users/<you>/Desktop/yojana/backfill/work.db'; $env:YM_LLM_ORDER='nvidia,nvidia_alt'
  venv\Scripts\python scripts\build_requirement_sets.py --workers 24 --request-interval 0
  ```

  The build script's own defaults (`--workers 1 --request-interval 5`, added on 2026-12-01 to avoid bursts)
  are about 20× slower. At 24 workers the free NVIDIA endpoint returned no rate-limit errors.
* **Results:** `backfill\BACKFILL_REPORT.md`.
* **Schemes needing a person:** `backfill\manual_review.csv`.

## What is stored (identical to the live pipeline)

Each scheme gets one `ym_scheme_requirements` row, keyed by its text hash (the text plus the summary
conditions). Its fields:
* requirements (attribute, operator, value, subject, mandatory/optional, objective/subjective, acquirable,
  `applies_when`, source evidence);
* the AND/OR logic tree;
* documents;
* `notes`: verification, unit accounting, provenance.

Status is `ok` (complete: the engine may decide "eligible") or `incomplete` ("review required": never
eligible). New specialised facts become `x_…` rows in `ym_attribute_definition`. Rule sets that were already
complete are kept, not redone.

## Getting the rule sets into production (PostgreSQL on Render or Vercel)

Production is seeded from `data/scheme_catalog.json.gz`, which contains no rule sets. To add them:

1. **Back up the production database** (Render dashboard → PostgreSQL → Backups, or `pg_dump`).
2. **Set the production connection string** in a terminal: `set DATABASE_URL=postgresql://…` (from the
   Render dashboard).
3. **Dry run:**
   `python scripts\import_rule_sets.py backfill\export\rule_sets.json.gz`
   It shows what would be imported and what would be skipped.
4. **Apply:**
   `python scripts\import_rule_sets.py backfill\export\rule_sets.json.gz --apply --confirm-backup`
5. **Restart the web service** so the scheme index reloads.

The import writes only `ym_scheme_requirements` and `ym_attribute_definition`, in one transaction:
* A set is imported only where the target scheme's text **and** summary conditions match exactly.
* It never overwrites a complete set, and never touches schemes, users or answers.
* It can be repeated safely, for example after the backfill finishes more schemes.
