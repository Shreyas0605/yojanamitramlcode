# Independent Benchmark Audit — v0.5.0

## Existing benchmark is not independent

The original `benchmark.py` suite is not a held-out estimate:

- `catalogue_benchmark.json` evaluates the **first sentence** of the eligibility field for 50 manually labelled schemes, not all eligibility conditions, exclusions, exceptions, or full documents.
- `benchmark_cases.json` contains hand-authored phrases designed around the implemented regex patterns and then runs those patterns directly. It tests whether selected patterns fire, not discovery of unseen concepts.
- The custom-attribute checks are seven fixed synthetic phrases and five pairwise dedup checks. They do not test the variety of credentials, registration, enterprise, ownership, membership, or financial restrictions in the catalogue.
- No split or isolation prevents pattern authors from seeing the benchmark examples during implementation. No evidence of leakage is required to conclude the evaluation is not independent; it simply was not designed as held out.
- The benchmark reports 100% on its fixed cases. This result is a narrow regression-test result only and must not be presented as extraction accuracy across 4,411 schemes.

## Post-hoc independent checks performed

1. Recomputed `classify_sentence` from the original source sentence and source field for every emitted condition atom.
2. Recomputed atom-level `classify_kind` using the reclassified source status.
3. Ran direct semantic contrast probes for land ownership/cultivation/lease/tenancy, training completed/enrolled, certificate/qualification, organization membership, business ownership/operation, prior application/benefit, experience, disability certification, and loan default.
4. Compared full-catalogue field distributions and output hashes.

These are useful falsification checks, but they are **not a manually labelled held-out government-scheme benchmark**. Therefore the requested independent-set metrics are:

| Metric | Measured result |
|---|---|
| Condition detection precision / recall / F1 | Not measured against independent gold. |
| Attribute identification | Not measured against independent gold. |
| Custom-attribute discovery precision / recall | Not measured against independent gold. |
| Exclusion detection | Not measured against independent gold. |
| Exception detection | Not measured against independent gold. |
| Negation | Not measured against independent gold. |
| AND/OR logic | Not measured against independent gold. |
| Evidence traceability | 109,343/109,343 rows contain source text; this is structural presence, not semantic accuracy. |

The original suite's 18 logic cases, 50 real-scheme sentence cases and 50 synthetic cases remain regression fixtures, not a held-out benchmark. No new tuned model or extractor version was created in this audit.

## Full-catalogue consistency results

- 34,557/109,343 source classification values (31.6%) disagree with reclassification from their own source sentence and field.
- 887 `kind` values disagree with recomputing the rule on the atom and recomputed source status.
- Structural validation reports 0 errors, because that validator checks required keys, evidence presence, key format and value/operator consistency. It does not detect the semantic label failures above.

## Proper next benchmark design

Use the preselected 200-scheme stratified sample in `audit_v0_5/sample_sources.json`, have reviewers annotate all original source clauses without seeing extractor predictions, adjudicate disagreements, and freeze the resulting source spans and labels. Use a disjoint, separately sampled scheme set for the final test; keep it inaccessible while correcting v0.6.0. Report micro and macro precision/recall/F1 by condition type and by scheme, plus separate attribute and logic metrics. Do not count sentence coverage or nonempty source evidence as correctness.
