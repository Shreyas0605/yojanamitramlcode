# Repair-model pilot data readiness

## Scope

Reviewed the relevant extraction, audit, and correction artifacts dated Dec 2–5, 2026. A paired-state repair pilot has since been trained and evaluated. No production extraction code or provider settings were changed.

## Curated counts

- Structured scope-250 repairs marked implemented and tested: 97.
- Included after exact source-evidence, pre-repair-state, final-state, and test-reference checks: **90** across **37 schemes**.
- Unseen-scheme holdout: **17 actions across 8 schemes**. Training candidates: **73 actions across 29 schemes**.
- Source-backed manual before/after pairs held out separately: **13**.
- Excluded structured records: **11** (4 not fully verified; 7 verified-status rows fail source-evidence or before-state checks).
- No verified `drop_advisory` patch survives the integrity checks; that class is absent from this pilot corpus.

## Patch action coverage

| Action | Training candidates | Unseen-scheme holdout | Total |
|---|---:|---:|---:|
| `add_requirement` | 5 | 1 | 6 |
| `drop_moved` | 26 | 6 | 32 |
| `semantic_repair` | 42 | 10 | 52 |

## Exclusion reasons

| Reason | Records |
|---|---:|
| evidence quote does not match the saved source after whitespace/entity normalization | 4 |
| recorded before-state does not match the pre-repair snapshot | 3 |
| repair is not marked implemented_and_tested | 4 |

## Other reviewed artifacts and limits

- `data/most_important_schemes_run_20261204/MANUAL_REPAIR_AUDIT.md` documents 13 source-backed repairs; original and corrected payloads are preserved. They are held out because they are whole-scheme repairs, unlike the structured patch actions.
- `data/scope250/EXCEPTION_RESOLUTION_250.json` has 70 `review_required` items. They are unresolved findings, not correction labels, and are excluded.
- The 419-scheme archive is extraction output, not a gold repair set. Incomplete and unreviewed outputs are not training targets.
- The Dec 2 v0.5 audit says its 200-scheme sample was not fully manually annotated; it is not treated as repair-model gold data.
- Saved provenance includes stage/provider/model/error metadata, not full prompts and responses. The pilot uses audited findings and source-linked patches as the closest available repair-stage inputs.
- Existing YMSLM was trained for condition extraction, not patch generation; its report shows weak document OOD performance. It is not assumed to be a suitable repair model.

## Readiness decision

The corpus supports a small supervised repair pilot and held-out evaluation, not a claim of autonomous production reliability. Before integration, a candidate must pass the unseen-scheme and manual holdouts, exact patch checks, and the existing extraction validators. If it abstains or fails those gates, the API repair fallback remains necessary. No extractor integration is part of this experiment.

## Training pilot result (Dec 5, 2026)

The paired-state run is documented in `TRAINING_EVALUATION_REPORT_V2.md`. It used 73 vetted patch examples across 29 training schemes, with scheme-held-out and separate manual before/after checks. On held-out repairs the repair/no-change gate got 23/34 cases right, but falsely recommended repair on 11/17 already-corrected reverse cases. On all 13 manual pairs, it predicted repair for both sides, so all 13 corrected states were false positives. Nearest-patch retrieval exactly matched **0/17** held-out patches when all rule fields and evidence were checked. The model is not safe or capable enough to integrate; the saved artifact is experimental only.

The follow-up grouped-CV result is in `TRAINING_EVALUATION_REPORT_V3.md` and is the latest run: 25/34 scheme-held-out cases correct, with 9/17 corrected-state false positives; manual pairs stayed at 13/26, with all 13 corrected states falsely flagged. Exact patch retrieval remained **0/17**. Hyperparameters were selected using only grouped folds on training schemes. The v3 model also fails the safety bar and was not integrated.
