# Extended extraction benchmark (independent ground truth)

Ground truth written from scheme text alone, without looking at how the system extracts requirements
(extraction/pipeline/logic/structured modules, `tests/`, other `stress_test/` files and every `ym_*` /
`condition` table were not opened). Inputs used: the `scheme` table (opened read-only), `ymcore/attributes.py`
(vocabulary) and the original `EXTRACTION_GROUND_TRUTH.json`.

> The original GT is not present at `stress_test/EXTRACTION_GROUND_TRUTH.json` in this checkout. It exists only
> inside `stress_test/YojanaMitra_Extraction_Stress_Test_Deliverables.zip`, so `orig_loader.py` reads that single
> member from the archive in memory. Set `ORIGINAL_GT=<path>` to use another copy.

## Files

| File | Purpose |
|---|---|
| `EXTENDED_GROUND_TRUTH.json` | 27 new schemes (`XT01`-`XT27`), 290 conditions |
| `ORIGINAL_GT_SUPPLEMENT.json` | logic trees, new per-condition fields, `attribute_map`, `value_map` and `disputes` for the original 30 schemes / 169 conditions (no original value changed) |
| `check_benchmark.py` | validator (run it after any edit) |
| `build_extended_gt.py`, `gt_real.py`, `gt_synth_a.py`, `gt_synth_b.py`, `gt_long.py`, `gtlib.py` | authoring sources that generate the extended JSON (real text is copied from the DB, read-only) |
| `build_original_supplement.py`, `orig_loader.py` | generate the supplement |

Rebuild and check:
```
./venv/Scripts/python -I stress_test/overhaul/benchmark/build_extended_gt.py
./venv/Scripts/python -I stress_test/overhaul/benchmark/build_original_supplement.py
./venv/Scripts/python -I stress_test/overhaul/benchmark/check_benchmark.py
```

## Totals

| | Schemes | Conditions |
|---|---|---|
| New (this benchmark) | 27 (10 real + 17 synthetic) | 290 (286 mandatory, 4 preference-only) |
| Original | 30 | 169 |
| **Combined** | **57** | **459** |

Conditions per category (new): A 58, B 32, C 27, D 43, E 40, F 18, G 46, H 26
(real: A 23, B 16, C 11, D 13, E 20, F 10, G 16; synthetic: A 35, B 16, C 16, D 30, E 20, F 8, G 30, H 26).
H is used only for the two very long synthetic schemes; each of those conditions also has `secondary_categories`.

Sections: eligibility 253, exclusions 13, application_process 11, description 7, benefits 4, documents_required 2.
Nature: objective 269, procedural 18, subjective 3. Subject: applicant 228, household 35, other 11, parent 7, child 7, spouse 2.
158 conditions need a dynamic (non-vocabulary) attribute, 20 are fallback (ask verbatim / flag), 12 carry `applies_when`.

Schemes per phenomenon tag:

| Phenomenon | Schemes | Phenomenon | Schemes |
|---|---|---|---|
| negation_numeric | 15 | lookalike_facts | 10 |
| nested_logic | 12 | unit_conversion | 10 |
| conditional_exception | 13 | decoys | 27 |
| geographic | 23 | condition_in_application_process | 7 |
| - geo_single_state | 15 | condition_in_benefits | 5 |
| - geo_multi_state | 2 | document_qualifiers | 12 |
| - geo_district | 4 | subject_not_applicant | 14 |
| - geo_domicile_duration | 2 | subjective_procedural | 8 |
| - geo_state_in_description_only | 3 | organisation_only | 4 (3 organisation + 1 mixed) |
| long_text | 7 | | |

Very long synthetic schemes: **XT19** (eligibility 35,141 chars; core conditions at 46-47% of the text, final
conditions at 99.2-99.8%, plus one condition only in `benefits` and one only in `application_process`) and
**XT20** (30,184 chars; conditions at 47.6-48.9% and 99.0-99.7%, plus one in `benefits` and two in
`application_process`). The padding is realistic policy prose plus deterministic annexure tables (district
targets, Government orders, rates, course codes) that contain no conditions; several are listed as decoys.

## How the real schemes were chosen

Ten active rows of the `scheme` table, picked by reading the text for: several conditions, exclusion clauses,
OR alternatives, conditions outside the eligibility section, length, and an organisation beneficiary.

| Code | scheme.id | Name (short) | Why |
|---|---|---|---|
| XT01 | 2109 | Swahid Dayal Das Panika Swaniyojan Achoni (Assam) | household rule only in **benefits**, exclusions, bigha land unit, preferences |
| XT02 | 97 | BioCARe for women scientists | conditions only in **application_process**, mentor/institution conditions (subject other), OR qualifications; 11,957 chars |
| XT03 | 1530 | Nijut Moina (Assam) | exclusion only in **benefits**, "unmarried except PG/B.Ed", parent exclusion, renewal-only attendance; 8,140 chars |
| XT04 | 721 | Grant-in-Aid to Voluntary Organisations for STs | **organisation-only**, document qualifiers, discretionary exception; 22,952 chars |
| XT05 | 3078 | MMKY new boat/engine/net (Odisha) | marine-fisher target only in description, two different look-back windows, household rule; 19,479 chars |
| XT06 | 1565 | Minority widows self-employment loan | **state only in description** (Kerala), OR marital status, collateral decoys |
| XT07 | 212 | Parinayam-I (Kerala) | applicant = disabled parent, bride's age (subject child), timing rule only in **application_process** |
| XT08 | 2529 | HBOCWWB marriage assistance (Haryana) | 90-day work rule and Family ID only in **application_process**, attested document; 9,295 chars |
| XT09 | 733 | Handloom/powerloom loan waiver (AP) | **mixed** individual/group beneficiaries, nested OR, powerloom look-alike |
| XT10 | 2045 | Haryana Merit-cum-Means (minority) | income rule repeated in **benefits** (dedupe test), reservation decoy |

Real text = DB text with HTML tags stripped and whitespace collapsed. HTML entities (`&amp;`, `&quot;`...) were
**not** decoded; no `source_text` contains an entity, so either decoding choice matches. The checker re-reads
each row (read-only) and confirms the copy is exact.

## Conventions (also in `meta.conventions`)

* Units: rupees per year (monthly x 12; lakh = 1,00,000; crore = 1,00,00,000); acres (1 ha = 2.47105 acres,
  2 decimals, accept +/-0.01); completed years.
* The allowed state is expressed positively (`must not own > 2 ha` -> `land_size_acres lte 4.94`;
  `must not be X` -> `X is_false`). below -> lt, up to / not exceeding -> lte, at least / not less than -> gte.
* `applies_when` = the condition is only evaluated when the trigger (a vocabulary fact) holds. Triggers that are
  not vocabulary facts are put in `logic` instead (e.g. `ANY(turnover <= 40 lakh, has GST)`).
* `logic` uses only `all` / `any`; every mandatory condition appears exactly once; preference-only conditions
  are in `logic_omitted`.
* Fallback conditions (subjective / discretionary / procedural) have operator and value `null`.
* `acceptable_alternatives` lists other encodings a grader may accept, marked full or partial credit.
* `decoys` lists verbatim snippets that are NOT conditions (benefit amounts, preferences, process steps,
  contacts, clarifications such as "not excluded on that ground alone").
* Plain document checklists are not graded as conditions; a document is a condition only when the text makes it
  a requirement or adds a qualifier (recency, linkage, account type, issuer).

## Checker output

```
BENCHMARK CHECK
original GT read from: ...\stress_test\YojanaMitra_Extraction_Stress_Test_Deliverables.zip!EXTRACTION_GROUND_TRUTH.json
new: 27 schemes (10 real, 17 synthetic), 290 conditions (286 mandatory)
original: 30 schemes, 169 conditions | combined: 57 schemes, 459 conditions
categories (new): {'A': 58, 'B': 32, 'C': 27, 'D': 43, 'E': 40, 'F': 18, 'G': 46, 'H': 26}
sections (new): {'eligibility': 253, 'exclusions': 13, 'benefits': 4, 'description': 7, 'application_process': 11, 'documents_required': 2}
nature (new): {'objective': 269, 'procedural': 18, 'subjective': 3} | subject: {'applicant': 228, 'household': 35, 'other': 11, 'parent': 7, 'child': 7, 'spouse': 2}
dynamic: 158 | fallback: 20 | with applies_when: 12
long synthetic schemes (code, eligibility chars, first%, last%, #conds in 30-70%, #conds >=90%):
   ('XT19', 35141, 45.9, 99.8, 7, 5)
   ('XT20', 30184, 47.6, 99.7, 5, 4)
supplement: 30 schemes, 169 conditions, 21 disputes, 9 attribute_map entries
RESULT: PASS (0 errors, 0 warnings)
```

What it verifies: every `source_text` is verbatim in its section; real text equals the DB row; ids are unique; every
logic id exists, every mandatory condition is in `logic` exactly once and the rest are in `logic_omitted`;
attributes are vocabulary ids; enum values, `applies_when` and alternatives use valid options; operator/value
shapes are valid; `test_values.pass` satisfies and `test_values.fail` violates each condition; fallback rows are
consistent; decoys are verbatim; at least two synthetic eligibility texts exceed 26,000 characters with conditions
in the middle and at the end; synthetic conditions exist in `benefits` and `application_process`; the real-scheme
requirements (organisation, two > 8,000 chars, two with conditions outside eligibility) hold; minimum totals;
and for the supplement: full id coverage, logic coverage, test values consistent with the original values,
`attribute_map` covering every non-vocabulary original attribute, and each dispute's `original` matching the GT.

## Disputes raised on the original ground truth (no value was edited)

Major:
* **ST04-C04** `marital_status eq "single"`: not a vocabulary option -> `never_married`.
* **ST17-C04**, **ST29-C06** dynamic `gte 60`: the vocabulary has `exam_percentage` -> `exam_percentage gte 60`.
* **ST20-C02**, **ST26-C03** dynamic `lte 2` (hectares): -> `land_size_acres lte 4.94`.
* **ST21-C01** dynamic "unorganised sector worker" (and category A): -> `is_daily_wage_worker is_true`.
* **ST18-C01** `["widowed","divorced"]`: text says "divorced/separated" -> add `separated`.
* **ST28-C05** age 21-45: footnote 2 relaxes the SC/ST upper limit to 50; no condition captures it.
* **ST29-C03** age 18-30: item 17 raises the limit to 35 for benchmark disability (>= 40%); not captured.
* **ST30-C20** panchayat recommendation as a dynamic fact: should be fallback/procedural (like ST30-C11).

Minor: ST23-C01 (`eq graduate` rejects postgraduates), ST18-C02 (`num_children` ignores "dependent, below 18"),
ST30-C12 (enterprise location is not `residence_area`), ST04-C01 (currently enrolled -> also
`education_status pursuing`), ST29-C07 (`is_student` broader than "full-time regular degree course"),
ST29-C05 (ITI has no vocabulary level; engineering postgraduates excluded), ST16-C01 (one-word `source_text`).

Judgement (future obligations that arguably should be fallback): ST28-C14, ST29-C16, ST29-C17, ST30-C16.

`attribute_map`: residence_type -> residence_area, land_holding_acres -> land_size_acres, is_govt_employee ->
is_government_employee, owns_house -> none (has_pucca_house is narrower), aadhaar_bank_linked -> none
(has_bank_account loses the linkage); annual_income, annual_family_income, occupation and employment_status are
already vocabulary ids. `value_map` lowers state names and maps `single` -> `never_married`.
