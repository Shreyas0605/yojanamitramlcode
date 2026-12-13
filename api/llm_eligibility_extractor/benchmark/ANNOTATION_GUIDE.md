# Gold annotation guide: YojanaMitra eligibility benchmark

You are an **independent annotator**. Read each scheme packet (`packets/<id>.md`) and write the gold
answer to `gold/<id>.json`.

* Annotate from the scheme text alone.
* Do **not** open `lee/`, `output/` or any extractor code or results.
* Do not use any automated extraction tool.

## 1. Classify every statement

Give every S-id exactly one label:

| Label | Use for |
|---|---|
| `eligibility_condition` | who qualifies (inclusion requirements) |
| `exclusion` | who is disqualified |
| `exception` | relaxations, exemptions, alternative pathways that modify another condition |
| `priority` | preference or priority in selection; not a requirement |
| `document` | documents to submit |
| `application_instruction` | how and where to apply, steps, deadlines |
| `benefit` | what the scheme gives |
| `post_approval_obligation` | duties after selection |
| `description` | background, purpose, general information |
| `ambiguous` | might contain eligibility, but the meaning cannot be determined safely |
| `irrelevant` | headings, fragments, noise |

If a statement holds a condition and also something else, label it by its condition role. Duplicates
(marked "duplicate of") still get a label.

## 2. Atomic conditions

One entry per independently checkable requirement. Example: "a woman aged 21 to 45" gives three entries:
gender = female, age ≥ 21, and age ≤ 45. You may use `between` for an age range instead.

| Field | Meaning |
|---|---|
| `id` | `G1`, `G2`, … |
| `type` | `inclusion` \| `exclusion` \| `exception` \| `priority` |
| `statement_ids` | the S-ids it comes from |
| `evidence_quote` | an EXACT, shortest-sufficient substring of one cited statement's text |
| `concept` | plain-English meaning, e.g. "annual family income from all sources" |
| `attribute_key` | a key from `registry_standard.md` **only if it is exactly the same concept**; otherwise `custom:<snake_case_key>` |
| `operator` | `equals`, `not_equals`, `in`, `not_in`, `greater_than`, `greater_than_or_equal`, `less_than`, `less_than_or_equal`, `between`, `is_true`, `is_false`, `exists` |
| `value` | a number, string, list or `null`. Money is a plain number in rupees (2 lakh → 200000). `between` takes `[low, high]`, inclusive. Enumerations use the registry's values where they exist. |
| `unit` | `years`, `INR_per_year`, `INR_per_month`, `INR`, `acres`, `hectares`, `percent`, `months`, `days`, `count`, or `null` |
| `negated` | `true` only if the statement itself negates the property (rarely needed; prefer exclusion or `is_false`) |
| `applies_to` | `applicant` \| `household` \| `parent` \| `spouse` \| `child` \| `organisation` \| `other_person` |
| `ambiguous` | `null`, or a short note when the wording leaves the meaning unclear (the value stays as written; never guess) |

**Conventions:**
* An **exclusion** ("Government employees are not eligible") describes the disqualifying property:
  `type: exclusion`, `attribute_key: is_government_employee`, `operator: is_true`. Writing it as an inclusion
  with `is_false` is also accepted.
* A **missing threshold** ("income as per norms") is `ambiguous`, with `value: null`.
* **Do not invent requirements.** Benefits, documents and application steps are NOT conditions. A document
  is a condition only when the text makes holding it a requirement ("must possess a disability
  certificate").
* **Conditions about another person** ("father must be a farmer") use `applies_to: parent` and a fitting
  key, often custom.

## 3. Logic tree

`logic` combines the inclusion, exclusion and exception conditions; priorities are not part of it. Allowed
nodes:
* `{"op": "AND", "items": [...]}`
* `{"op": "OR", "items": [...]}`
* `{"op": "NOT", "items": [one item]}`
* a condition id

Rules:
* Exclusions appear under `NOT`, unless you wrote them as `is_false` inclusions.
* "X unless Y" and "X; relaxed for Y" are encoded by meaning, e.g. `OR(X, Y)` or
  `OR(AND(base_age), AND(category, relaxed_age))`.
* Conditions that only apply in some cases ("if a farmer, land ≤ 2 acres") become `OR(NOT(farmer), land ≤ 2)`.

## 4. Custom attributes

For every `custom:` key used, add one entry to `custom_attributes`:
`{"key", "definition", "data_type": "boolean|integer|number|enum|text", "unit", "values"}`.

One coherent concept per key. Never merge concepts that differ, such as land ownership and land
cultivation, licence types, membership and membership duration, previous application and previous
receipt.

## 5. File format

```json
{"scheme_id": 123, "annotator": "annotator-A",
 "statements": {"S1": "description", "S2": "eligibility_condition"},
 "conditions": [{"id": "G1", "type": "inclusion", "statement_ids": ["S2"], "evidence_quote": "...", "concept": "...",
                 "attribute_key": "age", "operator": "greater_than_or_equal", "value": 18, "unit": "years",
                 "negated": false, "applies_to": "applicant", "ambiguous": null}],
 "logic": {"op": "AND", "items": ["G1"]},
 "custom_attributes": [],
 "notes": ""}
```

Check each file with `python -c "import json;json.load(open('gold/<id>.json',encoding='utf-8'))"`.
