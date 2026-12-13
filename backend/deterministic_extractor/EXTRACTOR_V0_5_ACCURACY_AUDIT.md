# v0.5.0 Accuracy Audit — Findings and Measurement Status

## Executive finding

**v0.5.0 is not a reliable complete eligibility extractor.** The 100% figure from its original benchmark is not a general accuracy estimate: the real-scheme portion checks only the first eligibility sentence from each of 50 schemes, and the synthetic cases exercise explicitly hand-authored pattern families. It does not measure all-condition recall or open-ended custom-attribute discovery.

The full output has a concrete data-integrity bug. In `runner.py`, the loop over mapped attributes assigns to `status`, overwriting the source sentence classification. Subsequent atoms from the same sentence then receive attribute-registry values such as `existing_standard` or `None` as `source_classification`. Re-running the source classifier on each output row found **34,557 of 109,343 rows (31.6%) with a mismatched source classification**. A comparison of each atom's `kind` against the atom-level deterministic kind rule found **887 mismatches**. These are implementation-consistency measurements, not human accuracy scores. The v0.5.0 output is preserved unchanged.

The answer to the central question is **no**: the evidence does not establish full discovery. Direct probes and real output rows demonstrate pattern gaps, overly broad mappings, broken atom labels, and lost condition qualifiers. The 13 custom proposals are not a credible count of all distinct scheme-specific concepts.

## Scope and limitations of this audit

A stratified, fixed-seed sample of **200 schemes** was selected (20 each across agriculture, artisan/vocational, business, education, employment/livelihood, financial assistance, healthcare/disability, housing, pension, and social welfare). Selection was not conditioned on extractor success. Source records and the sample manifest are in `audit_v0_5/sample_sources.json` and `audit_v0_5/sample_manifest.json`.

An automated exact comparison on these 200 selected records re-segmented all seven configured source fields from the original catalogue and compared every cleaned sentence and span to the saved `statement_audit`: **12,217 source statements compared, 0 text/span mismatches**. That validates preservation through the implemented normalizer/splitter for these records; it does not validate classification or meaning. In the sample, 7,867 statements came from `application_process`, illustrating how much non-eligibility text enters review.

**The requested full manual gold annotation of all conditions in those 200 schemes has not been completed.** Therefore this report does not claim that 200 schemes were manually verified, and it does not fabricate precision, recall, F1, custom-attribute accuracy, or a count of unresolved rows that are genuine conditions. Exact gold-set metrics remain **not measured**. Examples below are evidence-backed error cases found by inspecting original catalogue text alongside emitted records; they are not a substitute for that 200-scheme gold audit.

## Output and code findings

| Audit item | Finding |
|---|---|
| Full-catalogue execution | 4,411/4,411, zero processing failures; this only proves the batch completed. |
| Output rows | 109,343; unique condition IDs. |
| Source classification consistency | 34,557 mismatches against `classify_sentence(source_sentence, source_field)` (31.6%). |
| Kind-label consistency | 887 rows disagree with `classify_kind(condition_text, source_field, recomputed_source_status)`. |
| Nonempty source evidence | 109,343/109,343 rows have a nonempty `source_sentence`; this tests presence only, not whether the interpretation is correct. |
| Structural validator | 0 structural errors; validator does not validate semantic correctness. |
| Proposed custom attributes | 13 unique keys; not independently validated as complete or correctly deduplicated. |
| Unresolved records | 85,647 review rows; a row is an atom needing review, not necessarily one distinct real eligibility rule. |

### Concrete failures

1. **Classification state overwritten:** a Jan Dhan exception sentence is initially classified `exception`; the later `unless` atom in output is labeled `existing_standard`, with `kind: inclusion`. Across the output the same bug yields 34,557 classification mismatches and contributes to kind corruption.
2. **AND/OR splitting loses predicates:** Scheme 551 says “Scheduled Castes, Tribes, or Most Backward Classes”; output separates “Most Backward Classes” but loses the first condition's caste mapping, and `SC/ST/MBC` alternatives are not represented as distinct normalized categories.
3. **Land threshold sentence split at unit punctuation:** Scheme 339's “0.20 ha. land and Kokan region, while it is 0.40 ha. limit for rest of Maharashtra” is segmented into fragments. The first 0.20 ha threshold is not extracted; region-specific thresholds lose their operands and locations.
4. **Range split / value ambiguity:** Scheme 4195 says minimum 0.25 acres (0.1 ha) and maximum 10 acres (4 ha). The output emits a lower-bound atom with value 0.1 and a separate maximum atom with value 4.0, without consistently retaining both original units or a combined range. `condition_text` and the logic tree do not preserve a reliable single range.
5. **Overbroad standard mapping:** “Applicant cultivates agricultural land” maps primary `owns_agricultural_land`; cultivation is not ownership. “Applicant leases agricultural land” also picks ownership as an additional attribute.
6. **Loan-default mismatch:** “The beneficiary must not be the defaulter of any loan” maps to `prior_similar_scheme_loan`; default status is not previous receipt of a similar scheme loan.
7. **License mismatch:** a valid fishing license maps to `valid_driving_licence`.
8. **Generic certificate collapse:** different named credentials map to `x_certificate_holding`, including certificates with different authorities, purposes, and verification semantics.
9. **Omitted concepts:** cooperative membership, business ownership/operation, Udyam/DBT registration, irrigation access, animal counts, fishing-vessel registration, and professional experience often remain unmapped despite being explicit in source text.
10. **Non-eligibility contamination:** the unresolved output includes 42,554 atoms from `application_process`, 8,409 from `benefits`, and 16,212 from `description`, as well as 87 from `documents_required`. Some may state real gates, but many are instructions or benefits. The 85,647 count cannot be interpreted as 85,647 missing eligibility attributes.

More source-backed cases and proposed concepts are in `MISSED_CONDITIONS.json` and `PROPOSED_CUSTOM_ATTRIBUTES.json`.

## Metric status

| Requested metric | Result |
|---|---|
| Schemes selected for independent review | 200, stratified; fixed seed 20261202. |
| Schemes fully manually audited condition-by-condition | **Not completed**. |
| Original conditions in an independent gold set | Not measured. |
| Correct / partial / missed conditions | Not measured across the sample. |
| Condition precision / recall / F1 | Not measured. |
| Standard-attribute accuracy | Not measured. |
| Custom-attribute precision / recall | Not measured. |
| Genuinely distinct custom attributes required | Not measured; source-backed proposal candidates are listed separately. |
| Incorrect attribute merges | At least the concrete cases above; catalogue-wide count not measured. |
| Unresolved rows that are actual eligibility requirements | Not measured. |
| Logic reconstruction accuracy | Not measured against independent gold. Existing 18 logic tests are part of the original curated suite, not held out. |
| Evidence presence | 109,343/109,343 rows nonempty; semantic evidence accuracy not measured. |

## Recommended next work (not applied)

1. Keep v0.5.0 files immutable. Fix the variable shadowing in a separate experimental version before trusting condition labels or aggregate summaries.
2. Separate source sentence classification state from attribute registry state; compute condition kind from the stable source class.
3. Replace blind connector splitting with scope-aware clause parsing and retain the unsplit source clause as the canonical requirement. Do not split unit abbreviations such as `ha.`.
4. Keep ownership, cultivation, lease, tenancy, registration, membership, business ownership, operation and legal entity status as distinct semantic concepts.
5. Replace the generic certificate bucket with credential-specific attributes containing credential name, issuer, validity, and evidence type; keep proposals pending review.
6. Add phrase families for defaults/credit history, portal and statutory registration, asset counts, land suitability/irrigation, family caps, employment/social-security exclusions, and previous applications versus previous benefit receipt.
7. Treat application steps, benefits, documents, selection priorities, and post-approval obligations as distinct classes. Do not make `must` alone sufficient to establish applicant eligibility.
8. Build and publish the 200-scheme gold annotation with source spans and adjudicated condition IDs before calculating accuracy. Then evaluate a held-out set that was not used to tune v0.6.0.

No v0.6.0 implementation or regeneration was performed in this audit. Production code, database, and catalogue were not changed.
