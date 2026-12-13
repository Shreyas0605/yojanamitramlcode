# Unresolved Record Analysis — v0.5.0

## What 85,647 means

`unresolved_conditions.json` contains **85,647 condition atoms marked for review**, not 85,647 confirmed missing eligibility rules. The extractor adds rows when classification is ambiguous, mapping is absent, logic needs review, or a proposal is pending. It often appends “attribute value/operator not resolved” whenever a row is unresolved, even if a numeric value is not applicable. The count mixes genuine gates, text requiring human review, and non-eligibility content.

### Field distribution of unresolved atoms

| Source field | Rows | Interpretation caution |
|---|---:|---|
| eligibility | 26,411 | Contains real gates, but also headers, allocation notes and fragments. |
| exclusions | 3,384 | More likely to represent restrictions, but includes malformed or split clauses. |
| application_process | 36,698 | Large procedural contamination; “must visit/submit” is not automatically eligibility. |
| description | 12,242 | Includes purpose, context, and some real eligibility facts. |
| benefits | 6,839 | Mostly benefits or delivery conditions; requires case-by-case review. |
| documents_required | 73 | Evidence requirements may be relevant but are not always applicant attributes. |

The field totals above are counts in the unresolved file and sum to 85,647. The main report's per-condition output totals differ because extracted conditions include both resolved and unresolved atoms.

## Reason counts (overlapping reasons)

| Reason string | Rows |
|---|---:|
| no safe mapping; value/operator unresolved | 60,509 |
| value/operator unresolved | 15,758 |
| no safe mapping | 3,575 |
| uncertain logic; value/operator unresolved | 1,468 |
| generic deterministic review | 1,272 |
| no safe mapping; uncertain logic; value/operator unresolved | 1,245 |
| custom proposal pending; value/operator unresolved | 757 |
| Other overlapping combinations | 1,063 |

Reasons are multi-label and are not mutually exclusive categories. A missing numeric operator is not necessarily an error for a categorical condition.

## Measured vs unknown

- **Measured:** 29,795 unresolved atoms come from the eligibility and exclusions fields (26,411 + 3,384). This is a source-field count, not a count of valid rules.
- **Unknown:** how many unresolved atoms are true eligibility conditions, non-eligibility text, duplicates, or segmentation artifacts. That requires independent manual labels. No defensible catalogue-wide number can be inferred from the unresolved reason strings.
- **Evidence of false positives:** procedure text such as instructions to visit a bank/office or submit a form can be classified as `eligibility_condition_candidate` because of generic “applicant/must” cues. Several unresolved rows also contain headings such as “Eligibility”, “Note 1”, and “Beneficiary allocation”.
- **Evidence of missed specific requirements:** actual source conditions such as DBT/Udyam registration, cooperative membership, own-animal minimums, irrigation access, boat registration, and prior-default restrictions are often unmapped or mapped to unrelated generic attributes.

## Classification corruption

The unresolved file is additionally affected by `runner.py` variable shadowing: for split sentences, a registry `status` overwrites the sentence classification. The resulting `source_classification` values include `None` and `existing_standard`. This was confirmed in 34,557 output condition rows by recomputing the source sentence classifier. Do not use the v0.5.0 classification fields as trusted labels.

## Required next measurement

Use the stratified 200-scheme sample in `audit_v0_5/sample_sources.json`. Annotate each relevant original source clause independently, then adjudicate whether it is eligibility, exclusion, exception, priority, documentary evidence, post-approval, or non-eligibility content. Only after this annotation can unresolved true-rule counts and precision/recall be reported. The current audit does not claim that manual annotation is complete.
