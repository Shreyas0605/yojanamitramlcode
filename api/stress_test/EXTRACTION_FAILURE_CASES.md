# YojanaMitra AI Extraction — Confirmed Failure Cases

Every failure below was directly observed in the real LLM run (`stress_test/EXTRACTION_RESULTS.json` & `stress_test/REPEATABILITY_RESULTS.md`).

---

## 1. Critical Logic Inversion (`ST20-C02`: Double-Negative `negate=True` + `op="lte"`)
- **Source text**: *"Applicant must not own agricultural land exceeding 2 hectares."*
- **Expected**: `land_size_acres <= 4.94` (with `negate=False`).
- **Actual output (`ST20 R2`)**: `attribute="land_size_acres"`, `operator="lte"`, `value=4.94`, **`negate=True`**.
- **Impact**: Evaluates `NOT (land_size_acres <= 4.94)` → **`land_size_acres > 4.94`**. Small farmers (≤ 2 ha) are marked **INELIGIBLE**, and large landowners (> 2 ha) are marked **ELIGIBLE**!
- **Code cause**: `ymcore/extraction.py:481-519` (`make_validator`) only checks `rule == "must_not"` against `_NEGATIVE_OPS` (`neq`, `not_in`, `is_false`), not against `lte`/`lt`.

## 2. Silent Eligibility Bypass on `user_answerable=False` (`ST24 R2 & R3`)
- **Source text**: *"Applicant should have a satisfactory project proposal approved by the district committee"* (`R2`) and *"fulfil such additional conditions as may be prescribed by the competent authority"* (`R3`).
- **Actual output**: Both created `AttributeDefinition` rows in `ym_attribute_definition`, **but** were emitted with `user_answerable=false` (`ST24 QS=1` instead of `3`).
- **Impact**: In `ymcore/logic.py:309`, `if not req.get("user_answerable", True): return ReqOutcome(NA, [])`. `NA` is ignored by `evaluate_tree` `all(...)`, so answering `R1=True` marks the scheme **`ELIGIBLE`** without ever verifying `R2` or `R3`!

## 3. Input Truncation + Masked Completeness (`ST29`)
- **Source**: 21 ground-truth conditions after a ~21,600-character policy preamble.
- **Actual output**: `truncated_fields=['eligibility']`, `notes.complete=False`, **`EXT=4` (17 of 21 mandatory conditions missed!)**.
- **Masking bug**: `extraction.combine()` (`ymcore/extraction.py:874-877`) hardcodes `"reviewed": True, "complete": True`, ignoring `notes["complete"] == False`. Thus `evaluate_entry()` treats `ST29` as `decidable=True`, allowing it to become **`ELIGIBLE`** while missing 81% of its eligibility rules!

## 4. Cross-Domain Wrong Attribute Reuse (`ST09-C02`, `ST22-C03`)
- **`ST09-C02` (Marine Fishing)**: *"at least 3 years of active sea-fishing experience"* → mapped to **`x_years_agricultural_experience`**. The applicant is asked: *"How many years of prior agricultural experience do you have?"*
- **`ST22-C03` (Clean Fuel LPG)**: *"Household must NOT already have an LPG connection"* → mapped to **`x_has_active_domestic_electricity_connection`** (`negate=True`). The applicant is asked about **electricity**, not **LPG**!
- **Code cause**: `_relevant_dynamic()` (`ymcore/extraction.py:348-359`) injects existing `x_*` attributes into the prompt by token overlap, and the LLM reuses them across unrelated domains.

## 5. Dropped `OR` Branches (`ST15`)
- **Source**: *"either unemployed OR earning less than Rs. 1,50,000 annually"* and *"Diploma OR a recognised skill certificate"*.
- **Actual output**: `LOGIC: {"op": "all", "items": ["R1", "R2", {"op": "any", "items": ["R3"]}, "R4", "R5"]}`. `R3` dropped `is_unemployed`; `R4` dropped `recognised skill certificate`.

## 6. Loss of State Specificity (`ST01-C01`, `ST28-C03`)
- **`ST01-C01`**: *"permanent resident (domicile) of Karnataka"* → mapped to `is_domicile_of_state == True`, dropping `"Karnataka"`. Any state's domicile passes.
- **`ST28-C03`**: *"residing in rural areas of Karnataka"* → extracted `is_citizen` and `is_rural`, **dropped `state == karnataka`**.

## 7. Subjective/Ambiguous Conditions Turned Into Self-Assessed Booleans (`ST23`, `ST24`, `ST25`, `ST28`, `ST30`)
- Conditions like *"genuine commitment to rural development"*, *"indigent circumstances"*, and *"viable business plan approved by BDO"* were turned into self-reported `bool` dynamic attributes instead of `needs_review=True` / `x_cond_*` fallback.

## 8. Loss of Document Recency & Aadhaar-Linkage (`ST11-C01`, `ST12-C03`, `ST14-C03`, `ST30-C09`)
- *"income certificate issued within the last six months"* → `has_income_certificate` (loses 6-month recency).
- *"bank account linked to Aadhaar"* / *"active current bank account"* → `has_bank_account` (loses Aadhaar-linkage & account type).

## 9. Non-Determinism & Schema-Validation Failure in Repeatability (`ST28` Run 3/3)
- `ST28` succeeded in Main Run (22 reqs via `nvidia_alt` fallback after 270s) and Repeatability Runs 1 & 2 (23 reqs), but **failed completely (`status='failed'`, `reqs=0`)** in Repeatability Run 3 after 6 LLM retries failed `applies_when` & `logic` Pydantic validation.
- Attribute consistency across 3 runs was **6/10 (60%)** (`ST05`, `ST06`, `ST26`, `ST28` drifted).
