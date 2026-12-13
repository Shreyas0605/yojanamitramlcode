# Codex prompt — port only the eligibility-question logic

Paste this into Codex in the target checkout. It asks for the question-production logic
only, not for the whole history of this branch.

---

You are working in a Flask + ymcore repo that generates a scheme eligibility questionnaire.
Port ONLY the question-production logic described below (files `ymcore/questionnaire.py`,
`ymcore/question_review.json`, `ymcore/condition_questions.json`, plus the two lines in
`app.py` that pass `answer_role` and `source_condition_text`). Do not port other branches,
data files, scripts, tests, or docs. Keep the existing repo's structure and adapt imports.

Behaviour to reproduce, in `ymcore/questionnaire.py`:

1. `build(unresolved, snap, *, exclude=(), limit=None, include_non_eligibility=False)`
   - Builds one question per unresolved condition slot, as it does today.
   - Adds `answer_role` to every question using `_answer_role(text)`:
     - `post_award` when the wording is an obligation after sanction
       (`refrain`, `adhere`, `relinquish`, `conversion of the account`, `maintain`,
       `submit ... within`, `report`, `repay`, e-sign/undertaking language);
     - `readiness` only for procedural uploads (`upload`, `uploading`,
       `documentation`, `e-kyc`);
     - everything else `eligibility`.
   - By default returns only `answer_role == "eligibility"` questions. Count the
     withheld ones in the result as `suppressed_non_eligibility`; return them when
     `include_non_eligibility=True`. Never delete them.
   - Dedupes by normalised text (lowercase, collapsed whitespace): the first slot keeps
     the question; later slots with the same text fold their scheme ids into the kept
     question (`schemes` list capped at 8, `scheme_count` = union size) instead of
     appending a second copy.
   - Every question keeps `source_condition_text` (the scheme's original condition text).
2. `_reviewed_question(text)` applies `ymcore/question_review.json`:
   - `null` = do not ask this exact text; a string = use it instead.
   - File format: `{ "<exact question text>": null | "<replacement>" }`.
   - Suppressed entries are scheme-rule value asks ("What is the minimum deposit
     amount…", "minimum percentage of marks required…"), institutional/third-party
     prompts ("verified by an Appropriate Authority", "Block Level Inspection Team
     verified", "Is the existing building suitable…"), and artifact-quality judgements.
     Rewrites turn rule-shaped phrasing into applicant questions ("How much land do you
     own, in hectares?", "What interest rate do you pay on your term loan?").
3. Condition questions with no written override are asked in the scheme's own words
   (`Do you meet this requirement? “…condition text…”`) so every scheme can resolve to
   eligible or not eligible. Do not skip such conditions.
4. Questions that read as rule statements, bare labels ("Msme registered?"), or
   fragments without a second person are filtered (`_is_label_only`, `_NON_ELIGIBILITY`),
   but a rule-worded condition ("Applicant must have a valid income certificate issued
   within the last six months") is still asked: the condition itself decides eligibility.
5. `app.py`: wherever the questionnaire question dicts are converted to the API shape,
   pass through `answer_role` and `source_condition_text` (see `_ym_legacy_shape`).
6. `ymcore/condition_questions.json`: reviewed rewrites of conditions that had no
   question; `ymcore/questionnaire.py` loads it as overrides keyed by the exact condition
   text (`{ "<condition text>": "<question text>" }`). Keys must be condition texts, not
   attribute ids.

Acceptance checks to run after porting:
- Build a questionnaire for one populated user and one empty user; every returned
  question has `answer_role == "eligibility"`; duplicate texts = 0.
- Answering every returned question moves each scheme out of `possible` into
  `eligible` or `ineligible` (no scheme stays possible with an unanswered condition).
- Existing tests that assert conditions are asked verbatim still pass.

Do not change thresholds, numbers, names, negations or exceptions in any question text.
