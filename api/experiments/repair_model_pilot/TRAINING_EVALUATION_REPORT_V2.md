# Repair model pilot v2: paired reversal evaluation

Superseded by `TRAINING_EVALUATION_REPORT_V3.md`, which selects hyperparameters using grouped cross-validation by scheme.

The first setup used no-finding negative examples and did not test the same issue before and after correction. This run fixes that: every validated training patch contributes a before-state REPAIR example and its recorded corrected state under the same source/finding as NO_CHANGE.

- Training: 73 patches across 29 schemes; 146 paired examples.
- Unseen scope holdout: 17 repair pairs; gate correct 23/34 (67.6%).
- Manual reverse holdout: 13 pairs; gate correct 13/26 (50.0%).
- Unseen action-class accuracy: 70.6%.
- Nearest retrieved patch exact: 0/17.

Reverse tests keep the same audit finding and compare pre-repair vs corrected state. No patch was applied. A retrieved patch is considered exact only when its action and all 12 core target fields (or, for removals, all 12 precondition fields) match the held-out audited repair.

Decision: pilot only. Exact per-case outputs are in scope_holdout_patch_results.json and reverse_case_results.jsonl. No production integration is justified unless these metrics pass the project’s safety bar.
