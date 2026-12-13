# Scheme Pipeline Guide

How a newly sourced government scheme moves from source text to an executable, validated
eligibility model in YojanaMitra.

The first-250 catalogue selection is the fixed regression scope. Nothing in this guide
permits changing that selection or its ordering.

## 1. Pipeline stages

```
source document
  → source acquisition / versioning
  → section + sentence extraction        (stable SourceStatement ids)
  → statement classification             (eligibility vs everything else)
  → requirement extraction               (atomic conditions)
  → semantic attribute resolution        (meaning, scope, type, units, polarity)
  → evidence association                 (exact-first, ambiguity-aware)
  → logic generation                     (all/any/conditional/relaxation)
  → questionnaire mapping                (collectable questions)
  → engine evaluation                    (MET / NOT_MET / UNKNOWN)
  → 8-layer validation + confidence      (publish gate + review queue)
  → final artifacts
```

The reusable implementation lives in `scripts/scope250/pipeline_hardening.py`. The first-250
scope additionally uses `scripts/scope250/build_validation.py`,
`scripts/scope250/repairs.py` (explicit, source-linked overrides) and
`scripts/scope250/final_logic_review.py`.

## 2. Source statements

`extract_statements(scheme_id, catalogue_record)` splits every section into sentences and
produces a `SourceStatement` record:

| field | meaning |
|---|---|
| `statement_id` | stable id (`S<scheme>-<section>-<index>`) |
| `section` / `index` | location in the source |
| `text` | exact source wording |
| `normalized` | whitespace/punctuation-normalised text for matching |
| `classification` | classifier output (see §3) |
| `classification_reason` | why that category was chosen |
| `cues` | matched cue families |
| `compound` | detected compound components (exception, OR, AND, condition, numeric, negation) |

Every statement is retained, even when it is not eligibility. Non-eligibility statements are
classified, not dropped.

## 3. Statement classifier

Categories: `eligibility`, `eligibility_exclusion`, `conditional_eligibility`, `relaxation`,
`document_requirement`, `application_procedure`, `benefit_description`,
`benefit_restriction`, `allocation_rule`, `administrative_rule`, `advisory_information`,
`ambiguous`.

Precedence (high → low):
1. Allocation / administrative / lifecycle-benefit / claim-restriction cues.
2. Sentence-initial application actions ("Approach the bank…", "Visit…").
3. Benefit-amount wording ("fixed pension ranging from…").
4. Explicit exclusion wording.
5. Relaxation/exception wording.
6. Strong eligibility predicates (must/should/eligible/age/income/threshold comparisons).
7. Document / procedure / benefit wording without an eligibility predicate.
8. Advisory.

Section context is a *location* hint, not a classification. Many eligibility sentences live in
an "application process" section; content decides.

A compound sentence such as
"Applicants must be below 35, except SC/ST who may be up to 40."
is flagged `exception_or_relaxation` and classified as relaxation/conditional — it is never
flattened into one unconditional age threshold.

## 4. Semantic attribute resolution

`check_semantics(requirement)` returns `compatible`, `review`, `incompatible` or `unregistered`,
with findings:

- `entity_identity_mismatch` — the attribute names an external resource (portal, exam,
  fellowship, department, scheme) that the requirement does not mention. This is the class of
  defect that mapped PMKVY to a Tagore fellowship, NMMS to NIKSHAY, etc.
- `threshold_in_boolean_name` — a boolean attribute encodes a numeric threshold.
- `threshold_not_in_evidence` — an implemented numeric threshold is absent from the quoted
  evidence and is not recorded as a relaxation/conversion.
- `monthly_annual_unit_mismatch` / `duration_unit_mismatch` — unit/period disagreement.
- `scope_mismatch` — description-level parent/household/spouse income mapped to an
  applicant-personal attribute.
- `type_operator_incompatible` — operator/value cannot apply to the attribute type.
- `exclusion_framed_evidence` — an exclusion-phrased sentence supports a positive inclusion
  (review pointer, not automatically fatal).
- `relaxation_not_modelled` — evidence states a relaxation but the rule is a flat threshold.

Fuzzy similarity is never sufficient for reuse. A proposal (`propose_attribute`) is generated
when a dedicated attribute is needed, but automatic registration is not performed. New
attributes pass through the controlled registry (`scripts/scope250/custom_registry.py
--register`, which validates type/operator compatibility and creates a DB backup).

`dedupe_attributes(used)` reports near-identical attribute definitions (same type, Jaccard ≥ 0.9)
so new schemes do not add redundant attributes.

## 5. Evidence association

`associate_evidence(record, evidence)`:

1. Prefer exact substring matches.
2. On exact matches, still flag ambiguity when a fragment occurs in several statements.
3. Otherwise use fuzzy overlap, but mark `ambiguous` when the score is weak (< 0.9) or the top
   two candidates are within 0.02.
4. If no sentence reaches the threshold, fall back to section-level coverage; otherwise return
   `none` (never a silent guess).

Each requirement's chosen statement id, method, score and ambiguity flag are recorded. Evidence
correctness is validated independently of engine correctness — a passing eligibility test does
not prove the evidence is right.

## 6. Logic generation

- AND/OR/nested groups come from the source, not from list shape.
- Relaxations are conditional alternative pathways (base limit OR relaxed limit with
  `applies_when`), never additive unless the source says so.
- Exclusions keep `kind=exclusion` and/or `negate=true`; polarity is derived from the source.
- Unit conversions (monthly → annual) must carry a `conversion` record with source value/unit,
  target value/unit and factor. The validator accepts documented conversions and rejects
  undocumented ones.
- Missing applicant facts propagate as UNKNOWN and are never coerced into a pass/fail.

## 7. Validation layers

`analyze_scheme` runs eight layers; each returns `pass` / `warn` / `fail` with findings:

| Layer | Checks | Hard failure |
|---|---|---|
| 1 source_integrity | statements exist, sections present, eligibility statements represented | no source statements |
| 2 requirement_integrity | classification leakage, polarity framing, duplicate verbatim conditions, evidence presence | missing evidence |
| 3 attribute_integrity | semantic compatibility, registration, type/operator, units, scope, duplicate definitions | incompatible / unregistered / uncollectable |
| 4 logic_integrity | mandatory requirements in tree, contradictions, relaxation conditionality | mandatory missing / empty tree |
| 5 evidence_integrity | exact/fuzzy/section association, ambiguity, statement id | evidence not found (non-verbatim) |
| 6 questionnaire_integrity | question exists, enum options, conditional attributes, duplicate questions | uncollectable / missing question |
| 7 engine_integrity | validation cases, conflicts, attribute errors | engine failure |
| 8 artifact_integrity | eligibility + procedural = traceability total, order | accounting/order mismatch |

Hard failures fail structural validation. Warnings remain unresolved review items.

## 8. Confidence and review queue

Confidence is a weighted sum of measurable signals: exact evidence, semantic compatibility,
logic validity, engine pass, attribute registration, source completeness. Labels: `high`
(≥ 0.9), `medium` (≥ 0.7), `low`, or `blocked` when any layer fails.

Statement-level review findings carry a stable source statement id, exact text, and source
section/index. Rule-level and scheme-level findings are explicitly identified and do not
invent source references. The reference-integrity validator checks that each supplied id
exists in the inventory and that attached text matches exactly.

## 9. Exception dispositions and corrections

`EXCEPTION_RESOLUTION_250.json` preserves every original exception (87) plus any new ones and
assigns one disposition: `resolved_by_repair`, `resolved_represented`,
`resolved_as_non_eligibility`, `resolved_derived_threshold`, `review_required`,
`documented_lifecycle`, or `blocked`. Entries are never silently dropped.

Reviewed corrections are incorporated as explicit, source-linked overrides in
`scripts/scope250/repairs.py` with a reason and status. Overrides are allowed only when the
source genuinely requires a unique interpretation. General defects must be fixed in the
mechanisms above, not by adding another per-scheme patch. The system does not "learn" an
attribute mapping merely because an old repair used it.

## 10. Processing a new scheme

1. Acquire and version the source; store the exact text by section.
2. Run extraction; build the SourceStatement inventory. Confirm every section is non-empty.
3. Run the classifier; review any `ambiguous` statements and any eligibility statement the
   source inventory says is unrepresented.
4. Run semantic resolution. For every `incompatible` finding, either correct the mapping or
   add a dedicated attribute through the registry workflow. Do not reuse a vaguely similar
   attribute.
5. Associate evidence. Resolve `evidence_not_found` and `evidence_ambiguous` before publication.
6. Generate logic. Add relaxations/conversions as explicit metadata.
7. Run the 8 layers. Only `fail` findings block. Route `warn` findings to review.
8. Attach confidence and review queue to the final artifact.
9. Run the regression suites.

## 11. Commands

```bash
# rebuild the first-250 models and engine validation
python -X utf8 scripts/scope250/build_validation.py

# register any new attribute definitions (idempotent, backs up the DB)
python -X utf8 scripts/scope250/custom_registry.py --register

# audits
cd scripts/scope250
python -X utf8 semantic_audit.py
python -X utf8 specificity.py
python -X utf8 lifecycle.py
python -X utf8 exceptions.py
python -X utf8 report.py
python -X utf8 verify.py

# pipeline hardening + exceptions + reports
python -X utf8 scripts/scope250/pipeline_hardening.py

# final artifact
python -X utf8 scripts/scope250/final_logic_review.py

# tests
python -X utf8 -m pytest tests/ -q
```

## 12. Publication gate

A scheme is structurally valid only when no layer reports `fail`. That status alone is not
semantic approval. A scheme is semantically verified/publishable only when it is structurally
valid, has `high` confidence, has no unresolved review-queue entries, and all source-reference
integrity checks pass. Medium/low-confidence and review-required schemes must remain labelled
`review_required`; they must not be promoted as verified. Blocking conditions include
unregistered/incompatible attributes, missing evidence, mandatory requirements missing from
the tree, engine failure, invalid source references, or artifact accounting mismatch.
