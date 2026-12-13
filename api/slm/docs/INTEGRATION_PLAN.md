# YM-SLM: future integration plan (proposal only; nothing is integrated)

**Status:** the live app is unchanged and the NVIDIA → Gemini → Claude → NVIDIA-alt chain stays as it is.
This plan is carried out only after explicit approval, and only if the gates in §2 are met.

## 1. Where the model would plug in

The engine already separates reading the scheme from deciding eligibility:

```
scheme text → ymcore.segment (units) → [EXTRACTOR] → requirement set (ym_scheme_requirements) → ymcore engine
```

YM-SLM produces requirement sets in the exact stored format: same attribute ids, operators, logic tree,
`status` and `notes`. Integration therefore means adding **one more extractor**. Nothing about matching
changes:
* Profile facts, derived facts and answer reuse (`ymcore.store`), and the questionnaire with no repeated
  or inferable questions (`ymcore.questionnaire`), are untouched.
* The four verdicts, eligible / possibly eligible / not eligible / review required, come from the existing
  three-valued logic.
* **"Incomplete never decides"** still holds, because YM-SLM marks a set incomplete whenever it is unsure.

## 2. Gates before any production use

Measured on the same benchmarks and E2E simulator as the NVIDIA pipeline:

| Gate | Requirement |
|---|---|
| False eligible (both benchmarks, E2E) | **0**, or at most equal to the NVIDIA pipeline's count, with every case traced |
| Incomplete sets marked complete | 0 |
| Mandatory-condition recall | At least the NVIDIA pipeline's: 100% original, 90.9% extended |
| Unseen-wording synthetic test | No drop of more than 5 points against the in-distribution test (shows generalisation) |
| Shadow run on 200 real schemes | Every disagreement with the NVIDIA sets reviewed by a person; YM-SLM never "more permissive" without a traced reason |

## 3. Rollout steps (each needs approval)

1. **Shadow mode:**
   * A script analyses schemes with YM-SLM and stores the result under its own extraction version
     (`ym-slm-v1`) in a **separate table or copy of the database**.
   * The app keeps using the NVIDIA sets.
   * A comparison report lists every disagreement.
2. **Fallback role:** for schemes where the NVIDIA chain is rate-limited or fails, a YM-SLM set that is
   *complete* could be used. Rate limits are the reason the current full build takes days.
3. **Primary role:** only if YM-SLM matches or beats the NVIDIA pipeline on every gate.
   * External providers would then stay only as the second, independent verifier, or be removed.
   * Removing them is a separate decision.
4. **New schemes:** once primary, the same offline batch job analyses new schemes as they are added.
   * No retraining is needed per scheme: the model reads text; it does not memorise schemes.
   * Retraining is needed only when new kinds of conditions appear that it handles badly. Those then go
     into the synthetic generator as new templates.

## 4. Hosting

Run YM-SLM **offline** (a team computer or a free Kaggle session) as a batch job that writes requirement
sets into the database. The web app needs no model at request time, so Render's free instance can keep
serving users.

## 5. Current status against the gates (measured on 2026-11-30; details in MODEL_REPORT.md)

**Not met.** False eligible is 0 on both benchmarks, but only because almost every scheme ends "review
required". Mandatory-condition recall is far below the NVIDIA pipeline: 69.6% vs 100% on the original
benchmark, 46.9% vs 90.9% on the extended one. YM-SLM stays experimental.

## 6. Next work needed to pass the gates (from the failure analysis)

See `MODEL_REPORT.md` §6. Typical items:
* Add templates for failure classes found on real text.
* Train longer on a free GPU (Kaggle: about 30 hours per week).
* Scale to 30–60M parameters there.
* Add a cross-sentence context window for exceptions that refer to earlier sentences.
