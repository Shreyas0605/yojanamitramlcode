# YM-SLM: YojanaMitra's own scheme-rule model (experimental, isolated)

YM-SLM is a small transformer language model trained **from random initial weights**. It reads
government scheme text and writes eligibility rules. It is completely separate from the live app:
* The NVIDIA/Gemini pipeline and the app are untouched.
* Nothing in the app imports this folder.
* It has its own Python environment.

## How it fits

```
scheme text --(ymcore segmenter)--> units --(YM-SLM)--> rules in YM-DSL --(dsl.py)--> ymcore requirement set
                                                                                     |
               existing ymcore engine (unchanged): profile facts, no repeated questions, answer reuse,
               eligible / possibly eligible / not eligible / review required
```

The model replaces only the "read the scheme" step, which NVIDIA does today.
* Matching profiles, generating questions and producing verdicts stay in the tested deterministic engine.
* An incomplete analysis can never produce "eligible".
* If the model is unsure, or its output does not parse or says `REVIEW`, the scheme is marked
  "review required".

## Layout

| File | Purpose |
|---|---|
| `export_data.py` | Exports the real scheme corpus (read-only; scheme table only) and the benchmark units. Run with the app venv. |
| `synth.py` | Synthetic corpus with exact labels; about 20% of phrasings are held out for the unseen-wording test |
| `dsl.py` | The rule language: parse, canonicalise, evaluate, negate, convert to the ymcore format |
| `model.py` | The transformer: 4 + 4 layers, d = 256, 9.5M parameters |
| `train.py` | Tokenizer training plus multitask training (rule extraction + real-text denoising); timed checkpoints |
| `infer.py` | Standalone inference: units → rules → requirement set, with confidence gating |
| `eval_synth.py` | Held-out synthetic evaluation: exact match, per-structure accuracy, false-eligible checks on generated profiles |
| `bench.py` | Runs the two YojanaMitra benchmarks; the existing scorer and E2E simulator then grade it |
| `tests/` | Automated tests (`python -m pytest -q tests`) |
| `docs/` | Feasibility and costs, ownership and licensing, model report, integration plan |

## Reproduce

```
python -m venv slm/.venv
slm\.venv\Scripts\pip install torch --index-url https://download.pytorch.org/whl/cpu
slm\.venv\Scripts\pip install tokenizers numpy pytest
venv\Scripts\python -I slm\export_data.py        # app venv: real corpus + benchmark units
cd slm
.venv\Scripts\python synth.py                    # synthetic corpus (fixed seeds)
.venv\Scripts\python train.py --minutes 85       # CPU; add --device cuda on Kaggle/Colab
.venv\Scripts\python eval_synth.py               # held-out synthetic evaluation
.venv\Scripts\python bench.py                    # benchmark results files
cd ..
venv\Scripts\python -I stress_test\overhaul\run_score.py <GT> slm\runs\bench_original.json --out slm\runs\bench_original.score.json --supplement stress_test\overhaul\benchmark\ORIGINAL_GT_SUPPLEMENT.json
```

Continue training from a checkpoint: `python train.py --minutes 60 --resume checkpoints/last.pt`.

## Training on a free GPU (Kaggle, about 30 GPU hours per week, ₹0)

1. On kaggle.com, create a notebook. Under Settings → Accelerator, choose a GPU; under Internet, turn it on.
   A phone-verified account is reportedly required.
2. Upload these as a Kaggle Dataset:
   * the `slm/` code files;
   * `data/*.jsonl.gz` (unzip them in the notebook);
   * `data/catalogue.json`, `data/schemes_val.jsonl`, `data/synth_val.jsonl` and the test files;
   * `checkpoints/tokenizer.json`, plus `checkpoints/last.pt` to continue training.
3. In the notebook: `pip install tokenizers`, then
   `python train.py --device cuda --minutes 600 --bs 128 --resume checkpoints/last.pt --train-file synth_train_v2.jsonl`.
   Sessions last at most 12 hours. Checkpoints are written every 15 minutes, so a session can be resumed.
4. Download `checkpoints/last.pt` and run `eval_synth.py` and `bench.py` locally. The results are directly
   comparable with the CPU runs.

A larger model needs only different `Config` values in `model.py` (e.g. d=512, 6+6 layers, about 45M
parameters). It is still trained from scratch.
