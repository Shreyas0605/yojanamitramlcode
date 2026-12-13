# Repair-model pilot training and evaluation — superseded attempt

This was the initial unpaired setup. Its negative examples omitted the audit finding and therefore did not test whether a corrected rule stays fixed under the same finding. Use `TRAINING_EVALUATION_REPORT_V2.md` and `trained_v2/metrics.json` as the authoritative result.

## Scope

This isolated experiment trained a TF-IDF/logistic-regression repair/no-change gate and an audited-action classifier, plus a nearest-case patch retriever. It does not make production changes and never applies retrieved patches.

## Data separation

- Training: 73 vetted repair examples across 29 schemes, plus 29 corrected-state no-change examples.
- Scope holdout: 17 repair examples across 8 unseen schemes, plus one corrected-state reverse case per scheme.
- Manual holdout: 13 untouched before/after pairs (26 cases). Manual-overlap schemes excluded from training: [].

## Results

- Scope repair/no-change gate: **9/25** (36.0%).
- Scope repair action classification: **58.8%**.
- Retrieved patch exact across all seven semantic fields: **1/17**.
- Retrieved patch field-level accuracy: **36.1%**.
- Manual reverse-case gate: **13/26** (50.0%).

## Reverse-case protocol

For each held-out repair, the positive case is the original extracted model with its audited finding; its paired reverse case is the corrected final model with no finding and must yield NO_CHANGE. The 13 manual before/after pairs were also held out from training. Their before states must yield REPAIR; corrected states must yield NO_CHANGE.

## Conclusion

This is a pilot only. The model is not integrated. A positive gate prediction does not itself fix a scheme; it only permits the nearest vetted patch candidate to be considered. Exact patch scores are the relevant test for whether the case retriever actually fixes held-out examples. Any false repair on a corrected reverse case is a safety failure. See metrics and per-case JSON for full details.
