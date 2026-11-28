# YojanaMitra — AI Extraction Accuracy & Eligibility Reliability Overhaul

Engineering report for the overhaul, committed directly on `main` and pushed (not deployed).
Baseline: commit `ea080a3` (the last commit before the overhaul). Extraction version `ym-req-v2` → `ym-req-v3`.

Every number below is reproducible from files in `stress_test/overhaul/` (commands in §9). Nothing was
adjusted by hand: the original stress-test deliverables were never modified, the original ground truth is
used unchanged as the immutable baseline, and the same scorer version grades the old and the new runs.

**Outcome in one paragraph.** On the original 30-scheme / 169-condition stress test every acceptance metric
is now 100% (mandatory recall 70.8% → 100%, logic 53.3% → 100%, subjective handling 0% → 100%), no
incomplete extraction is marked complete, and 723 simulated applicants produce **0 false ELIGIBLE** and 0
false rejections. On the new, much harder 27-scheme / 290-condition benchmark (real catalogue texts up to 35k
characters) the criteria are **not** met: in the final run (iter6) mandatory recall is 90.9% and 21 of 1,028
simulated applicants are wrongly told they are eligible. 15 of those are real extraction errors (conditions
not captured or inverted) in five schemes; the other 6 are artefacts of the rule-based simulator. None comes
from the logic engine. Details in §11. Eight of the 27 extended schemes end safely as "review required".
Nothing was deployed.

---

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

## 9. Test iterations and results

Reproduce any iteration (fresh temporary database, live provider chain, scoring, end-to-end, aggregation):

```
python -I stress_test/overhaul/run_iteration.py iterN --workers 3
python -I stress_test/overhaul/run_score.py <GT.json> <results.json> [--supplement ...]   # score one file
python -I stress_test/overhaul/run_e2e.py   <GT.json> <results.json> <out.json> [--supplement ...]
python -m pytest -q tests                                                                 # 82 tests
```

Benchmarks: the **original** stress test (30 schemes, 169 conditions; immutable) and an **independent
extended** benchmark written before any new extraction by a separate agent that never saw the extractor or
any extraction output (27 schemes, 290 conditions: 10 real catalogue schemes incl. five > 8,000 chars, 17
synthetic hard cases incl. two of 30–35k chars; 57 schemes / 459 conditions combined). Its builder scripts,
checker (`check_benchmark.py`: PASS, 0 errors) and README are in `benchmark/`.

All rows below are scored with the **same final scorer** (`ITERATION_METRICS.md` is regenerated from the run
files by `aggregate.py`). E2E = simulated applicants through the real pipeline; rows marked † were simulated
with the final simulator, earlier E2E rows used earlier simulator versions.

| Run | Mand. recall | Semantic | Coverage/scheme | Logic | Negative | Custom | Subjective | Q-coverage | Evidence | Incompl.→complete | E2E (match, false ELIGIBLE) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **v2 baseline** | 70.8% | 83.9% | 53.3% | 53.3% | 77.8% | 64.7% | 0% | 70.8% | 100% | 1 | – |
| iter1 original | 98.8% | 99.4% | 93.3% | 86.7% | 100% | 98.5% | 100% | 98.8% | 100% | 0 | – |
| iter2 original | 99.4% | 100% | 96.7% | 90.0% | 100% | 98.5% | 100% | 99.4% | 100% | 0 | – |
| iter3 original | 99.4% | 100% | 96.7% | 93.3% | 100% | 98.5% | 100% | 99.4% | 100% | 0 | 687/723, FE 4 |
| iter4 original | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 0 | 722/723, FE 0 |
| iter5 original | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 0 | 709/723, FE 0 |
| **iter6 original** | **100%** | **100%** | **100%** | **100%** | **100%** | **100%** | **100%** | **100%** | **100%** | **0** | **685/723 †, FE 0, false rejections 0** |
| iter1 extended | 80.1% | 92.5% | 25.9% | 29.6% | 88.3% | 82.9% | 50.0% | 80.8% | 100% | 0 | – |
| iter3 extended (transitional code) | 89.5% | 94.5% | 33.3% | 33.3% | 95.0% | 92.4% | 60.0% | 92.0% | 99.2% | 0 | 629/1028, FE 25 |
| iter4 extended | 83.6% | 95.3% | 37.0% | 37.0% | 80.0% | 88.6% | 55.0% | 85.7% | 99.5% | 0 | 592/956, FE 24 |
| iter5 extended | 88.8% | 94.2% | 25.9% | 29.6% | 93.3% | 89.2% | 80.0% | 93.4% | 100% | 0 | 715/1028 †, FE 17 |
| **iter6 extended** | **90.9%** | **95.7%** | **37.0%** | **37.0%** | **95.0%** | **93.7%** | **75.0%** | **94.4%** | **100%** | **0** | **673/1028 †, FE 21** |

Iteration log (what each round found → what changed): iter1 — the new pipeline vs the baseline; course level
lost, uncited condition units, hectare rounding → guards. iter2 — exception clauses (false ELIGIBLE),
geography for other persons, salvage, preferences, documents in eligibility, hallucinations. iter3 — HTML
entities, preferences, scheme-level residency, documents as acquirable requirements. iter4 — definition
carriers appended as conditions, verifier/coverage interaction, segmentation of list numbers. iter5 —
beneficiary groups in descriptions, organisation qualifiers, future undertakings, condition wording in
process units, contradictory organisation question, document alternatives. iter6 — final measurement of the
pushed engine (commit `86e1236`; later commits changed only the scorer, simulator, report and run tooling).
Extraction is an LLM step and varies between runs: XT05 and XT13 fail in both iter5 and iter6 (systematic),
while XT14 and XT23 failed in iter5 but not in iter6, and XT06, XT19 and XT22 the other way round.

End-to-end profile types (iter6 original, 723 applicants): all-pass 33, fail-one 168, missing-one 168, nested
312, conflicting data 12, stale data 21, one OR branch 6, all OR branches failing 3 — **0 false ELIGIBLE, 0
false rejections, 0 decisions on stale or conflicting data**; the 38 unresolved are all ST29, whose set the
verifier left incomplete (safe).

Regression suite: `tests/test_ymcore.py` (40, updated where they asserted the old unsafe behaviour) and
`tests/test_extraction_v3.py` (42, one or more per failure class) — **82 passed**.

## 10. Final metrics compared against the original baseline

Original stress test (immutable ground truth), final code:

| Criterion | Target | v2 baseline | Final | Met |
|---|---|---|---|---|
| Mandatory condition extraction recall | 100% | 70.8% (119/168) | **100% (168/168)** | yes |
| Mandatory condition semantic correctness | 100% | 83.9% | **100% (169/169)** | yes |
| Mandatory condition coverage per scheme | 100% | 53.3% | **100% (30/30)** | yes |
| AND / OR / NOT logical correctness | 100% | 53.3% | **100% (30/30)** | yes |
| Critical negative-condition correctness | 100% | 77.8% | **100% (27/27)** | yes |
| Custom attribute semantic correctness | 100% | 64.7% | **100% (68/68)** | yes |
| Question coverage or explicit unresolved handling | 100% | 70.8% | **100% (168/168)** | yes |
| Source evidence traceability | 100% | 100% | **100% (202/202)** | yes |
| Incomplete extraction marked complete | 0 | 1 (ST29) | **0** | yes |
| False ELIGIBLE in ground-truth tests | 0 | – | **0 / 723** | yes |
| Regression test failures | 0 | – | **0 / 82** | yes |

Independent extended benchmark (final run, iter6): recall 90.9%, semantic 95.7%, negative 95.0%,
custom 93.7%, subjective 75%, question coverage/unresolved 94.4%, evidence 100%, incomplete→complete 0,
structural logic 85.2%, **false ELIGIBLE 21 / 1,028** (15 real) → the criteria are **not** met on this
benchmark (§11).

Efficiency (Phase 10; accuracy first, no validation pass removed): original benchmark 2.6 LLM calls and 16 s of
LLM time per scheme (median); extended 5.7 calls and ~2 minutes (long, complex schemes; repairs). Existing
caching kept: requirement sets are cached per text + version, dynamic attributes are reused only for the same
fact, the background queue runs extraction off the request path, verification can be routed to its own
provider order, and guards fix most issues in one correction round instead of extra verification rounds.
Real-catalogue throughput under the NVIDIA account's rate limit was roughly 2–6 schemes per minute with 3–6
workers; HTTP 429 responses are retried with backoff, never recorded as analysis failures.

## 11. Remaining unresolved cases

The 21 false ELIGIBLE outcomes in the extended benchmark (iter6, final simulator), each traced individually:

**Real extraction errors (15, five schemes)**: conditions the extractor did not capture correctly and the
verifier did not report.

| Scheme | Source wording | What went wrong | E2E cases |
|---|---|---|---|
| XT05 (real) | "enhance incomes and livelihoods of the **marine fishers**", "for marine fishing in the **coastal districts of Odisha**" | beneficiary group stated only in the description; the eligibility list never names it; not extracted (also in iter5) | 5 |
| XT06 (synthetic) | "should be a widow, divorced **woman**, or abandoned **woman**" | marital status kept, gender lost: a divorced man passes | 3 |
| XT13 (synthetic) | account "in the name of a **girl child**"; "restricted to **two girl children** per family" | subject is the child, not represented (also in iter5); the two-children limit is inverted | 3 |
| XT19 (real) | "No member of the household, **including the applicant**, should be paying income tax" | mapped to "Does any member of your family pay income tax?": an applicant who pays it can answer no | 2 |
| XT22 (synthetic) | "must be an **individual** entrepreneur" | recorded only as beneficiary type "individual"; no requirement rejects an organisation (the engine adds an organisation question only for organisation-only schemes) | 2 |

**Simulator artefacts (6)**: the scorer rates these requirements correct; the rule-based simulated
applicant answered wrongly. XT17 (2) and XT24 (3): one yes/no question merges two conditions ("handloom
weaver deriving ≥ 50% of household income from weaving"; "son or daughter of an ex-serviceman who retired as
a JCO or Other Rank"), and the simulator answers from the condition the applicant meets. XT22 (1): the rule
is phrased "turnover **exceeds** ₹40 lakh → GST registration required" and the simulator answers the
inverted-side question the wrong way round.

Schemes left **incomplete** (safe: never decisive, retried by the batch job): XT03, XT04, XT08, XT09, XT14,
XT15, XT18, XT26 in iter6 (seven logic disputes raised by the verifier, most of them correct catches such as
alternatives placed under ALL, exceptions treated as exclusions and conditional rules applied to everyone;
XT09 has condition units without a requirement) and ST29 in iter6 original (a verifier false alarm).

False rejections in the extended E2E (44): **7 real**, 37 simulator.
* Real: XT13 (3), where the inverted two-girl-children limit and its twins exception reject applicants who
  qualify. XT07 (4), where rules for special cases ("second daughter's marriage only after 3 years",
  "second marriage if the first ended in separation") block applicants they do not concern.
* Simulator: XT02 (24), where the extracted "must have been **awarded** a Ph.D./MTech/…" (a real sentence in
  the source) is matched by the simulator to the ground-truth exclusion "those **pursuing** a
  Ph.D./MTech/… are not eligible", because both list the same degrees, so every qualified applicant answers
  "no". XT12 (13): "Farmers of Marathwada districts … are not covered" is correctly extracted, but the
  simulator cannot know Vidarbha districts are not in Marathwada (same as iter5).

Ground-truth disputes (not applied; 21 raised by the independent author for the original set, e.g. ST04-C04
"single" is not a vocabulary value, ST20-C02/ST26-C03 stored in hectares, ST28-C05 ignores the SC/ST age
relaxation, ST29-C03 ignores the disability age relaxation; plus XT07-C08, whose polarity makes ANY(second
child, 3 years) accept every second-child application). See `benchmark/README.md` and
`ORIGINAL_GT_SUPPLEMENT.json → disputes`.

## 12. Known limitations

1. **Recall on long, real, multi-category schemes is below 100%.** A condition that the extractor omits and
   the independent verifier also misses can still yield a false ELIGIBLE. Unit accounting, the
   condition-wording check and the verifier reduce this risk (extended recall 80% → 91%) but do not
   eliminate it. The extended benchmark shows the residual risk concretely (§11).
2. **The verifier is itself an LLM** (same NVIDIA family): it produces false alarms (making sets incomplete —
   safe but less useful) and misses some errors (XT06, XT13, XT19, XT22 in iter6). A stronger verifier
   (e.g. the Claude tier once credentials exist, via `YM_VERIFY_ORDER`) is the most direct improvement.
3. **Claude API tier untested live**: implemented with the official SDK and covered by unit tests with stub
   providers; no Anthropic credential exists in this environment.
4. **Gemini key revoked**; the chain effectively runs on NVIDIA, whose rate limits slow full-catalogue
   re-analysis (plan hours).
5. **Simulator is rule-based**: answers requiring world knowledge (district ↔ region) or ambiguous wording
   mappings are approximated; such cases are listed rather than tuned away. Its neutral answers for conditions
   the ground truth does not list are counted per scenario (`neutral_answers`).
6. **Documents now gate eligibility** when they map to a profile fact (PAN, Aadhaar, Aadhaar-seeded account,
   caste/income/domicile/disability certificate, ration card, land records, voter ID). This is stricter than
   before (users will be asked e.g. "Do you have a PAN card?"); conditional and alternative documents stay on
   the checklist.
7. **Custom-attribute duplication**: the model sometimes creates a custom fact for a standard one (e.g. monthly
   income instead of annual income × 12). Behaviour is equivalent, but cross-scheme reuse is lost.
8. **Repeatability**: temperature 0, yet attribute ids and phrasing vary between runs; correctness is checked
   behaviourally, but question wording can differ across re-analyses.
9. **Transition period**: after deployment every scheme is "analysis pending" until re-analysed (safe but
   less useful), see §13.
10. **Individual-only schemes do not reject organisations**: the engine adds an "applying for an
    organisation?" requirement only to organisation-only schemes. When the text says "must be an individual"
    and the extractor records it only as the beneficiary type, an organisation passes (XT22, §11).

---

## 13. Deployment instructions (for review — nothing was deployed)

Production-safety checks performed (Phase 12):

* All tests: 82 passed (existing + new extraction, matching, questionnaire, OMR, API-safety tests).
* Benchmarks only ever ran in fresh temporary SQLite databases; the runner refuses a production URL.
* `prod_copy_check.py` ran the new code on a **copy** of `instance/yojanamitra.db`: all 4,235 schemes load,
  every existing v2 set correctly stops matching (0 complete), 7 real users were evaluated with **0
  authoritative ELIGIBLE verdicts during the transition**, `/api/v2/profile`, `/api/v2/matches` and
  `/api/v2/schemes/<id>/eligibility` answered 200, and the production file was verified **byte-identical**
  before/after (row counts of schemes, users, profile answers and history; checksums; modification time) —
  see `PRODUCTION_SAFETY_CHECK.json`.
* No migration is needed (§6); frontend changes are labels and engine-verdict wiring only (JS syntax-checked,
  all inline scripts of `dashboard.html` parse).
* No secrets in code, reports or run outputs (pattern scan); app start-up no longer prints any key characters;
  local Windows paths were redacted from committed run files.
* Incident, disclosed: during debugging an ad-hoc `import scorer` resolved to the project's own root-level
  `scorer.py`, which starts the app; with the relative `DATABASE_URL` it created an **empty** database under
  `stress_test/overhaul/instance/` (0 schemes, 0 users) and empty upload folders. They were deleted, the
  production database was confirmed untouched (timestamp unchanged), and the harness module was renamed
  `extraction_scorer.py` so this cannot recur.
* Failed, incomplete and pending extractions cannot produce ELIGIBLE (unit and regression tests, E2E, and the
  production-copy check).

1. The code is already on `main`; review it before deploying (deployment is a separate, manual step).
2. `pip install -r requirements.txt` (adds `anthropic`). Optional: set `ANTHROPIC_API_KEY` to enable the Claude tier.
3. Run `python -m pytest -q tests` (must be green).
4. **Back up `instance/yojanamitra.db`.**
5. Start the app. Existing v2 requirement sets stop matching the new extraction version, so every scheme shows
   as "analysis pending" until re-analysed — matching stays safe (summary data can reject, never confirm).
6. Re-analyse the catalogue: `python scripts/build_requirement_sets.py --dry-run` to size it, then run it
   (resumable; users' open schemes first). Measured throughput: see §10 of the metrics; plan for several hours.
7. Watch `incomplete` and `failed` counts in the script's final line; re-run to retry them.

## 14. Rollback instructions

* Code: on `main`, `git revert --no-edit ea080a3..<last overhaul commit>` (adds undo commits; no history
  rewrite, no branch). To inspect the old code only: `git show ea080a3:<path>`.
* Data: nothing destructive was done — v2 requirement sets are still in `ym_scheme_requirements` and are used
  again automatically by the old code (their text hashes match the old version). v3 rows can stay (ignored by
  the old code) or be removed with `DELETE FROM ym_scheme_requirements WHERE notes_json LIKE '%ym-req-v3%'`.
* Restore the database backup from step 4 only if something unexpected happened to user data.
