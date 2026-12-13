# YojanaMitra AI Requirement Extraction — Stress Test Report

## 1. Test Configuration & Provenance
- **Isolation**: Fresh temporary SQLite database (`C:/Users/91994/AppData/Local/Temp/ym_stress_main_gwa214j0/stress.db`), `YM_DISABLE_QUEUE=1`, `YM_WARM_INDEX=0`. Production database and attribute registry were untouched.
- **Provider & Models**: `nvidia` (`nvidia/nemotron-3.5-super-vl-120b-a12b`) with automatic fallback to `nvidia_alt` (`nvidia/nemotron-3-ultra-550b-a55b`) when `GEMINI_API_KEY` is unset (`ymcore/llm.py`).
- **Extraction Version**: `ym-req-v2` (`ymcore/extraction.py`).
- **Field Limits**: `{"description": 8000, "eligibility": 20000, "exclusions": 6000, "benefits": 2000, "documents_required": 2500, "application_process": 2500, "target_audience": 500}`.
- **Dataset**: **30 schemes**, **169 ground-truth conditions** across Categories A–H (`{"A": 32, "B": 17, "C": 9, "D": 16, "E": 12, "F": 8, "G": 9, "H": 66}`).

---

## 2. Quantitative Accuracy Metrics

| Metric | Score | Ratio | Notes |
| :--- | :--- | :--- | :--- |
| **Condition Extraction Recall** | **72.8%** | 123 / 169 | 78.7% (133/169) if partial extractions included |
| **Extraction Precision** | **82.6%** | 123 / 149 | 149 extracted reqs; 12 inappropriate + 1 inverted + 10 partial |
| **Dynamic Attribute Coverage (Cat B)** | **82.4%** | 14 / 17 | Strong on standalone custom rules; failed on cross-domain reuse (`ST09`) |
| **Question Coverage** | **78.7%** | 133 / 169 | 21 missed, 2 dropped (`user_answerable=False`), 3 wrong-domain, 1 inverted |
| **Logical Accuracy (by scheme)** | **83.3%** | 25 / 30 | Failures in `ST15`, `ST16`, `ST20`, `ST24`, `ST29` |
| **Evidence Accuracy** | **100.0%** | 149 / 149 | Every saved requirement passed `Corpus.supports()` |
| **Completeness Accuracy (all mandatory)** | **53.3%** | 16 / 30 | Only 16/30 schemes accounted for every mandatory condition without loss |
| **False Negatives (Missed / Dropped)** | **23** | 21 + 2 | Mostly `ST29` truncation (17) + `ST15` OR drops (2) + `ST24` `NA` (2) |
| **False Positives / Wrong Mappings** | **13** | 1 + 12 | `ST20-C02` logic inversion + 12 wrong/self-assessed attributes |

---

## 3. Repeatability Results (10 Schemes × 3 Isolated Runs)
- **Requirement Count Consistency**: **9 / 10 (90%)** (`ST28`: `[23, 23, 0]` — failed on Run 3).
- **Attribute ID Consistency**: **6 / 10 (60%)** (`ST05`, `ST06`, `ST26`, `ST28` varied dynamic `x_*` names/types across runs).
- **Mandatory Flag Consistency**: **6 / 10 (60%)**.
- **Question Wording Consistency**: **7 / 10 (70%)**.
- **Failed Runs**: **1 / 30** (`ST28` Run 3 failed after 6 retries on `applies_when` / `logic` Pydantic validation).

---

## 4. Final Verdict (10 Questions Answered)

1. **Can the current AI reliably understand complete scheme eligibility guidelines?**  
   **Partially.** On clean, short schemes (`<= 10` conditions), it performs well. On long, nested, or nuanced schemes, completeness drops to **53.3% (16/30 schemes)**.
2. **Does it capture custom conditions absent from predefined attributes?**  
   **Yes (82.4% in Category B).** It reliably creates `x_*` `AttributeDefinition` rows with clear questions and types, though cross-scheme reuse can over-merge unrelated domains (`ST09` sea-fishing -> agriculture; `ST22` LPG -> electricity).
3. **Does it preserve AND/OR/NOT logic correctly?**  
   **Not reliably.** `ST15` dropped both `OR` alternatives, and `ST20-C02` suffered a 180° double-negative inversion (`negate=True` + `op="lte"`).
4. **Does it create meaningful questions for unknown requirements?**  
   **Usually yes for concrete custom facts**, but subjective/ambiguous conditions (`ST23–ST25`) are turned into self-assessed booleans, and `user_answerable=False` (`ST24`) silently skips questions while letting `NA` pass `all` logic.
5. **Can it miss conditions because of extraction limits or truncation?**  
   **Yes — confirmed.** `ST29` lost **17 of 21 conditions** when `FIELD_LIMITS["eligibility"] = 20000` truncated the bottom of the text.
6. **Can it incorrectly mark incomplete schemes as fully reviewed?**  
   **Yes — confirmed.** `ST29` had `notes.complete = False`, yet `extraction.combine()` (`ymcore/extraction.py:874-877`) hardcoded `"reviewed": True, "complete": True`.
7. **What percentage of mandatory conditions were correctly extracted?**  
   **72.6%** (`122 / 168` mandatory GT conditions; `123 / 169` overall).
8. **What percentage of schemes achieved complete condition coverage?**  
   **53.3%** (`16 / 30` schemes).
9. **What are the most serious failure patterns?**  
   (a) Double-negative `negate=True` + `lte` inversion (`ST20-C02`); (b) `combine()` masking `complete=False` on truncated schemes (`ST29`); (c) `user_answerable=False` evaluating as `NA` and allowing false `ELIGIBLE` (`ST24`); (d) cross-domain `x_*` attribute collision (`ST09`, `ST22`); (e) `applies_when` schema retries causing slowness/failures on complex schemes (`ST28`).
10. **Is the current extraction implementation sufficiently trustworthy for production eligibility matching?**  
    **Not without targeted fixes.** Before relying on it for authoritative eligibility verdicts, fix `combine()`'s `complete` masking, forbid `negate=True` with `lte`/`lt`/`gte`/`gt`, treat `user_answerable=False` on mandatory requirements as `UNKNOWN` (triggering `x_cond_*` fallback) rather than `NA`, and tighten `_relevant_dynamic()` domain matching.
