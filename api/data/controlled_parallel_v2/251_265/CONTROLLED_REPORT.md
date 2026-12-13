# Controlled NVIDIA Extraction Report — Positions 251–265 (15 schemes)

Fresh AI extraction; deterministic fallback was not used. Provider/vendor: NVIDIA primary model, with the repository chain allowing the NVIDIA alternate model (`nvidia_alt`) inside the same vendor. No vendor switch is performed.

## Per-scheme

| Scheme | Source | Status | Latency | Reqs | Mapped % | Verbatim % | Gate | Review | Engine |
|---|---|---|---:|---:|---:|---:|---|---:|---|
| 276 Maternity Assistance Scheme- Gujarat Lab | llm_missing_run | ok | 90.9s | 9 | 100.0% | 0.0% | high | 6 | 31/31 |
| 277 National Handicrafts Development Program | llm_missing_run | ok | 85.9s | 5 | 100.0% | 0.0% | medium | 6 | 22/22 |
| 278 Scholarship/Stipend to SC Students for I | llm_missing_run | ok | 142.3s | 8 | 62.5% | 37.5% | medium | 5 | 24/24 |
| 279 Cash Grant in lieu of Sewing Machine | llm_missing_run | ok | 62.5s | 4 | 75.0% | 25.0% | medium | 5 | 14/14 |
| 280 Walk In Tunnel | llm_missing_run | ok | 136.2s | 5 | 100.0% | 0.0% | medium | 2 | 19/19 |
| 281 Tablet Assistance to Scheduled Caste Stu | llm_missing_run | ok | 270.7s | 8 | 100.0% | 0.0% | medium | 7 | 28/28 |
| 282 Meghalaya Agriculture Response Vehicle S | llm_missing_run | incomplete | 226.9s | 13 | 69.2% | 30.8% | medium | 6 | 40/40 |
| 283 Go-Green Three Wheelers Scheme (GBOCWWB) | llm_missing_run | ok | 60.2s | 7 | 100.0% | 0.0% | high | 1 | 25/25 |
| 284 Krishi Yantra | llm_missing_run | ok | 118.5s | 8 | 100.0% | 0.0% | medium | 10 | 28/28 |
| 285 Scheme of Giving Awards to Eminent Artis | llm_missing_run | ok | 67.0s | 3 | 100.0% | 0.0% | medium | 5 | 15/15 |
| 286 Relief under Natural Calamity / Pandemic | llm_missing_run | ok | 151.3s | 8 | 100.0% | 0.0% | medium | 10 | 30/30 |
| 287 Government Working Women’s Hostel | llm_missing_run | ok | 45.7s | 6 | 100.0% | 0.0% | blocked | 7 | 28/28 |
| 288 Funeral Assistance Scheme (PULWS) | llm_missing_run | ok | 279.3s | 8 | 100.0% | 0.0% | medium | 8 | 28/28 |
| 289 Suraksha Laghu Evan Simant Vriddhajan Kr | llm_missing_run | incomplete | 204.2s | 5 | 100.0% | 0.0% | medium | 4 | 24/24 |
| 290 Chief Minister’s Girl Child Protection S | llm_missing_run | ok | 141.8s | 13 | 69.2% | 30.8% | medium | 10 | 40/40 |

## Aggregate vs first-250 AI baseline (15 controlled schemes)

| Metric | Controlled 15 | First-250 AI sources |
|---|---:|---|
| Requirements | 110 | see baseline table |
| Attribute-mapped % | 89.1% | {'first10_curated': {'schemes': 9, 'requirements': 47, 'verbatim_pct': 0.0, 'mapped_pct': 100.0}, 'manual_review': {'schemes': 2, 'requirements': 17, 'verbatim_pct': 0.0, 'mapped_pct': 100.0}, 'db_ok': {'schemes': 193, 'requirements': 1119, 'verbatim_pct': 6.2, 'mapped_pct': 93.8}, 'llm_missing_run': {'schemes': 45, 'requirements': 328, 'verbatim_pct': 16.5, 'mapped_pct': 83.5}, 'jsonl_nvidia': {'schemes': 1, 'requirements': 8, 'verbatim_pct': 75.0, 'mapped_pct': 25.0}} |
| Verbatim-only % | 10.9% | {'first10_curated': {'schemes': 9, 'requirements': 47, 'verbatim_pct': 0.0, 'mapped_pct': 100.0}, 'manual_review': {'schemes': 2, 'requirements': 17, 'verbatim_pct': 0.0, 'mapped_pct': 100.0}, 'db_ok': {'schemes': 193, 'requirements': 1119, 'verbatim_pct': 6.2, 'mapped_pct': 93.8}, 'llm_missing_run': {'schemes': 45, 'requirements': 328, 'verbatim_pct': 16.5, 'mapped_pct': 83.5}, 'jsonl_nvidia': {'schemes': 1, 'requirements': 8, 'verbatim_pct': 75.0, 'mapped_pct': 25.0}} |
| Exclusions/negated | 14 | — |
| Relaxations | 0 | — |
| Conditional (applies_when) | 14 | — |
| Evidence methods | {'exact': 110} | — |
| Evidence ambiguous | 0 | — |

## Gate

Controlled: {'confidence': {'high': 2, 'medium': 12, 'blocked': 1}, 'structurally_valid': 14, 'semantically_verified': 0, 'publishable': 0, 'blocked': 1, 'review_queue': 92, 'review_codes': {'non_eligibility_in_tree': 9, 'threshold_in_boolean_name': 16, 'eligibility_statements_unrepresented': 61, 'duplicate_verbatim_conditions': 1, 'duration_unit_mismatch': 2, 'semantic_incompatible': 2, 'threshold_not_in_evidence': 1}}

First-250 baseline gate: {'confidence': {'medium': 194, 'high': 55, 'blocked': 1}, 'structurally_valid': 249, 'semantically_verified': 33, 'publishable': 33, 'blocked': 1, 'review_queue': 894, 'review_codes': {'eligibility_statements_unrepresented': 665, 'threshold_in_boolean_name': 102, 'exclusion_framed_evidence': 14, 'relaxation_not_modelled': 6, 'threshold_not_in_evidence': 37, 'duplicate_verbatim_conditions': 4, 'non_eligibility_in_tree': 59, 'scope_mismatch': 1, 'evidence_section_level': 2, 'duration_unit_mismatch': 2, 'semantic_incompatible': 1, 'gender_condition_scope_review': 1}}

## Logic

All nodes 18, any nodes 4, mandatory missing 0, conflicts []

## Threshold handling

- s277 R4 age gte 60.0 neg=False in_evidence=True aw={'attribute': 'is_disabled', 'operator': 'is_true', 'value': None, 'attribute_class': {'class': 'standard', 'profile_field': 'is_disabled', 'canonical': 'is_disabled'}}
- s278 R1 social_category eq sc neg=False in_evidence=None aw=None
- s278 R4 annual_family_income lte 600000.0 neg=False in_evidence=True aw=None
- s281 R2 social_category eq sc neg=False in_evidence=None aw=None
- s281 R3 social_category eq sc neg=False in_evidence=None aw={'attribute': 'state', 'operator': 'eq', 'value': 'gujarat', 'attribute_class': {'class': 'standard', 'profile_field': 'state', 'canonical': 'state'}}
- s282 R2 age gt 18 neg=False in_evidence=True aw=None
- s282 R3 age gt 18 neg=False in_evidence=True aw=None
- s285 R2 age lte 18.0 neg=False in_evidence=True aw=None
- s286 R4 age gte 18.0 neg=False in_evidence=True aw=None
- s287 R3 annual_income lte 300000.0 neg=False in_evidence=False aw={'attribute': 'district', 'operator': 'eq', 'value': 'Chennai', 'attribute_class': {'class': 'standard', 'profile_field': 'district', 'canonical': 'district'}}
- s287 R4 annual_income lte 180000.0 neg=False in_evidence=False aw={'attribute': 'district', 'operator': 'eq', 'value': 'Chennai', 'attribute_class': {'class': 'standard', 'profile_field': 'district', 'canonical': 'district'}}
- s289 R4 age gt 55 neg=False in_evidence=True aw={'attribute': 'gender', 'operator': 'eq', 'value': 'female', 'attribute_class': {'class': 'standard', 'profile_field': 'gender', 'canonical': 'gender'}}
- s289 R5 age gt 58 neg=False in_evidence=True aw={'attribute': 'gender', 'operator': 'eq', 'value': 'male', 'attribute_class': {'class': 'standard', 'profile_field': 'gender', 'canonical': 'gender'}}
- s290 R2 annual_family_income lte 72000.0 neg=False in_evidence=True aw=None

## API behaviour

- 276: status=ok reqs=11 elapsed=90.9s error=None
- 277: status=ok reqs=5 elapsed=85.9s error=None
- 278: status=ok reqs=8 elapsed=142.3s error=None
- 279: status=ok reqs=4 elapsed=62.5s error=None
- 280: status=ok reqs=5 elapsed=136.2s error=None
- 281: status=ok reqs=8 elapsed=270.7s error=None
- 282: status=incomplete reqs=13 elapsed=226.9s error=None
- 283: status=ok reqs=7 elapsed=60.2s error=None
- 284: status=ok reqs=10 elapsed=118.5s error=None
- 285: status=ok reqs=3 elapsed=67.0s error=None
- 286: status=ok reqs=8 elapsed=151.3s error=None
- 287: status=ok reqs=6 elapsed=45.7s error=None
- 288: status=ok reqs=8 elapsed=279.3s error=None
- 289: status=incomplete reqs=6 elapsed=204.2s error=None
- 290: status=ok reqs=13 elapsed=141.8s error=None

## Scheduler / recovery / rate limits

- Schemes: 15; workers: 15; wall: 870.0s; throughput: 1.03/min; avg latency: 150.6s
- Initial job statuses: {'done': 12, 'done_incomplete': 2, 'done_failed': 1}
- Final (reconciled) statuses: {'done_ok': 12, 'done_incomplete': 2, 'recovered_ok': 1}
- Recovery: scheme 287 initial=done_failed final_payload=ok dir=data/recover287/llm_missing
- Per-key rate-limit events: {'0': 5, '1': 4, '2': 3, '3': 8, '4': 4, '5': 4, '6': 10, '7': 4, '8': 8, '9': 8, '10': 11, '11': 7, '12': 5, '13': 4, '14': 4}
- Rate-limit counts are observed metrics only; they do not justify scaling to a larger batch or imply linear worker scaling.

## Interpretation limits

- Attribute-mapped % includes proposed custom attributes and is not evidence of logical correctness, scope correctness, or publication readiness.