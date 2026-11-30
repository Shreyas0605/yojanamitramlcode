# YM-SLM: feasibility, resources and costs

Written for the YojanaMitra team. Facts about third-party services were checked on 2026-11-30 (sources
listed at the end). Measurements come from this project's own runs.

## 1. Can we train our own model from random weights for ₹0?

**Yes, for a small specialised model.** That is what this project does. YM-SLM is a 9.5-million-parameter
encoder-decoder transformer:
* The code is written in this repository.
* The tokenizer is trained from scratch on the scheme text.
* Every weight starts random.

No pretrained model or third-party weights are used anywhere.

**What is not feasible for ₹0** is a general language model with broad world knowledge, such as a
"ChatGPT competitor". Two things rule it out: the amount of text and the amount of compute.

| Quantity | Measured |
|---|---|
| Real scheme text in the database | 4,235 active schemes, 19.5 million characters |
| Tokens with our tokenizer (5.0 characters per token) | about 3.9 million tokens |
| Data for a general model of only 100M parameters (rule of thumb: about 20 tokens per parameter) | about 2,000 million tokens, roughly 500 times what we have |

So the model cannot learn language "in general" from our data. It learns two things:
1. **The language of Indian scheme documents.** It reconstructs masked-out words in the 176,000 real
   sentences of the training split.
2. **Exact rule extraction.** It turns sentences into eligibility rules, from a large synthetic corpus
   whose labels are correct by construction.

This narrow scope is achievable. Its limits are measured in the model report:
* It has no world knowledge it was not taught. For example, it doesn't know which districts form
  Marathwada.
* It generalises less well to unusual real-world wording than a large pretrained model does.

## 2. Compute

| Resource | What it gives | Cost | Limits | Used here |
|---|---|---|---|---|
| This laptop (i7-1355U, 10 cores, 16 GB RAM, **no NVIDIA GPU**) | CPU training: about 1.4 s per step for the 9.5M model (batch 64), about 2,500 steps per hour | ₹0 | CPU only; must stay awake | **Yes: all training so far** |
| Kaggle Notebooks | 2× T4 GPUs or 1× P100; 29 GB RAM; 12 h sessions | ₹0 | about 30 GPU hours per week; 20 GB saved disk; a phone-verified account is reportedly needed (not in official docs) | Not yet. `train.py --device cuda` runs there unchanged. A T4 should be 20–50× faster than this CPU, enough for a 30–60M-parameter model. |
| Google Colab (free) | A GPU when available | ₹0 | Not guaranteed; limits unpublished; at most 12 h sessions | Possible fallback |
| Lightning AI free tier | 1 free Studio; 5 free credits, no card | ₹0 | More credits need a card | Not needed |
| Hugging Face ZeroGPU | 5 minutes of GPU per day | ₹0 | Demos only, not training | No |
| Render free instance (current hosting) | 0.1 CPU, 512 MB RAM, sleeps after 15 minutes idle | ₹0 | Ephemeral disk | **Not suitable for training or for running this model.** PyTorch alone needs a few hundred MB of RAM, and 0.1 CPU would take minutes per scheme. |

## 2b. Measured on this laptop (2026-11-30)

| What | Measured |
|---|---|
| Training, round 1 | 861 steps in 32.7 minutes |
| Training, round 2 (resumed with the round-2 data) | to step 1,903, 73.5 minutes in total. About 2.3 s per step at batch 64, slower while evaluations shared the CPU. |
| Data actually seen | about 1,900 × 64 ≈ 122,000 examples, **less than one pass** over the 220,000-example round-2 corpus. The model is far from fully trained. |
| Inference, original benchmark (30 short schemes) | 6–8 seconds in total (all cores) |
| Inference, extended benchmark (27 long schemes, up to 35,000 characters) | about 70 seconds in total, about 2.6 s per scheme |
| Whole catalogue (4,235 schemes) | estimated 1–3 hours on this laptop, ₹0 (vs. about 10 days for the NVIDIA free API under its rate limits) |

## 3. Training cost vs. running cost

* **Training:** ₹0. It runs on this laptop now and could run on Kaggle's free GPUs later.
* **Running the model costs nothing per user.**
  * The model reads each scheme once. Its rules are stored in the database, exactly like the current
    `build_requirement_sets.py` flow.
  * Users are matched by the existing rule engine, which needs no AI.
  * Inference therefore runs per scheme, offline, on any computer, for example this laptop. Measured
    speed is in the model report.
  * For comparison: NVIDIA's free API took about 21 hours to analyse 353 schemes, because of rate limits.
* **Production:** nothing has to run on Render. If the team later wants new schemes analysed
  automatically on the server, a host with at least 1 GB of RAM and 1 full CPU would be needed. That is
  a paid tier and a later decision. Offline analysis on a team member's computer stays free.

## 4. Storage

| Item | Size | Where (free) |
|---|---|---|
| Model weights (one checkpoint, fp32) | about 38 MB | Git: below GitHub's 100 MB per-file limit. Large-file storage (Git LFS) gives 10 GB free; a private Hugging Face repository gives 100 GB free. |
| Tokenizer | under 1 MB | Git |
| Synthetic and real corpora | regenerated by the scripts (fixed seeds); compressed copies are a few MB | Git (compressed) |

## 5. Experiment tracking

Plain JSON logs, `runs/train_log.jsonl`, record the loss, learning rate and an evaluation at every
checkpoint. Nothing external is needed. TensorBoard and MLflow (Apache-2.0) and the Weights & Biases
free plan could be added later.

## Sources (checked 2026-11-30)

* **Kaggle:**
  * https://www.kaggle.com/docs/efficient-gpu-usage, quota "30 hours or sometimes higher".
  * https://www.kaggle.com/docs/notebooks, hardware, 12 h sessions, 20 GB.
* **Colab:** https://research.google.com/colaboratory/faq.html
* **Lightning AI:** https://lightning.ai/pricing
* **Hugging Face:**
  * https://huggingface.co/docs/hub/spaces-zerogpu
  * https://huggingface.co/docs/hub/storage-limits
* **Render:** https://render.com/docs/free
* **GitHub:**
  * https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github
  * https://docs.github.com/en/billing/concepts/product-billing/git-lfs
