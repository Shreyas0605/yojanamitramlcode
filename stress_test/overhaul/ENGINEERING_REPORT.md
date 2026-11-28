# YojanaMitra — AI Extraction Accuracy & Eligibility Reliability Overhaul

Engineering report for the `extraction-overhaul` branch (local; not pushed, not deployed).
Baseline: tag `baseline-pre-overhaul` (= `ea080a3`). Extraction version `ym-req-v2` → `ym-req-v3`.

Every number below is reproducible from files in `stress_test/overhaul/` (commands in §9). Nothing was
adjusted by hand: the original stress-test deliverables were never modified, the original ground truth is
used unchanged as the immutable baseline, and the same scorer version grades the old and the new runs.

<!-- SECTIONS 9-12 ARE FILLED FROM THE FINAL RUNS -->

---

## 1. Initial architecture assessment

The `ym-req-v2` extractor made **one** LLM call per scheme over a **truncated** text and trusted the
result once its JSON validated:

| Area | v2 behaviour | Consequence |
|---|---|---|
| Source text | Hard per-field limits (`description` 8,000, `eligibility` 20,000, `application_process` 2,500, `benefits` 2,000 chars). Only description/eligibility/exclusions counted as "critical". | **1,757 of 4,235 production schemes (41%) were silently truncated**, 1,688 of them in `application_process`; ST29 lost 17 of 21 conditions. |
| Requirement count | Prompt rule "at most 15 requirements"; a cut-off JSON triggered "write fewer requirements". | Silent caps (19 production sets hit 15+). |
| Completeness | `combine()` hard-coded `reviewed: True, complete: True`. | **864 production sets with `notes.complete=False` were treated as complete.** |
| Unanswerable conditions | `evaluate_requirement` returned NA for `user_answerable=false`; NA is neutral in ALL. | **136 production schemes** could become ELIGIBLE without checking a mandatory condition (ST24). |
| Negation | `must_not` allowed with numeric operators. | 45 production sets at risk of inverted limits (ST20). |
| Custom attributes | Existing attributes injected by word overlap; new ones merged at label-Jaccard ≥ 0.8. | Cross-domain reuse: sea-fishing → "agricultural experience", LPG → "electricity" (ST09/ST22). 4,594 dynamic definitions in production. |
| Verification | Verbatim quote check only. | Wrong meaning with a correct quote passed (lost state, lost qualifiers, dropped OR branches). |
| Failure fallback | After two failed extractions a scheme was decided from summary data. | A failed analysis could produce ELIGIBLE. |
| Provider chain | Gemini → NVIDIA → NVIDIA-alt; no Claude tier; coarse error handling. | Gemini key revoked: effectively NVIDIA only. |
| Shreyas' readiness add-on (`ea080a3`) | `/api/readiness/re-evaluate` asked Gemini for a verdict from `eligibility[:400]`; fallback "ELIGIBLE unless an answer is *no*". `pipeline._clarification_verdicts` would override the engine (inert only because of a table-name typo). | AI-only ELIGIBLE verdicts shown to users; the dashboard also simulated `new_status: "ELIGIBLE"`. |

(Production counts were measured read-only on `instance/yojanamitra.db`.)

## 2. Original stress-test baseline

Deliverables studied in full: `EXTRACTION_STRESS_TEST_REPORT.md`, `EXTRACTION_FAILURE_CASES.md`,
`EXTRACTION_GROUND_TRUTH.json` (30 schemes, 169 conditions), `EXTRACTION_RESULTS.json`,
`EXTRACTION_METRICS.json` (all inside the zip; copies used read-only from `stress_test/overhaul/inputs/`).
`REPEATABILITY_RESULTS.json` was never committed, so the repeatability figures cannot be recomputed.

**Report-vs-JSON reconciliation.** The raw results contain **146** requirements. `generate_reports.py`
computed `total_ext = 146` for the JSON metrics (precision 123/146 = 84.25%) but its Markdown table has a
hard-coded literal "123 / 149" (82.6%). Same numerator, stale denominator.

**The manual classification itself was off by three.** Recomputed condition by condition with the
behavioural scorer (`extraction_scorer.py`, §7):

* ST29-C20 ("valid domicile certificate") was never extracted — the original lists "ST29-C03..C19, C20" but
  counts 17 (C03–C20 is 18);
* ST28-C04 (Aadhaar linkage lost) and ST28-C10 (the FPO alternative lost — an FPO member is rejected) were not
  flagged.

**Authoritative baseline (same scorer as every later run):**

| Metric | Original report | Recomputed |
|---|---|---|
| Mandatory recall | 72.6% (122/168) | **70.8% (119/168)** |
| Conditions correct (all) | 123/169 | **120/169** (incl. 1 document-list item) |
| Logic correctness (per scheme) | 83.3% | **53.3% (16/30)** with independent logic trees |
| Logic — structural only | — | 100% (failures were recall/semantics, not tree shape) |
| Negative conditions | — | 77.8% (21/27) |
| Custom attributes | 82.4% (Cat B only) | 64.7% (all custom conditions) |
| Subjective handled safely | — | 0% (0/11) |
| Evidence traceability | 100% | 100% (146/146) |
| Incomplete marked complete | ST29 | ST29 |

Logic trees for the original schemes come from an independently written supplement
(`benchmark/ORIGINAL_GT_SUPPLEMENT.json`) — the original only labels OR membership per condition, which is
ambiguous (ST15 has two separate OR groups). No original expected value was changed; 21 disputes raised by
the independent author are listed, not applied (§11).

## 3. Root-cause analysis

| Failure | Root cause (code) | Fix |
|---|---|---|
| ST20-C02 inverted limit | `make_validator` rejected `must_not` only with `neq/not_in/is_false`; `must_not` + `lte` was accepted. | Negation is now structurally impossible: `must_not` only with positive operators (hard rule); numeric limits must state the allowed range. A deterministic direction guard reads the comparison words around the number ("not exceeding", "below", "at least", clause negation, exclusion context) and rejects contradictions. |
| ST24 NA bypass | `logic.evaluate_requirement` returned NA for `user_answerable=false`. | Removed. Unanswerable/subjective conditions are UNKNOWN and asked verbatim; only `applies_when` can make a requirement NA. |
| ST29 truncation | `FIELD_LIMITS` slicing in `scheme_sections`. | No limits. Full text is segmented into numbered units; a lossless-segmentation invariant marks the set incomplete if any character is lost; long schemes are chunked by whole units. |
| combine() masking | Hard-coded `complete: True`. | `complete` comes from the extraction (status `ok` + accounting + verification). Only complete sets can decide; pending/failed/incomplete sets are evaluated on summary data only and can never be ELIGIBLE. |
| ST09/ST22 wrong reuse | Fuzzy injection + Jaccard merge. | Reuse guard: a reused attribute's salient label words must all appear in the condition; definitions merge only on identical salient words and numbers. Independent verification also checks the fact named by the question. |
| ST15 dropped OR | Single pass, no coverage check. | Unit accounting (every candidate unit needs a status; "requirement" units must be cited), plus an independent verifier that lists missing conditions with their relation ("or" + the requirement they are an alternative to). |
| ST01/ST28 lost state | No geographic check. | Geography guard (residence condition naming a state must constrain `state`), deterministic repair, a scheme-level rule for state-government schemes, and a subject/time check so the father's domicile at enrolment is never the applicant's residence. |
| ST11/12/14/30 qualifiers | Generic `has_*` flags accepted. | Qualifier guard (recency, validity, Aadhaar linkage, account type); new standard attribute `aadhaar_bank_linked`. |
| ST23–30 subjective | Turned into reusable self-assessed attributes. | `nature: subjective/procedural` → asked verbatim (`__condition__`); a subjective-wording guard converts any attribute that slips through. |
| ST28 non-determinism / schema failures | Strict schema, retries burned on shape errors; one bad requirement failed the scheme. | Tolerant normalisers (applies_when shapes, `new_attribute` as string), truncation-aware retries with a larger budget, and **salvage**: only the offending requirements are settled. |

Failures found by this work beyond the original report (each now has a regression test):
the hectare→acre rounding that rejected exactly-2-ha owners; course level lost ("currently enrolled in a
Postgraduate course" → any student); exception clauses written as negated alternatives (a **false ELIGIBLE**
for every non-casualty applicant in XT24); helper "definition" requirements appended to the logic as
conditions for everyone (XT18/XT26); HTML entities making correct quotes untraceable (real catalogue text);
preferences extracted as mandatory; documents listed among eligibility conditions; the verifier/coverage
interaction that let one condition fall between two checks; readiness verdicts bypassing the engine;
beneficiary groups stated only in the description ("for marine fishers in the coastal districts of Odisha");
generic `applies_as_organisation` swallowing an organisation's qualifications ("NGO engaged in ST welfare");
future undertakings ("will agree to sign an MoU") stored as reusable facts; condition sentences labelled
"process" in the application steps ("only if you have a family ID can you register"); a contradictory
organisation question when the extraction already decided who may apply; label negation checks that read
"non-governmental" or "without passing grants" as negations.

## 4. New architecture and implementation decisions

```
scheme text ──► segment (lossless, numbered units S1..Sn, candidate flags, whole-unit chunks)
   │
   ├─► EXTRACT (LLM) ── hard validation in the retry loop (schema, catalogue attributes, operator/value
   │                    types, negation rule, unit ids, a status for every candidate unit)
   │                    └─ persistent hard breach → SALVAGE (settle only the offending requirements)
   ├─► GUARDS (deterministic) direction/strictness · geography · qualifiers · subjective · reuse ·
   │                    exceptions · education level · preferences · orphans · evidence location
   │                    └─ problems → one CORRECTION round
   ├─► VERIFY (independent LLM pass) reads every requirement back in plain language
   │                    ("PASSES when land ≤ 4.9421 acres; question: …") against the units;
   │                    findings / missing conditions / logic → up to two REPAIR rounds
   └─► SETTLE  still-disputed requirement → verbatim question (safe);
               verified missing condition → verbatim question placed AND/OR as reported;
               uncited condition unit → verbatim question (alternatives → incomplete);
               exception not attached / logic disputed / text unaccounted → INCOMPLETE (never decisive);
               deterministic repairs: geography, exact unit conversion, preferences optional,
               required documents as acquirable requirements, definition carriers removed
```

Decisions:

* **A verbatim condition question is the universal safe fallback.** It quotes the scheme's own words, so it
  cannot distort meaning; exclusion clauses are asked as "Does this apply to you?" (Yes = excluded).
* **Incomplete ≠ failed ≠ ok.** Status `incomplete` keeps the analysis (shown as "needs review") but it can
  never decide; the batch job retries it.
* **Required documents gate eligibility** when they map to a profile fact and carry no condition
  ("caste certificate (if SC/ST)" stays a checklist item). They are marked acquirable ("obtain this").
* **The engine is the single source of truth.** Readiness answers are stored but no AI verdict overrides the
  engine in either direction; the re-evaluate endpoint reports the engine's verdict.

## 5. Files and modules changed

New: `ymcore/segment.py` (lossless segmentation, chunking), `ymcore/guards.py` (deterministic semantic
guards), `tests/test_extraction_v3.py` (regression tests for every failure class), `stress_test/overhaul/*`
(scorer, benchmark runner, end-to-end simulator, aggregator, production-copy check, independent benchmark,
preserved inputs and runs).

Changed: `ymcore/extraction.py` (multi-pass pipeline, schema v3, settle, salvage, repairs, queue/batch
statuses), `ymcore/llm.py` (provider chain, Claude tier, error classes, backoff, truncation handling,
provenance), `ymcore/logic.py` (no NA bypass), `ymcore/pipeline.py` (only complete sets decide; verbatim
condition keys; no readiness override), `ymcore/questionnaire.py` (verbatim and exclusion wording),
`ymcore/attributes.py` (`aadhaar_bank_linked`; exclusion-form condition ids), `ymcore/store.py`
(derivations for `aadhaar_bank_linked`), `ymcore/models.py` (status comment), `app.py` (re-evaluate reports
the engine verdict; no key characters printed), `static/js/ym-core.js`, `static/dashboard.html`,
`static/all_schemes.html` (review-required labels, engine verdicts, cache version),
`scripts/build_requirement_sets.py` (incomplete retries, dry run), `tests/test_ymcore.py` (tests that
asserted the old unsafe behaviour now assert the safe one).

## 6. Database migrations

None required. `ym_scheme_requirements.status` (`String(16)`) stores the new value `incomplete`; the new
provenance, unit statuses and verification records live in the existing `notes_json`. The new standard
attribute is code-defined (no table change). Existing `ym-req-v2` rows are kept untouched; because the
extraction version is part of the text hash they simply stop matching (see §13).

## 7. New validation mechanisms

Inside the extractor: hard schema/semantic validation; deterministic guards (direction & strictness with
clause negation and exclusion context, negation rule, geography incl. other-person/time detection,
qualifiers, subjective wording, future undertakings, reuse, exceptions, education level, organisation
qualifiers, negative labels, preferences, orphan and over-applied requirements, condition wording in units
labelled process/background, evidence relocation); lossless-segmentation invariant; unit accounting; independent
verification with repair; settle rules; salvage; definition-carrier removal; exact hectare conversion.

Evaluation harness (independent of the extractor's own checks):
`extraction_scorer.py` — behavioural, not string matching: each ground-truth condition becomes PASS/FAIL
worlds at the exact boundary ("below 2,50,000" ⇒ pass 2,49,999 / fail 2,50,000) and every candidate
requirement is evaluated with the production logic engine; custom attributes are checked for the fact they
name; logic is simulated per persona (conditional rules) both end-to-end and structurally.
`run_e2e.py` — simulated applicants through the real pipeline (store, derivations, questionnaire loop) for 8
profile types; the applicant answers from its scenario truth, never from the encoding.

## 8. Provider/model usage

Chain (`YM_LLM_ORDER`, default `nvidia,gemini,anthropic,nvidia_alt`): NVIDIA NIM
`nvidia/nemotron-3.5-super-vl-120b-a12b` → Gemini (configured key is revoked: auth error opens its circuit
for an hour) → **Claude API `claude-opus-5-5`** via the official `anthropic` SDK (2.14.0) with
`output_config.effort=high` and server-side refusal fallback — **dormant: no Anthropic credential exists in
this environment** (`ANTHROPIC_API_KEY`/`ANTHROPIC_AUTH_TOKEN` unset, no `ant` profile) → NVIDIA
`nemotron-3-ultra-550b-a55b`. A `GROQ_API_KEY` exists in the shell environment; it was deliberately **not**
used (not part of the brief's chain; unclear ownership; would send data to a new third party).

Per call: classified errors (auth, rate limit, timeout, server, connection, bad request, refusal, empty,
truncated), exponential backoff with jitter for transient errors, a larger token budget after truncation,
validation feedback retries, circuit breaker, and provenance (`provider`, `model`, `attempts`, `latency`,
`errors`) stored per stage in `notes_json.provenance`. Verification can use its own order
(`YM_VERIFY_ORDER`).

---

## 13. Deployment instructions (for review — nothing was deployed)

1. Review and merge `extraction-overhaul` (local branch; push when approved).
2. `pip install -r requirements.txt` (adds `anthropic`). Optional: set `ANTHROPIC_API_KEY` to enable the Claude tier.
3. Run `python -m pytest -q tests` (must be green).
4. **Back up `instance/yojanamitra.db`.**
5. Start the app. Existing v2 requirement sets stop matching the new extraction version, so every scheme shows
   as "analysis pending" until re-analysed — matching stays safe (summary data can reject, never confirm).
6. Re-analyse the catalogue: `python scripts/build_requirement_sets.py --dry-run` to size it, then run it
   (resumable; users' open schemes first). Measured throughput: see §10 of the metrics; plan for several hours.
7. Watch `incomplete` and `failed` counts in the script's final line; re-run to retry them.

## 14. Rollback instructions

* Code: `git checkout baseline-pre-overhaul` (or revert the branch merge).
* Data: nothing destructive was done — v2 requirement sets are still in `ym_scheme_requirements` and are used
  again automatically by the old code (their text hashes match the old version). v3 rows can stay (ignored by
  the old code) or be removed with `DELETE FROM ym_scheme_requirements WHERE notes_json LIKE '%ym-req-v3%'`.
* Restore the database backup from step 4 only if something unexpected happened to user data.
