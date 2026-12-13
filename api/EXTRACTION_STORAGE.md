# Scheme extraction storage

The database table `ym_scheme_requirements` remains the matching source of truth. Each newly committed extraction is also atomically written to a provider-specific JSONL export:

- `data/extracted_conditions_nvidia.jsonl`
- `data/extracted_conditions_gemini_from_here.jsonl`

Each line is one scheme/text-version record and includes the requirements, logic, documents, review notes, status, model, provider and source text hash. Re-running an extraction for the same scheme text updates that provider file's matching record instead of adding a duplicate. These generated exports are Git-ignored.

To backfill results already in the database, run from the repository root:

```powershell
py -3.10 scripts\export_extractions_by_provider.py
```

For extraction runs, the batch command now defaults to one scheme worker and a five-second minimum between calls to the selected provider. These defaults reduce request bursts; if the provider still returns HTTP 429, its account quota/rate limit is the blocker, so pause or use the other provider rather than increasing concurrency.

The JSONL exports are convenient for auditing and provider comparisons; they are not a replacement for the database. For durable hosted storage, keep using the configured database and set `YM_EXTRACTION_EXPORT_DIR` to a persistent mounted disk if you need the export files to survive redeployments.
