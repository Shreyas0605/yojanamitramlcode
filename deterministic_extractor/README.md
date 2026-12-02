# Standalone deterministic scheme-condition extractor

This package reads the existing scheme catalogue and writes independent JSON artifacts. It is not imported by the application, scraper, provider configuration, matcher, or any production write path. It has no AI or network dependency; runtime code uses Python's standard library and reads the existing attribute registry and database in SQLite read-only mode.

## Inputs inspected

- Scheme prose: `eligibility`, `exclusions`, `target_audience`, `description`, `benefits`, `documents_required`, and `application_process`.
- The catalogue's existing structured scheme-rule fields are preserved separately in `stored_scheme_attributes.json`; they are not mislabeled as independently extracted prose conditions.
- The catalogue's top-level legacy `conditions` array is streamed read-only and included separately in `legacy_condition_comparison.json`. Text-overlap flags are pointers for review, not assertions that a stored rule is correct.
- Standard and custom attribute definitions are loaded read-only from `ymcore.attributes` and `instance/yojanamitra.db`. New custom proposals remain pending human review.

Sentence offsets refer to the cleaned source-field text used by the splitter. Every sentence receives a classification and processing status. Ambiguous scope, unsupported values, uncertain logic, and new custom proposals are explicitly routed to review.

## Run tests and benchmark

From the repository root:

```powershell
py -3 -X utf8 -m unittest discover -s deterministic_extractor/tests -v
py -3 -X utf8 -m deterministic_extractor.benchmark
```

The benchmark uses 50 hand-labelled sentences sampled from 50 actual catalogue schemes plus 50 hand-labelled linguistic stress cases. The quality gate is at least 90% for every measured category. This is a targeted validation sample, not a statistical guarantee about every scheme or wording style.

## Run or resume the full catalogue

```powershell
py -3 -X utf8 -m deterministic_extractor.runner --input data/scheme_catalog.json.gz --output-dir deterministic_extractor/output --checkpoint-every 50 --retry-limit 2
```

The runner writes under `output/<extractor-version>_<catalogue-hash-prefix>/`, atomically saves one JSON checkpoint record per completed scheme, and updates that run's `checkpoint.json` every batch. Re-running the same command with the same input hash and extractor version skips completed records and retries failures. Do not delete the run directory if resuming. A changed catalogue hash or extractor version receives a separate run directory, preserving prior outputs.

The batch is resumable across terminal/session interruptions. If the process stops, run the same command again. The runner does not claim work continued while it was stopped.

## Output files

- `extracted_conditions.json` — evidence-linked condition candidates, exclusions, exceptions and priorities, including parsed logic and review status.
- `extracted_attributes.json` — existing registry entries plus proposed custom attributes with scheme/source references.
- `scheme_extraction_summary.json` — statement, condition, attribute, unresolved, duplicate, legacy and structured-field counts per scheme.
- `unresolved_conditions.json` — source statements and extracted candidates that require review.
- `extraction_errors.json` — failed/malformed records and retry information.
- `legacy_condition_comparison.json` — legacy condition rows and conservative source-text overlap observations.
- `stored_scheme_attributes.json` — existing structured catalogue rule fields, preserved for side-by-side review.
- `extraction_manifest.json` — catalogue hash, scheme counts, output hashes, runtime and completion state.
- `checkpoint.json` and `checkpoint_records/` — resumable run state inside the version/hash-specific run directory.

## Limits

The parser is deliberately deterministic and conservative. It handles common English thresholds, explicit negation, list connectors, common exceptions and a curated attribute vocabulary. It does not perform full dependency parsing, multilingual extraction, legal interpretation, or semantic entailment. Mixed or nested logic and unfamiliar concepts may remain unresolved. The extracted JSON is an audit/review artifact, not an approved eligibility rule set and not safe to feed into matching without separate validation.
