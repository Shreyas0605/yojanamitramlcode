# LEE 1.0.0: pilot report and approval request

**Status:** the engine is built and piloted. The full 4,411-scheme run has **not** started; it needs your
approval. Every number below comes from the run files: `benchmark/results/*_score.json`,
`pilot_summary.md` and `*_comparison.md`.

## How accuracy was measured

* **Gold set:** 40 catalogue schemes chosen by structure with a fixed seed: simple, long and complex, with
  exclusions, with exceptions, nested AND/OR, unusual custom requirements, ambiguous wording.
  * Four independent annotators labelled them by hand from the source text only, following
    `benchmark/ANNOTATION_GUIDE.md`.
  * **10 are for development**; prompt changes came only from their failures. **30 are held out for
    evaluation**; the eval numbers are the accuracy claim.
* **Comparison:**
  * the catalogue's legacy structured conditions;
  * the v0.5.0 deterministic extractor (its own output zip, unchanged);
  * this engine.

  All three use the same scorer and the same gold set.
* **Model:** NVIDIA `nemotron-3.5-super` on the free tier (₹0), with reasoning mode off. The blind reviewer
  in pilot 4 is NVIDIA `nemotron-3-ultra-550b`.

## Results on the 30 held-out schemes

| Metric | Legacy conditions | v0.5.0 deterministic | **LEE pilot 4** |
|---|---|---|---|
| Condition precision | 58.6% | 29.0% | **77.4%** |
| Condition recall | 27.2% | **72.9%** | 68.2% |
| Condition F1 | 37.1% | 41.5% | **72.5%** |
| Exclusion recall | 12.5% | **95.0%** | 77.5% |
| Exception recall | 14.3% | 42.9% | **47.6%** |
| Standard-attribute mapping | **78.7%** | 57.1% | 69.6% |
| Operator accuracy | 74.4% | 11.8% | **85.0%** |
| Value accuracy | **74.5%** | 26.1% | 65.5% |
| Negation accuracy | 97.6% | 26.8% | **99.0%** |
| Logic tree exactly equivalent | 0% | **16.7%** | 13.3% |
| Wrongly eligible (random profiles) | 4.5% | 0.2% * | 1.8% |
| Evidence correct | 100% | 100% | 99.0% |
| Source coverage (condition statements cited) | 32.1% | **89.1%** | 85.1% |
| Statement condition-vs-not accuracy | 86.7% | 82.7% | **97.0%** |
| Unresolved statement rate | 0% | 37.7% | 7.1% |

\* v0.5.0's low wrongly-eligible rate comes from over-generation: 759 candidates against 302 real
conditions, 88% without an operator, so it rejects almost everyone.

## How the pilots evolved (all on the same 30 held-out schemes)

| | Pilot 2 | Pilot 3 | Pilot 4 |
|---|---|---|---|
| Change | baseline | prompt rules from the dev failures (no values in attribute names; numbers as numbers; one fact per condition) | + blind independent reviewer |
| F1 | 69.9% | 71.4% | **72.5%** |
| Recall | 58.0% | 59.9% | **68.2%** |
| Precision | 87.9% | **88.3%** | 77.4% |
| Exception recall | 47.6% | 9.5% | 47.6% |
| Wrongly eligible | 6.2% | 9.5% | **1.8%** |

**Pilot 1 failed:** 35 of 60 schemes returned no JSON. With reasoning mode on, the model spent the whole
16k-token output budget thinking. Reasoning mode was switched off, as YojanaMitra's own pipeline does.

**The original reviewer rubber-stamped:** in pilot 2 it accepted 38 of 38 schemes and reported 0 issues. It
was replaced by a **blind** reviewer: a different model that never sees the extraction lists the
requirements itself, and code compares the two lists. In pilot 4 it found requirements the extraction had
missed in 29 of 40 schemes. A targeted pass recovered conditions for them, and 127 statements were left
for human review.

## Weaknesses

1. **Recall is 68%.** About a third of real conditions are still missed or not matched, mostly specialised
   (custom) conditions in long schemes.
2. **Logic trees are rarely exactly right (13%).** One missed or extra condition makes a whole tree count
   as wrong. Alternatives, exceptions and relaxations are the weakest point.
3. **Precision fell to 77%** with the reviewer-driven additions (extra or duplicated conditions).
4. **The human-review load is high.** Only 5 of 40 schemes were fully clean (`completed`). The checks are
   deliberately strict; every flag is listed per scheme.
5. **Run-to-run variance is real.** Exception recall swung from 47.6% to 9.5% and back between runs with
   similar prompts.
6. **The existing registry has a quality problem.** 1,301 of the 7,125 existing custom attributes have a
   value in their name (e.g. `x_child_age_below_10`). They are no longer offered to the model.
7. **Some measured misses are annotation conventions, not errors.** For example, overview sentences and
   deadlines that annotators chose to treat as conditions; see the annotators' notes in the run record.

## Accuracy gate: NOT met for unattended use

The engine is clearly better than the legacy conditions and v0.5.0 on F1, operators, negation and
classification. It is not accurate enough to write rules into production without human review.

## Cost and time for the full catalogue (4,397 active schemes; measured in pilot 4)

Per scheme: 3.1 calls, about 16,000 input and 4,600 output tokens, 52 s of model time.

| Option | Cost | Time |
|---|---|---|
| NVIDIA free tier (as in the pilot) | ₹0 | about 37 hours (2 schemes per minute at an accepted rate) |
| Claude Sonnet 5.5 (needs an API key) | about $344 | hours |
| Claude Opus 5.5 (needs an API key) | about $688 | hours |

Claude's accuracy here is **unmeasured**: its adapter is built but has never run without a key. A
40-scheme Claude pilot would cost about $3–6.

## Decision needed

1. **Full run on NVIDIA (₹0, about 37 h).** It produces a complete candidate layer for all schemes, every
   item traceable, with the flagged ones queued for review.
2. **One more improvement round first.** Target logic structure and exceptions, using the dev split only.
3. **A Claude pilot.** About $5, to measure whether a stronger model clears the gate before deciding on a
   paid full run.

Command for option 1, after approval:
`python -m lee.cli run --run-name full --all --approve-full-run`
