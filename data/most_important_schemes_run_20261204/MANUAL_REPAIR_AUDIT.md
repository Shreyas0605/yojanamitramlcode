# Priority Scheme Batch — Manual Repair Audit

Date: 2026-12-04  
Scope: the 13 scheme records that finished the provider run as `incomplete`  
Method: source-backed offline correction; **zero provider/API calls**

## Result

All 13 records now have a reconciled eligibility payload in the run directory. The original model-produced records are retained in `attempts/pre_manual_repair/`. The corrected payloads are copied to the run root and included in `data/most important schemes.json`.

## Repairs

| Scheme ID | Scheme | Repair |
|---:|---|---|
| 17 | Soil Health Card Scheme | The “relaxation” was the explicit exception for changed land ownership/cultivation rights. Kept the two-year card exclusion and exception branch; cleared the false numeric-limit warning. |
| 479 | PM Matsya Sampada | Mapped Business Entity/Industries catalogue tags to the source-listed entrepreneurs/private firms and fisheries entities. Tags are metadata, not extra eligibility gates. |
| 485 | PM Formalisation of Micro Food Processing Enterprises | Classified all 13 previously unaccounted units: headings, SHG data-collection steps, benefit disbursal, linked-programme background and implementation support. They were not omitted applicant eligibility conditions. |
| 861 | National Beekeeping & Honey Mission | “Anyone can apply” supports the broad audience tag; kept it as metadata rather than a restrictive condition. |
| 888 | DDU-GKY | Preserved the ordinary 15–35 age branch and explicit special-group 15–45 branch. Cleared the false warning that the 45-year limit was absent. |
| 1030 | PM Mudra | Retained Tarun Plus repayment only when the defined Tarun Plus selector is true. Removed duplicated private-company/other-legal-form fragments from the mandatory gate; R4 already includes them and JLG. |
| 1354 | PM-KISAN | The source explicitly says “All landholding farmers’ families”; mapped the Family catalogue tag to the family landholding rules. |
| 1388 | PM Kisan Maandhan | Cleared the generic relaxation warning: the MTS/Class IV/Group D exception is explicit. Preserved the existing negative-condition polarity. |
| 1897 | OBC Post-Matric Scholarship | Cleared the generic relaxation warning: the Group A subsequent-failure exception is explicit and represented as an OR with the no-subsequent-failure rule. |
| 2604 | ST Fellowship & Scholarship | Split Part-A Fellowship and Part-B Scholarship into separate OR paths, added the explicit track selector, scoped each track’s requirements, converted the Part-A 36-year cap to an age rule, and removed duplicated narrative/documentation/priority units from the eligibility gate. |
| 3796 | PM Vishwakarma | Kept the official artisan/craftsperson and 18-trade conditions narrow; treated “Artists” as a catalogue category tag, not an expansion of eligibility. |
| 3899 | National Overseas Scholarship | Removed the second-child clause from the automatic eligibility AND gate; it is an annual slot-availability check, while the two-child limit remains. Scoped J-1 visa to US universities. |
| 4328 | Stand-Up India | Separated individual and non-individual enterprise paths. The male SC/ST rule is only in the individual path; 51% SC/ST/woman ownership and control is only in the business-entity path. The per-branch lending target is not an individual applicant gate. |

## Files changed

- `scripts/batch/repair_most_important_incomplete.py` — repeatable repair procedure; writes a review copy and makes no model calls.
- `data/most_important_schemes_run_20261204/manual_repair_review/` — staged corrected JSON records, merged attribute definitions and repair summary.
- `data/most_important_schemes_run_20261204/<id>.json` — canonical corrected records after promotion.
- `data/most_important_schemes_run_20261204/_new_attribute_definitions.json` — includes the US-university scope question for the J-1 condition.
- `data/most_important_schemes_run_20261204/_ledger.json`, `_parallel_jobs.db`, `_parallel_summary.json` — run status metadata reconciled to the repaired records.
- `data/most important schemes.json` — refreshed 64-scheme aggregate.

## Limits

`complete` here means the stored source units and conditional eligibility paths are represented in the extracted record. It does not mean an administrator has verified a live slot allocation, application deadline, institutional admission, or supporting documents. The second-child NOS availability check remains explicitly in `notes.admin`. No production app code, production database, AI provider configuration, or source catalogue was modified.
