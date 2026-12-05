# Controlled NVIDIA Extraction Report — Positions 256–265

Fresh AI extraction; deterministic fallback was not used.

## Per-scheme

| Scheme | Source | Status | Latency | Reqs | Mapped % | Verbatim % | Gate | Review | Engine |
|---|---|---|---:|---:|---:|---:|---|---:|---|
| 281 Tablet Assistance to Scheduled Caste Stu | llm_missing_run | incomplete | 110.6s | 9 | 33.3% | 44.4% | medium | 6 | 23/23 |
| 282 Meghalaya Agriculture Response Vehicle S | llm_missing_run | incomplete | 205.8s | 34 | 11.8% | 76.5% | high | 2 | 55/55 |
| 283 Go-Green Three Wheelers Scheme (GBOCWWB) | llm_missing_run | ok | 53.1s | 7 | 85.7% | 0.0% | high | 1 | 25/25 |
| 284 Krishi Yantra | llm_missing_run | ok | 31.5s | 6 | 33.3% | 0.0% | medium | 10 | 22/22 |
| 285 Scheme of Giving Awards to Eminent Artis | llm_missing_run | ok | 33.8s | 3 | 100.0% | 0.0% | medium | 5 | 15/15 |
| 286 Relief under Natural Calamity / Pandemic | llm_missing_run | ok | 90.0s | 7 | 71.4% | 0.0% | medium | 9 | 27/27 |
| 287 Government Working Women’s Hostel | llm_missing_run | incomplete | 111.7s | 5 | 60.0% | 20.0% | blocked | 7 | 22/22 |
| 288 Funeral Assistance Scheme (PULWS) | llm_missing_run | ok | 125.4s | 7 | 85.7% | 0.0% | medium | 8 | 25/25 |
| 289 Suraksha Laghu Evan Simant Vriddhajan Kr | llm_missing_run | ok | 81.8s | 6 | 100.0% | 0.0% | medium | 3 | 27/27 |
| 290 Chief Minister’s Girl Child Protection S | llm_missing_run | ok | 66.0s | 12 | 25.0% | 25.0% | medium | 9 | 38/38 |

## Aggregate vs first-250 AI baseline

| Metric | Controlled 5 | First-250 AI sources |
|---|---:|---|
| Requirements | 96 | see baseline table |
| Attribute-mapped % | 42.7% | {'first10_curated': {'schemes': 9, 'requirements': 47, 'verbatim_pct': 0.0, 'mapped_pct': 100.0}, 'manual_review': {'schemes': 2, 'requirements': 17, 'verbatim_pct': 0.0, 'mapped_pct': 100.0}, 'db_ok': {'schemes': 193, 'requirements': 1119, 'verbatim_pct': 6.2, 'mapped_pct': 93.8}, 'llm_missing_run': {'schemes': 45, 'requirements': 328, 'verbatim_pct': 16.5, 'mapped_pct': 83.5}, 'jsonl_nvidia': {'schemes': 1, 'requirements': 8, 'verbatim_pct': 75.0, 'mapped_pct': 25.0}} |
| Verbatim-only % | 35.4% | {'first10_curated': {'schemes': 9, 'requirements': 47, 'verbatim_pct': 0.0, 'mapped_pct': 100.0}, 'manual_review': {'schemes': 2, 'requirements': 17, 'verbatim_pct': 0.0, 'mapped_pct': 100.0}, 'db_ok': {'schemes': 193, 'requirements': 1119, 'verbatim_pct': 6.2, 'mapped_pct': 93.8}, 'llm_missing_run': {'schemes': 45, 'requirements': 328, 'verbatim_pct': 16.5, 'mapped_pct': 83.5}, 'jsonl_nvidia': {'schemes': 1, 'requirements': 8, 'verbatim_pct': 75.0, 'mapped_pct': 25.0}} |
| Exclusions/negated | 11 | — |
| Relaxations | 0 | — |
| Conditional (applies_when) | 6 | — |
| Evidence methods | {'exact': 96} | — |
| Evidence ambiguous | 0 | — |

## Gate

Controlled: {'confidence': {'medium': 7, 'high': 2, 'blocked': 1}, 'structurally_valid': 9, 'semantically_verified': 0, 'publishable': 0, 'blocked': 1, 'review_queue': 60, 'review_codes': {'eligibility_statements_unrepresented': 37, 'threshold_in_boolean_name': 11, 'duplicate_verbatim_conditions': 2, 'non_eligibility_in_tree': 5, 'duration_unit_mismatch': 1, 'semantic_incompatible': 2, 'exclusion_framed_evidence': 1, 'threshold_not_in_evidence': 1}}

First-250 baseline gate: {'confidence': {'medium': 194, 'high': 55, 'blocked': 1}, 'structurally_valid': 249, 'semantically_verified': 33, 'publishable': 33, 'blocked': 1, 'review_queue': 894, 'review_codes': {'eligibility_statements_unrepresented': 665, 'threshold_in_boolean_name': 102, 'exclusion_framed_evidence': 14, 'relaxation_not_modelled': 6, 'threshold_not_in_evidence': 37, 'duplicate_verbatim_conditions': 4, 'non_eligibility_in_tree': 59, 'scope_mismatch': 1, 'evidence_section_level': 2, 'duration_unit_mismatch': 2, 'semantic_incompatible': 1, 'gender_condition_scope_review': 1}}

## Logic

All nodes 12, any nodes 3, mandatory missing 0, conflicts []

## Threshold handling

- s281 R1 social_category eq sc neg=False in_evidence=None aw=None
- s281 R2 social_category eq sc neg=False in_evidence=None aw={'attribute': 'state', 'operator': 'eq', 'value': 'gujarat', 'attribute_class': {'class': 'standard', 'profile_field': 'state', 'canonical': 'state'}}
- s285 R2 age lte 18.0 neg=False in_evidence=True aw=None
- s286 R3 age gte 18.0 neg=False in_evidence=True aw=None
- s287 R2 annual_income lte 300000.0 neg=False in_evidence=False aw={'attribute': 'district', 'operator': 'eq', 'value': 'Chennai', 'attribute_class': {'class': 'standard', 'profile_field': 'district', 'canonical': 'district'}}
- s287 R3 annual_income lte 180000.0 neg=False in_evidence=False aw={'attribute': 'district', 'operator': 'eq', 'value': 'Chennai', 'attribute_class': {'class': 'standard', 'profile_field': 'district', 'canonical': 'district'}}
- s289 R4 age gt 55.0 neg=False in_evidence=True aw={'attribute': 'gender', 'operator': 'eq', 'value': 'female', 'attribute_class': {'class': 'standard', 'profile_field': 'gender', 'canonical': 'gender'}}
- s289 R5 age gt 58.0 neg=False in_evidence=True aw={'attribute': 'gender', 'operator': 'eq', 'value': 'male', 'attribute_class': {'class': 'standard', 'profile_field': 'gender', 'canonical': 'gender'}}
- s290 R3 annual_family_income lte 72000.0 neg=False in_evidence=True aw=None

## API behaviour

- 281: status=incomplete reqs=9 elapsed=110.6s error=None
- 282: status=incomplete reqs=15 elapsed=205.8s error=None
- 283: status=ok reqs=7 elapsed=53.1s error=None
- 284: status=ok reqs=6 elapsed=31.5s error=None
- 285: status=ok reqs=3 elapsed=33.8s error=None
- 286: status=ok reqs=7 elapsed=90.0s error=None
- 287: status=incomplete reqs=6 elapsed=111.7s error=None
- 288: status=ok reqs=7 elapsed=125.4s error=None
- 289: status=ok reqs=7 elapsed=81.8s error=None
- 290: status=ok reqs=12 elapsed=66.0s error=None