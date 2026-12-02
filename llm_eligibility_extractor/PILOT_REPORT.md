# LEE 1.0.0: pilot report

**Status:** the engine has been through six pilots.
* The latest (2026-12-02) used **Claude** as the model: Claude Code subagents answered every prompt, with no API
  key and no NVIDIA call. It ran through the unchanged pipeline, quality checks and scorer.
* The approved full-catalogue run on NVIDIA is scheduled to start after the rules backfill finishes.

Every number below comes from the run files: `benchmark/results/*_score.json`, `*_comparison.md` and
`pilot_summary.md`.

## How accuracy was measured

* **Gold set:** 40 catalogue schemes chosen by structure with a fixed seed: simple, long and complex, with
  exclusions, with exceptions, nested AND/OR, unusual custom requirements, ambiguous wording.
  * Four independent annotators labelled them from the source text only (`benchmark/ANNOTATION_GUIDE.md`).
    The annotators were **Claude subagents**; see the caveat in the Claude section.
  * **10 are for development**; every prompt change came from their failures only. **30 are held out for
    evaluation**; those numbers are the accuracy claim.
* **Comparison:** the catalogue's legacy structured conditions, the v0.5.0 deterministic extractor (its own
  output zip, unchanged) and this engine. All use the same scorer and gold set.

## Results on the 30 held-out schemes

| Metric | Legacy conditions | v0.5.0 deterministic | LEE on NVIDIA (pilot 5) | **LEE on Claude** |
|---|---|---|---|---|
| Condition precision | 58.6% | 29.0% | 82.8% | **89.5%** |
| Condition recall | 27.2% | 72.9% | 65.2% | **90.1%** |
| Condition F1 | 37.1% | 41.5% | 73.0% | **89.8%** |
| Exclusion recall | 12.5% | **95.0%** | 70.0% | 90.0% |
| Exception recall | 14.3% | 42.9% | 47.6% | **90.5%** |
| Standard-attribute mapping | 78.7% | 57.1% | 66.1% | **89.6%** |
| Operator accuracy | 74.4% | 11.8% | **82.7%** | **82.7%** |
| Value accuracy | 74.5% | 26.1% | 70.7% | **81.2%** |
| Negation accuracy | 97.6% | 26.8% | **99.0%** | 98.5% |
| Logic tree exactly equivalent | 0% | 16.7% | 13.3% | **33.3%** |
| Logic structure right (conditions found on both sides only) | – | – | 53.3% | **80.0%** |
| Wrongly eligible (random profiles) | 4.5% | 0.2% * | 2.4% | 1.6% |
| Evidence correct | 100% | 100% | 98.5% | **100%** |
| Source coverage (condition statements cited) | 32.1% | 89.1% | 82.3% | **94.6%** |
| Statement condition-vs-not accuracy | 86.7% | 82.7% | 97.1% | **98.1%** |
| Unresolved statement rate | 0% | 37.7% | 8.1% | 13.3% |

\* v0.5.0 over-generates: 759 candidates against 302 real conditions, 88% without an operator, so it
rejects almost everyone.

On the 10 development schemes the Claude run scores F1 88.4%. Two development numbers are weaker: exclusion
recall 69.2% (9 of 13) and exception recall 0 of 3. That split is small.

## The Claude pilot

**How it ran:**
* `tools/agent_queue.py` puts each prompt the pipeline needs into a queue, and a Claude Code subagent answers
  it. Every answer must pass the stage's JSON schema before it is stored.
* The pipeline code, prompts, checks and scorer are the same as in NVIDIA pilot 5. The pipeline is re-run
  until no scheme has a prompt waiting.
* **Agents:**
  * **Extraction:** 10 agents with 4 schemes each. They answered the extraction, gap-review and
    logic-reconstruction prompts.
  * **Blind review:** 4 separate agents, which saw only each scheme's statements, never the extraction.
  * None of them could open the gold set, earlier outputs or reports.
* All 166 answers passed the schema check the first time. All 40 schemes finished and none failed.
* Wall-clock time was about 15 minutes with 14 agents in parallel.
* **Usage:** 4.2 calls per scheme, matching pilot 5's 4.1. The run used about 19,300 input and 4,400 output
  tokens per scheme. These token counts are estimates (characters ÷ 4), and model latency was not measured.
* All prompts and answers are in `output/1.0.0_d8494a984b6a3092/pilot_claude/` (`agent_queue/`, `raw/`,
  `schemes/`).

**Caveats; read before trusting the gap:**
1. **The gold set was also written by Claude.** The four annotators were Claude subagents with no access to
   any extractor output.
   * A Claude extraction may agree with them partly because it shares their judgement, so the Claude-vs-NVIDIA
     gap is probably smaller in reality.
   * A person should check a handful of gold schemes before this number is used for a decision.
2. **The reviewer is not a different model.** In the NVIDIA runs the blind reviewer was a different, larger
   model. Here it was the same Claude model in a separate agent that had not seen the extraction.
3. **The human-review load is still high:** 38 of 40 schemes are `needs_review`. The blind reviewer pointed at
   218 statements that no condition cites; 216 stayed open after the gap review. Its verdicts on those:
   * **168 "not a condition":** the two agents disagree on whether a sentence is a requirement.
   * **37 "already covered":** the same requirement is cited from another sentence.
   * **11 "ambiguous".**

   For 9 schemes this is the only reason for review. The pipeline does not yet let an "already covered" verdict
   close the item; that is a cheap, status-only fix.

## Improvement history on NVIDIA (same 30 held-out schemes)

| | Pilot 2 | Pilot 3 | Pilot 4 | Pilot 5 |
|---|---|---|---|---|
| Change | baseline | dev-derived rules: no values in attribute names; numbers as numbers; one fact per condition | + blind independent reviewer | + after-approval rules are not conditions; no meta-conditions; alternatives keep their own requirements; logic-reconstruction pass |
| F1 | 69.9% | 71.4% | 72.5% | **73.0%** |
| Precision / recall | 87.9 / 58.0 | 88.3 / 59.9 | 77.4 / **68.2** | 82.8 / 65.2 |
| Exception recall | 47.6% | 9.5% | 47.6% | 47.6% |
| Logic structure (found conditions) | 53.3% | **60.0%** | 36.7% | 53.3% |
| Wrongly eligible | 6.2% | 9.5% | **1.8%** | 2.4% |
| Calls / scheme | 2.0 | 2.1 | 3.1 | 4.1 |

* **Pilot 1 failed:** 35 of 60 schemes returned no JSON, because reasoning mode used the whole output budget.
  Reasoning mode is now off.
* **The first reviewer rubber-stamped:** it accepted 38 of 38. It was replaced by a blind reviewer whose list
  is compared with the extraction in code.

**Reading:** on NVIDIA the F1 plateaued around 72–73%, with several points of run-to-run variance. With the same
pipeline and prompts, Claude raised recall by about 25 points and exception recall from 48% to 91%. The limit
was the free model, not the pipeline.

## Weaknesses

1. **Whole-scheme logic is exactly right in only a third of schemes** (Claude 33%, NVIDIA 13%). One missed or
   extra condition breaks a tree.
2. **The human-review load is high on both models**; see the Claude caveat 3 above.
3. **The existing registry has a quality problem:** 1,301 of 7,125 custom attributes have values in their
   names. They are no longer offered to the model.
4. **Some measured misses are annotation conventions,** e.g. overview sentences or deadlines that annotators
   treated as conditions; see the annotators' notes.

## Accuracy gate: not met for unattended use, but Claude is close on conditions

**Claude:** about 90% precision and recall, 100% evidence and 1.6% wrongly eligible. That is good enough for a
candidate layer that a person approves. It is still not good enough to write rules into production
unreviewed, because of logic exactness, the review load and the shared-annotator caveat.

**NVIDIA:** stays clearly behind.

## Cost and time for the full catalogue (4,397 active schemes)

| Option | Cost | Time | Measured accuracy (eval F1) |
|---|---|---|---|
| NVIDIA free tier (approved; starts after the backfill) | ₹0 | about 3 days | 73.0% |
| Claude Opus 5.5 via the API (needs a key) | about $730 (≈ $0.17 per scheme) | hours | 89.8% (this pilot's model) |
| Claude Sonnet 5.5 via the API (needs a key) | about $365 | hours | not measured |
| Claude Code subagents, as in this pilot | no API bill; uses the Claude Code plan | about 1,100 agent runs of 4 schemes each; plan limits make this days to weeks | 89.8% |

API costs use this pilot's estimated tokens per scheme and the prices in `lee/providers.py`.

## Decision needed

1. **Keep the approved NVIDIA full run** (₹0) as the candidate layer, and use Claude only for review or the
   most-used schemes.
2. **Run Claude on a priority subset** with Claude Code subagents, e.g. the most-matched few hundred schemes.
   This costs no API bill.
3. **Claude API full run:** about $730 on Opus, after a person spot-checks a few gold schemes.

Commands:
* NVIDIA: `python -m lee.cli run --run-name full --all --approve-full-run`
* Claude via subagents: `python tools/agent_queue.py --dir <queue> step --run-name <name> --ids ...`, with the
  agents answering the queued prompts.
