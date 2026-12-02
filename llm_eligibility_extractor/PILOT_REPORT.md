# LEE 1.0.0: pilot report and approval request

**Status:** the engine is built and has been through 5 pilots. The full 4,411-scheme run has **not** started;
it needs your approval. Every number comes from the run files: `benchmark/results/*_score.json`,
`pilot_summary.md` and `*_comparison.md`.

## How accuracy was measured

* **Gold set:** 40 catalogue schemes chosen by structure with a fixed seed: simple, long and complex, with
  exclusions, with exceptions, nested AND/OR, unusual custom requirements, ambiguous wording.
  * Four independent annotators labelled them by hand from the source text only
    (`benchmark/ANNOTATION_GUIDE.md`).
  * **10 are for development**; every prompt change came from their failures only. **30 are held out for
    evaluation**; those numbers are the accuracy claim.
* **Comparison:**
  * the catalogue's legacy structured conditions;
  * the v0.5.0 deterministic extractor (its own output zip, unchanged);
  * this engine.

  All three use the same scorer and the same gold set.
* **Models:** NVIDIA `nemotron-3.5-super` on the free tier (₹0), with reasoning mode off. The blind reviewer
  is NVIDIA `nemotron-3-ultra-550b`.

## Results on the 30 held-out schemes (current version = pilot 5)

| Metric | Legacy conditions | v0.5.0 deterministic | **LEE pilot 5** |
|---|---|---|---|
| Condition precision | 58.6% | 29.0% | **82.8%** |
| Condition recall | 27.2% | **72.9%** | 65.2% |
| Condition F1 | 37.1% | 41.5% | **73.0%** |
| Exclusion recall | 12.5% | **95.0%** | 70.0% |
| Exception recall | 14.3% | 42.9% | **47.6%** |
| Standard-attribute mapping | **78.7%** | 57.1% | 66.1% |
| Operator accuracy | 74.4% | 11.8% | **82.7%** |
| Value accuracy | **74.5%** | 26.1% | 70.7% |
| Negation accuracy | 97.6% | 26.8% | **99.0%** |
| Logic tree exactly equivalent | 0% | **16.7%** | 13.3% |
| Logic structure right (conditions found on both sides only) | – | – | 53.3% |
| Wrongly eligible (random profiles) | 4.5% | 0.2% * | 2.4% |
| Evidence correct | 100% | 100% | 98.5% |
| Source coverage (condition statements cited) | 32.1% | **89.1%** | 82.3% |
| Statement condition-vs-not accuracy | 86.7% | 82.7% | **97.1%** |
| Unresolved statement rate | 0% | 37.7% | 8.1% |

\* v0.5.0 over-generates: 759 candidates against 302 real conditions, 88% without an operator, so it
rejects almost everyone.

## Improvement history (same 30 held-out schemes)

| | Pilot 2 | Pilot 3 | Pilot 4 | Pilot 5 |
|---|---|---|---|---|
| Change | baseline | dev-derived rules: no values in attribute names; numbers as numbers; one fact per condition | + blind independent reviewer | + after-approval rules are not conditions; no meta-conditions; alternatives keep their own requirements; logic-reconstruction pass |
| F1 | 69.9% | 71.4% | 72.5% | **73.0%** |
| Precision / recall | 87.9 / 58.0 | 88.3 / 59.9 | 77.4 / **68.2** | 82.8 / 65.2 |
| Exception recall | 47.6% | 9.5% | 47.6% | 47.6% |
| Logic structure (found conditions) | 53.3% | **60.0%** | 36.7% | 53.3% |
| Wrongly eligible | 6.2% | 9.5% | **1.8%** | 2.4% |
| Calls / scheme | 2.0 | 2.1 | 3.1 | 4.1 |

* **Pilot 1 failed:** 35 of 60 schemes returned no JSON, because reasoning mode used the whole output
  budget. Reasoning mode is now off.
* **The first reviewer rubber-stamped:** it accepted 38 of 38. It was replaced by a blind reviewer whose
  list is compared with the extraction in code.

**Reading:** each fix helped where it was aimed:
* precision +5 points from the after-approval rule;
* structure +17 points from the logic pass;
* wrongly-eligible from 9.5% to 2.4%.

But overall F1 has **plateaued around 72–73%** with this free model, and run-to-run variance is several
points (exception recall swung 47.6 → 9.5 → 47.6).

## Weaknesses

1. **About a third of real conditions are still missed** (recall 65%), mostly specialised conditions in
   long schemes.
2. **Exclusions are found less reliably than with v0.5.0** (70% against 95%). v0.5.0 finds them by brute
   force, with 29% precision.
3. **Whole-scheme logic is rarely exactly right (13%),** because one missed condition breaks a tree.
   Structure is right in about half the schemes once conditions are found.
4. **The human-review load is high:** 36 of 40 pilot schemes are `needs_review`. The checks are strict on
   purpose and every flag is listed.
5. **The existing registry has a quality problem:** 1,301 of 7,125 custom attributes have values in their
   names. They are no longer offered to the model.
6. **Some measured misses are annotation conventions,** e.g. overview sentences or deadlines that
   annotators treated as conditions; see the annotators' notes.

## Accuracy gate: NOT met for unattended use

LEE is clearly the best of the three on precision, F1, operators, negation and statement classification. It
is not accurate enough to write rules into production without review.

## Cost and time for the full catalogue (4,397 active schemes; measured in pilot 5)

Per scheme: 4.1 calls, about 18,900 input and 4,200 output tokens, 42 s of model time.

| Option | Cost | Time |
|---|---|---|
| NVIDIA free tier | ₹0 | about 3 days (pilot 5 took 42.5 min for 40 schemes) |
| Claude Sonnet 5.5 (needs an API key) | about $351 | hours |
| Claude Opus 5.5 (needs an API key) | about $702 | hours |

Claude's accuracy here is **unmeasured**: its adapter is built but has never run without a key. A
40-scheme Claude pilot would cost about $3–7.

## Decision needed

1. **Full run on NVIDIA:** ₹0, about 3 days, producing a candidate layer for every scheme with flagged
   items queued for review.
2. **Claude pilot:** about $5, to see whether a stronger model clears the gate before any paid full run.
3. **Stop here:** keep the engine, benchmark and results.

Command for option 1, after approval: `python -m lee.cli run --run-name full --all --approve-full-run`
