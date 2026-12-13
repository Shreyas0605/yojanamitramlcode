# Robust repair-model pilot v3

Training used five-fold GroupKFold by scheme; model and regularization selection used only the 29 training schemes. The eight-scheme holdout and 13 manual pairs were not used for selection.

- Training: 73 vetted repairs across 29 schemes.
- Selected by grouped CV: `C=10.0`, character n-gram weight `1.0`; CV balanced accuracy 71.9%.
- Scheme-held-out paired gate: 25/34 (73.5%); repaired-state false positives 9/17.
- Manual reverse pairs: 13/26 (50.0%); corrected-state false positives 13/13.
- Action accuracy: 70.6%; exact patch retrieval: 0/17.

Every reverse pair keeps the identical finding and compares the original vs corrected state. Exact patch matching checks all 12 rule fields, including evidence and description. The model only retrieves candidates; it does not apply them.

Grouped CV selected model and exact holdout results are in `trained_v3/metrics.json`. This pilot is not production-safe unless all reverse states avoid false repairs and exact patch retrieval is independently validated.
