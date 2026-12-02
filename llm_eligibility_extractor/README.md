# LLM Eligibility Extractor (LEE) 1.0.0

A standalone semantic extraction engine for YojanaMitra's 4,411-scheme catalogue. A capable LLM does the
understanding: atomic conditions, exclusions, exceptions, priorities, logic, attribute choice and new custom
attributes. Python does everything that must be exact: ingestion, segmentation with source offsets,
validation, evidence checks, completeness accounting, deduplication, checkpointing, cost and the benchmark.

**It does not touch YojanaMitra.** No production database, matching engine, Readiness Analysis, questionnaire
or LLM chain is read for writing or changed. It reads a copy of the catalogue and a snapshot of the registry.

## Layout

| Path | Purpose |
|---|---|
| `tools/snapshot_inputs.py` | Freezes the inputs: `inputs/catalogue.json.gz` (with its sha256) and `inputs/registry_snapshot.json` (110 standard + 7,125 custom attributes) |
| `lee/preprocess.py` | Layers 1–2: sections kept verbatim; HTML/entity cleanup with a character map back to the raw text; numbered statements with exact offsets; duplicate detection; relevance hint. No semantic decisions. |
| `lee/registry.py` | Existing registry, plus BM25 retrieval of the relevant custom attributes for each scheme |
| `lee/prompts.py` | The extraction, gap-review and independent-review prompts |
| `lee/schema.py` | Formal JSON Schemas: model output (strict, non-recursive logic nodes) and the final record |
| `lee/providers.py` | Provider-independent adapters: NVIDIA, Anthropic (official SDK, streaming + structured output), OpenAI, Gemini; retries, backoff, pacing, token usage |
| `lee/pipeline.py` | Per scheme: extraction → structural validation (+1 repair) → evidence (offsets computed by code) → completeness (gap-review pass) → attributes → logic → independent review for risky schemes → status |
| `lee/run.py` | Resumable, idempotent batch runner (one checkpoint file per scheme); concurrency; spending cap |
| `lee/outputs.py` | The 11 output files; conservative deduplication of custom-attribute proposals (all `pending_review`) |
| `lee/cli.py` | Commands: `estimate`, `pilot`, `run`, `outputs`, `score` |
| `benchmark/` | Independent gold annotations (40 schemes: 10 dev, 30 eval), annotation guide, scorer |
| `tests/` | Offline tests with a scripted provider (no API calls) |

## Install

```
cd llm_eligibility_extractor
python -m venv .venv
.venv\Scripts\pip install jsonschema openai anthropic google-genai httpx pytest
..\venv\Scripts\python -I tools\snapshot_inputs.py      # once, with the APP's venv (reads ymcore for the registry)
.venv\Scripts\python -m pytest -q tests
```

## Configure (environment variables; keys are never written to code or logs)

| Variable | Meaning |
|---|---|
| `LLM_PROVIDER` | `nvidia` (default; free, rate-limited), `anthropic`, `openai`, `gemini`, `agent` (prompts go to a file queue that Claude Code subagents answer; see `tools/agent_queue.py`; needs `LLM_AGENT_DIR`) |
| `LLM_MODEL` | Model id. Defaults: nvidia `nvidia/nemotron-3.5-super-vl-120b-a12b`, anthropic `claude-opus-5-5`; required for openai and gemini |
| `LLM_API_KEY` | Key; otherwise `NVIDIA_API_KEY` / `ANTHROPIC_API_KEY` / `OPENAI_API_KEY` / `GEMINI_API_KEY` from the environment, `api_keys.env` or `.env` |
| `LLM_MAX_CONCURRENCY` | Parallel calls (default 4) |
| `LLM_MIN_INTERVAL_S` | Minimum gap between calls (pacing for rate-limited tiers) |
| `LLM_MAX_RETRIES` | Retries on rate limits, timeouts and 5xx errors (default 6, exponential backoff) |
| `LLM_TIMEOUT_S` | Default 300 |
| `LLM_MAX_OUTPUT_TOKENS` | Default 16000 |
| `LLM_EFFORT` | Effort level for Anthropic (default `high`) |
| `LLM_NVIDIA_THINKING` | `1` keeps Nemotron's reasoning mode. It is off by default: with reasoning on, long schemes used the whole 16k output budget and returned no JSON (pilot1: 34 of 60) |
| `LLM_REVIEW_PROVIDER` / `LLM_REVIEW_MODEL` | Optional second model for the independent review |
| `LLM_PRICE_INPUT_PER_MTOK` / `LLM_PRICE_OUTPUT_PER_MTOK` | USD per million tokens; overrides the built-in table |

## Run

```
.venv\Scripts\python -m lee.cli estimate                          # token + cost estimate, no API calls
.venv\Scripts\python -m lee.cli pilot --run-name pilot1           # 40 benchmark schemes + 20 random
.venv\Scripts\python -m lee.cli score --run-name pilot1           # accuracy vs gold (dev and eval separately)
.venv\Scripts\python -m lee.cli estimate --from-run pilot1        # full-run estimate from measured usage
.venv\Scripts\python -m lee.cli run --run-name full --all --approve-full-run --max-cost-usd 100
.venv\Scripts\python -m lee.cli outputs --run-name full           # rebuild output files at any time
```

* **Resuming:** re-run the same command. Finished schemes are skipped. Add `--retry-failed` to retry
  failures only.
* **Full-run gate:** the full run refuses to start without `--approve-full-run`. Present the pilot, its
  accuracy report and the cost estimate first.

## Outputs (`output/1.0.0_<catalogue-sha256[:16]>/<run-name>/`, never overwritten)

**Result files**
* `scheme_extractions.json`
* `conditions.json`
* `logic_trees.json`

**Attributes**
* `attribute_registry.json`
* `custom_attribute_proposals.json` (deduplicated, all `pending_review`)

**Problems and quality**
* `unresolved_items.json`
* `failed_schemes.json`
* `quality_report.json`
* `cost_report.json`

**Run record**
* `extraction_manifest.json`: input hash, providers, counts, output hashes
* `EXTRACTION_REPORT.md`

**Audit trail:** `schemes/<id>.json` holds one checkpoint per scheme, `raw/` every model response, and
`logs/calls.jsonl` every call with its tokens and latency.

## Benchmark protocol

* **The 40 schemes** were chosen by structural features with a fixed seed (`benchmark/select_sample.py`).
* **Annotation:** four independent annotators wrote them by hand from the source text only, following
  `benchmark/ANNOTATION_GUIDE.md`. They never saw any extractor output.
* **Splits:** 10 schemes are the development split; the prompts may be improved using their failures. The
  30 evaluation schemes are reported but never used for development.
* **Scoring:**
  * Matching uses statement overlap plus meaning.
  * `between` is split into its two bounds, and exclusion versus "must not" forms are normalised.
  * Logic is compared behaviourally, on random truth assignments.
