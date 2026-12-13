# Controlled NVIDIA Extraction Report — Positions 251–255

Fresh AI extraction; deterministic fallback was not used.

## Per-scheme

| Scheme | Source | Status | Latency | Reqs | Mapped % | Verbatim % | Gate | Review | Engine |
|---|---|---|---:|---:|---:|---:|---|---:|---|
| 276 Maternity Assistance Scheme- Gujarat Lab | llm_missing_run | ok | 102.0s | 8 | 37.5% | 0.0% | high | 5 | 28/28 |
| 277 National Handicrafts Development Program | llm_missing_run | incomplete | 140.9s | 5 | 20.0% | 20.0% | medium | 5 | 21/21 |
| 278 Scholarship/Stipend to SC Students for I | llm_missing_run | ok | 144.0s | 15 | 26.7% | 40.0% | medium | 4 | 39/39 |
| 279 Cash Grant in lieu of Sewing Machine | llm_missing_run | ok | 71.4s | 3 | 33.3% | 33.3% | medium | 5 | 11/11 |
| 280 Walk In Tunnel | llm_missing_run | ok | 17.2s | 6 | 83.3% | 0.0% | medium | 2 | 22/22 |

## Aggregate vs first-250 AI baseline

| Metric | Controlled 5 | First-250 AI sources |
|---|---:|---|
| Requirements | 37 | see baseline table |
| Attribute-mapped % | 37.8% | {'first10_curated': {'schemes': 9, 'requirements': 47, 'verbatim_pct': 0.0, 'mapped_pct': 100.0}, 'manual_review': {'schemes': 2, 'requirements': 17, 'verbatim_pct': 0.0, 'mapped_pct': 100.0}, 'db_ok': {'schemes': 193, 'requirements': 1119, 'verbatim_pct': 6.2, 'mapped_pct': 93.8}, 'llm_missing_run': {'schemes': 45, 'requirements': 328, 'verbatim_pct': 16.5, 'mapped_pct': 83.5}, 'jsonl_nvidia': {'schemes': 1, 'requirements': 8, 'verbatim_pct': 75.0, 'mapped_pct': 25.0}} |
| Verbatim-only % | 21.6% | {'first10_curated': {'schemes': 9, 'requirements': 47, 'verbatim_pct': 0.0, 'mapped_pct': 100.0}, 'manual_review': {'schemes': 2, 'requirements': 17, 'verbatim_pct': 0.0, 'mapped_pct': 100.0}, 'db_ok': {'schemes': 193, 'requirements': 1119, 'verbatim_pct': 6.2, 'mapped_pct': 93.8}, 'llm_missing_run': {'schemes': 45, 'requirements': 328, 'verbatim_pct': 16.5, 'mapped_pct': 83.5}, 'jsonl_nvidia': {'schemes': 1, 'requirements': 8, 'verbatim_pct': 75.0, 'mapped_pct': 25.0}} |
| Exclusions/negated | 4 | — |
| Relaxations | 0 | — |
| Conditional (applies_when) | 0 | — |
| Evidence methods | {'exact': 37} | — |
| Evidence ambiguous | 0 | — |

## Gate

Controlled: {'confidence': {'high': 1, 'medium': 4}, 'structurally_valid': 5, 'semantically_verified': 0, 'publishable': 0, 'blocked': 0, 'review_queue': 21, 'review_codes': {'non_eligibility_in_tree': 3, 'threshold_in_boolean_name': 2, 'eligibility_statements_unrepresented': 16}}

First-250 baseline gate: {'confidence': {'medium': 194, 'high': 55, 'blocked': 1}, 'structurally_valid': 249, 'semantically_verified': 33, 'publishable': 33, 'blocked': 1, 'review_queue': 894, 'review_codes': {'eligibility_statements_unrepresented': 665, 'threshold_in_boolean_name': 102, 'exclusion_framed_evidence': 14, 'relaxation_not_modelled': 6, 'threshold_not_in_evidence': 37, 'duplicate_verbatim_conditions': 4, 'non_eligibility_in_tree': 59, 'scope_mismatch': 1, 'evidence_section_level': 2, 'duration_unit_mismatch': 2, 'semantic_incompatible': 1, 'gender_condition_scope_review': 1}}

## Logic

All nodes 5, any nodes 0, mandatory missing 0, conflicts []

## Threshold handling

- s277 R4 age gte 60.0 neg=False in_evidence=True aw=None
- s278 R1 social_category eq sc neg=False in_evidence=None aw=None
- s278 R4 annual_family_income lte 600000.0 neg=False in_evidence=True aw=None

## API behaviour

- 276: status=ok reqs=10 elapsed=102.0s error=None
- 277: status=incomplete reqs=5 elapsed=140.9s error=None
- 278: status=ok reqs=15 elapsed=144.0s error=None
- 279: status=ok reqs=3 elapsed=71.4s error=None
- 280: status=ok reqs=7 elapsed=17.2s error=None