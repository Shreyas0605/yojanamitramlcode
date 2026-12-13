# Independent Review Package — Pipeline Hardening

This package is for independent verification. Do not accept the claims below without running
the commands. The prior implementation report was **not** independently verified by the author
of this package; the results below were produced in this working tree.

## 1. Architecture changes

- `scripts/scope250/pipeline_hardening.py` — new reusable layer:
  - `extract_statements()`: stable `SourceStatement` inventory (id, section, index, exact text,
    normalized hash, classification, reason, compound flags).
  - `classify_statement()`: eligibility / exclusion / conditional / relaxation / document /
    procedure / benefit / benefit-restriction / allocation / administrative / advisory.
  - `check_semantics()`: entity identity, threshold-in-boolean, threshold/evidence, units,
    scope, type/operator and exclusion-framing checks.
  - `associate_evidence()`: exact-first, ambiguity-aware, section-level fallback, stable ids.
  - 8-layer validation (`analyze_scheme`), confidence model, review queue, exception
    dispositioning, report generation.
- `scripts/scope250/build_validation.py` — `_locate_statement()` exact-match-first (fixed 193 R4).
- `scripts/scope250/repairs.py` — explicit, source-linked overrides only; two newly discovered
  defects fixed (s271 R5, s264 R5/R7) plus `conversion` metadata support.
- `scripts/scope250/final_logic_review.py` — artifact now embeds `pipeline_validation`,
  `confidence`, `review_queue`, `exception_dispositions`, and 14 integrity checks.
- `tests/test_pipeline_hardening.py` — 24 adversarial/systemic tests.
- `docs/SCHEME_PIPELINE_GUIDE.md` — future-scheme procedure.

## 2. Root causes addressed

1. Fuzzy evidence selection over boilerplate (S193 R4) → exact-first + ambiguity flag.
2. Attribute reuse by vague similarity → entity/type/unit/scope/polarity checks.
3. Numeric thresholds in boolean names → detector + numeric proposals.
4. Monthly/annual and months/years unit errors → detector + `conversion` metadata.
5. Benefit/procedure/allocation leakage into eligibility → general classifier + moved rules.
6. Relaxations extracted but not executed → conditional alternative pathways.
7. Compound conditions flattened → compound detector; no flattening.
8. Duplicate requirements/attributes → dedup detectors.
9. Missing qualifiers (duration/category) → detectors + review proposals.
10. Unrepresented source statements → statement inventory + coverage matcher.
11. Lifecycle statements treated as eligibility → lifecycle layer + documented disposition.
12. Scheme-specific patch script as sole safeguard → reusable mechanisms + adversarial tests.

Full narrative: `data/scope250/ROOT_CAUSE_AND_PIPELINE_HARDENING_REPORT.md`.

## 3. How the 87 exceptions were dispositioned

`data/scope250/EXCEPTION_RESOLUTION_250.json` preserves all 87 original entries.

| Disposition | Count |
|---|---:|
| review_required (proposal recorded) | 48 |
| resolved_as_non_eligibility | 27 |
| documented_lifecycle | 10 |
| resolved_derived_threshold | 1 |
| resolved_by_repair | 1 |

No entry was dropped. Ambiguous cases were not marked resolved.

## 4. Scheme-specific overrides retained

`repairs.py` remains as explicit, source-linked overrides (9 added requirements, 57 semantic
repairs, 32 moved, 3 advisory). Systemic classes are now independently detected by the pipeline;
overrides are retained where the source itself needs a unique reading (s4 NRI nuance, s97
concurrent employment, s92 rank/category coupling, s122 truncated table, s134 urban/rural
marks, s150 final-semester marks, s154 benefit-slab age). Each override has a reason/status and
regression coverage.

## 5. Files modified / added

- Modified: `scripts/scope250/build_validation.py`, `scripts/scope250/repairs.py`,
  `scripts/scope250/final_logic_review.py`, `scripts/scope250/exceptions.py` (earlier task).
- Added: `scripts/scope250/pipeline_hardening.py`, `tests/test_pipeline_hardening.py`,
  `docs/SCHEME_PIPELINE_GUIDE.md`, and generated artifacts listed in §6.
- Regenerated: `data/scope250/rules_250.json`, `attributes_250.json`, `validation_250.json`,
  `traceability_250.json`, audit markdown/json, `pipeline_validation_250.json`,
  `EXCEPTION_RESOLUTION_250.json`, `FINAL_LOGIC_REVIEW_250.json`, reports.
- DB: 3 new attribute definitions registered (idempotent; `.db.scope250.bak` backup).

## 6. Artifacts

- `data/scope250/FINAL_LOGIC_REVIEW_250.json` (14/14 integrity checks)
- `data/scope250/EXCEPTION_RESOLUTION_250.json`
- `data/scope250/pipeline_validation_250.json`
- `data/scope250/PIPELINE_VALIDATION_REPORT.md`
- `data/scope250/ROOT_CAUSE_AND_PIPELINE_HARDENING_REPORT.md`
- `docs/SCHEME_PIPELINE_GUIDE.md`

## 7. Reported results (verify independently)

- Full pytest: 154 passed, 0 failed.
- Scope-250 acceptance (`verify.py`): 31/31.
- Engine eligibility cases: 5765/5765.
- Artifact integrity: 14/14, including eligibility + procedural = traceability (1519+64=1583).
- Pipeline: 0 blocked; confidence high 56, medium 194; review queue 423 entries.
- 250 schemes, catalogue order preserved.

## 8. Exact commands

```bash
# tests (full)
python -X utf8 -m pytest tests/ -q

# scope acceptance
cd scripts/scope250 && python -X utf8 verify.py

# rebuild (read-only DB registry; writes data/scope250)
python -X utf8 scripts/scope250/build_validation.py

# register new attributes (idempotent; backs up DB)
python -X utf8 scripts/scope250/custom_registry.py --register

# audits
cd scripts/scope250
python -X utf8 semantic_audit.py
python -X utf8 specificity.py
python -X utf8 lifecycle.py
python -X utf8 exceptions.py
python -X utf8 report.py

# pipeline hardening + reports
cd ../.. && python -X utf8 scripts/scope250/pipeline_hardening.py

# final artifact
python -X utf8 scripts/scope250/final_logic_review.py
```

## 9. What to scrutinise

- The 194 medium-confidence schemes are driven by unrepresented source statements and
  boolean-encoded thresholds; these are review pointers, not proof of correctness.
- 48 exceptions remain `review_required`; inspect proposals in the resolution file.
- The classifier is cue-based. High-precision cues were tuned to avoid blocking on
  classification uncertainty; check for remaining false negatives.
- `repairs.py` still exists. Confirm the retained overrides are genuinely source-driven and
  that the general detectors would catch their defect class in a new scheme.
