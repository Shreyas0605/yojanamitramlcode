#!/usr/bin/env python3
"""Train/evaluate a strictly isolated repair triage + case-retrieval pilot.

This does not touch the production extractor. The model is deliberately limited
to identifying whether a repair is indicated and retrieving an audited patch
candidate; patch output is scored but never applied to production data.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import joblib
import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.pipeline import Pipeline

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = HERE / "repair_actions.jsonl"
OUT = HERE / "trained"
NO_CHANGE = "NO_CHANGE"
PATCH_FIELDS = ("attribute", "operator", "value", "negate", "kind", "mandatory", "applies_when")


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def read_jsonl(path: Path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def stable(value) -> str:
    if isinstance(value, dict):
        return " ".join(f"{k} {stable(value[k])}" for k in sorted(value))
    if isinstance(value, list):
        return " ".join(stable(v) for v in value)
    return str(value if value is not None else "")


def feature(row: dict, *, no_finding: bool = False, extraction_key: str = "initial_extraction") -> str:
    src = row.get("source_catalogue") or {}
    source = row.get("source_snapshot") or {}
    patch = row.get("target_patch") or {}
    before = patch.get("before") or {}
    finding = row.get("audit_finding") or {}
    return "\n".join((
        f"SCHEME {row.get('scheme_name', '')}",
        f"SOURCE {stable(src)} {stable(source)}",
        f"CURRENT EXTRACTION {stable(row.get(extraction_key) or {})}",
        "AUDIT FINDING none" if no_finding else f"AUDIT FINDING {finding.get('reason', '')}",
        "AUDIT EVIDENCE none" if no_finding else f"AUDIT EVIDENCE {finding.get('evidence', '')}",
        "RULE UNDER REVIEW none" if no_finding else f"RULE UNDER REVIEW {stable(before)}",
    ))


def current_noop_row(model: dict, source_catalogue: dict) -> dict:
    return {
        "scheme_id": model["scheme_id"], "scheme_name": model.get("scheme_name", ""),
        "source_catalogue": source_catalogue, "source_snapshot": model.get("source_text") or {},
        "final_extraction": {k: model.get(k) for k in ("logic", "requirements", "documents", "post_enrolment_or_procedural", "advisory_not_in_tree", "benefit_pathways", "attribute_dependencies", "summary") if k in model},
    }


def flat_rule(patch: dict) -> dict:
    return {k: patch.get(k) for k in PATCH_FIELDS}


def main():
    rows = read_jsonl(DATA)
    train_pos = [r for r in rows if r["split"] == "train_candidate"]
    test_pos = [r for r in rows if r["split"] == "holdout"]
    train_sids = {r["scheme_id"] for r in train_pos}
    holdout_sids = {r["scheme_id"] for r in test_pos}
    manual = read_jsonl(HERE / "manual_repair_holdout.jsonl")
    manual_sids = {r["scheme_id"] for r in manual}
    # Keep manual before/after cases entirely outside this training run.
    overlap_manual = train_sids & manual_sids
    train_pos = [r for r in train_pos if r["scheme_id"] not in manual_sids]
    train_sids = {r["scheme_id"] for r in train_pos}

    current = read_json(ROOT / "data/scope250/rules_250.json")["schemes"]
    current_by_id = {int(m["scheme_id"]): m for m in current}
    catalog = read_json(ROOT / "data/scope250/backups/pre_repair_20261203/rules_250.json")
    catalog_by_id = {int(m["scheme_id"]): m for m in catalog["schemes"]}
    # For each training scheme, its corrected final model is a verified NO_CHANGE
    # example. No scheme from either holdout is allowed into fitting.
    train_neg = []
    for sid in sorted(train_sids):
        model = current_by_id[sid]
        src = train_pos[0]["source_catalogue"] if False else None
        source_catalogue = next(r["source_catalogue"] for r in train_pos if r["scheme_id"] == sid)
        train_neg.append(current_noop_row(model, source_catalogue))

    X = [feature(r) for r in train_pos] + [feature(r, no_finding=True, extraction_key="final_extraction") for r in train_neg]
    y = ["REPAIR" for _ in train_pos] + [NO_CHANGE for _ in train_neg]
    gate = Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=1, max_features=50000, sublinear_tf=True)),
        ("classifier", LogisticRegression(C=1.0, class_weight="balanced", max_iter=3000, random_state=20261205)),
    ])
    gate.fit(X, y)

    # Separate action head is trained only on vetted repairs.
    action_model = Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=1, max_features=50000, sublinear_tf=True)),
        ("classifier", LogisticRegression(C=1.0, class_weight="balanced", max_iter=3000, random_state=20261205)),
    ])
    action_model.fit([feature(r) for r in train_pos], [r["target_patch"]["action"] for r in train_pos])

    X_test, y_test, test_rows = [], [], []
    for r in test_pos:
        X_test.append(feature(r)); y_test.append("REPAIR"); test_rows.append(("scope_holdout_before", r))
    for sid in sorted(holdout_sids):
        model = current_by_id[sid]
        sample = next(r for r in test_pos if r["scheme_id"] == sid)
        noop = current_noop_row(model, sample["source_catalogue"])
        X_test.append(feature(noop, no_finding=True, extraction_key="final_extraction")); y_test.append(NO_CHANGE)
        test_rows.append(("scope_reverse_after", noop))
    gate_preds = gate.predict(X_test).tolist()
    action_preds = action_model.predict([feature(r) for r in test_pos]).tolist()

    # Manual before/after pairs are an untouched reverse-case set, used only for
    # the repair/no-change gate, never for patch/action fitting.
    manual_X, manual_y, manual_kinds = [], [], []
    for row in manual:
        before = {
            "scheme_id": row["scheme_id"], "scheme_name": row.get("scheme_name", ""),
            "source_catalogue": row.get("source_catalogue") or {},
            "source_snapshot": row.get("source_catalogue") or {},
            "initial_extraction": row.get("before_extraction") or {},
            "audit_finding": {"reason": row.get("auditor_finding", ""), "evidence": ""},
            "target_patch": {},
        }
        after = {
            "scheme_id": row["scheme_id"], "scheme_name": row.get("scheme_name", ""),
            "source_catalogue": row.get("source_catalogue") or {},
            "source_snapshot": row.get("source_catalogue") or {},
            "final_extraction": row.get("corrected_extraction") or {},
        }
        manual_X.extend([feature(before), feature(after, no_finding=True, extraction_key="final_extraction")])
        manual_y.extend(["REPAIR", NO_CHANGE]); manual_kinds.extend(["manual_before", "manual_after"])
    manual_preds = gate.predict(manual_X).tolist()

    # Retrieval patch head: nearest vetted case, but abstain when the gate says
    # no-change. Evaluate exact semantic patch fields on unseen scheme repairs.
    train_patch_features = [feature(r) for r in train_pos]
    v = gate.named_steps["tfidf"].fit_transform([]) if False else None
    vectorizer = TfidfVectorizer(ngram_range=(1, 2), min_df=1, max_features=50000, sublinear_tf=True)
    train_matrix = vectorizer.fit_transform(train_patch_features)
    patch_results = []
    for i, row in enumerate(test_pos):
        q = vectorizer.transform([feature(row)])
        sims = cosine_similarity(q, train_matrix)[0]
        j = int(sims.argmax())
        candidate = train_pos[j]
        truth = flat_rule(row["target_patch"].get("after") or {})
        predicted = flat_rule(candidate["target_patch"].get("after") or {})
        matching = [k for k in PATCH_FIELDS if truth.get(k) == predicted.get(k)]
        patch_results.append({
            "example_id": row["example_id"], "scheme_id": row["scheme_id"],
            "gate_prediction": gate_preds[i], "expected_gate": "REPAIR",
            "predicted_action": action_preds[i], "expected_action": row["target_patch"]["action"],
            "action_correct": action_preds[i] == row["target_patch"]["action"],
            "retrieval_similarity": round(float(sims[j]), 4),
            "retrieved_example_id": candidate["example_id"],
            "target_fields_correct": matching, "target_field_count": len(matching),
            "target_fields_total": len(PATCH_FIELDS),
            "exact_patch_fields": len(matching) == len(PATCH_FIELDS),
            "retrieved_patch": candidate["target_patch"].get("after"),
            "gold_patch": row["target_patch"].get("after"),
        })

    scope_correct = sum(a == b for a, b in zip(gate_preds, y_test))
    manual_correct = sum(a == b for a, b in zip(manual_preds, manual_y))
    metrics = {
        "task": "pilot repair triage + nearest audited patch retrieval; isolated, not production-integrated",
        "python_sklearn_version": sklearn.__version__,
        "train_repair_examples": len(train_pos), "train_schemes": len(train_sids),
        "train_no_change_examples": len(train_neg), "manual_scheme_overlap_excluded_from_training": sorted(overlap_manual),
        "scope_holdout_repair_examples": len(test_pos), "scope_holdout_schemes": len(holdout_sids),
        "scope_holdout_reverse_no_change_examples": len(holdout_sids),
        "scope_gate_correct": scope_correct, "scope_gate_total": len(y_test),
        "scope_gate_accuracy": round(accuracy_score(y_test, gate_preds), 4),
        "scope_gate_confusion_labels": [NO_CHANGE, "REPAIR"],
        "scope_gate_confusion_matrix": confusion_matrix(y_test, gate_preds, labels=[NO_CHANGE, "REPAIR"]).tolist(),
        "scope_action_accuracy": round(accuracy_score([r["target_patch"]["action"] for r in test_pos], action_preds), 4),
        "scope_patch_exact_fields": sum(r["exact_patch_fields"] for r in patch_results),
        "scope_patch_total": len(patch_results),
        "scope_patch_field_accuracy": round(sum(r["target_field_count"] for r in patch_results) / (len(patch_results) * len(PATCH_FIELDS)), 4),
        "manual_reverse_pairs": len(manual), "manual_gate_correct": manual_correct,
        "manual_gate_total": len(manual_y), "manual_gate_accuracy": round(accuracy_score(manual_y, manual_preds), 4),
        "manual_gate_confusion_matrix": confusion_matrix(manual_y, manual_preds, labels=[NO_CHANGE, "REPAIR"]).tolist(),
        "scope_classification_report": classification_report(y_test, gate_preds, zero_division=0, output_dict=True),
        "manual_classification_report": classification_report(manual_y, manual_preds, zero_division=0, output_dict=True),
        "training_decision": "pilot only; no integration unless patch exactness and reverse-case safety meet predeclared criteria",
    }

    OUT.mkdir(parents=True, exist_ok=True)
    joblib.dump({"gate": gate, "action_model": action_model, "patch_vectorizer": vectorizer,
                 "training_example_ids": [r["example_id"] for r in train_pos],
                 "training_patch_rows": train_pos}, OUT / "repair_pilot.joblib")
    (OUT / "metrics.json").write_text(json.dumps(metrics, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (OUT / "scope_holdout_patch_results.json").write_text(json.dumps(patch_results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    reverse_rows = []
    for (kind, row), pred, expected in zip(test_rows, gate_preds, y_test):
        reverse_rows.append({"kind": kind, "scheme_id": row["scheme_id"], "expected": expected, "predicted": pred, "correct": pred == expected})
    for row, kind, expected, predicted in zip(manual, manual_kinds, manual_y, manual_preds):
        reverse_rows.append({"kind": kind, "scheme_id": row["scheme_id"], "expected": expected, "predicted": predicted, "correct": predicted == expected})
    (OUT / "reverse_case_results.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in reverse_rows), encoding="utf-8")

    report = [
        "# Repair-model pilot training and evaluation", "",
        "## Scope", "",
        "This isolated experiment trained a TF-IDF/logistic-regression repair/no-change gate and an audited-action classifier, plus a nearest-case patch retriever. It does not make production changes and never applies retrieved patches.", "",
        "## Data separation", "",
        f"- Training: {len(train_pos)} vetted repair examples across {len(train_sids)} schemes, plus {len(train_neg)} corrected-state no-change examples.",
        f"- Scope holdout: {len(test_pos)} repair examples across {len(holdout_sids)} unseen schemes, plus one corrected-state reverse case per scheme.",
        f"- Manual holdout: {len(manual)} untouched before/after pairs ({len(manual_y)} cases). Manual-overlap schemes excluded from training: {sorted(overlap_manual)}.", "",
        "## Results", "",
        f"- Scope repair/no-change gate: **{scope_correct}/{len(y_test)}** ({metrics['scope_gate_accuracy']:.1%}).",
        f"- Scope repair action classification: **{metrics['scope_action_accuracy']:.1%}**.",
        f"- Retrieved patch exact across all seven semantic fields: **{metrics['scope_patch_exact_fields']}/{len(patch_results)}**.",
        f"- Retrieved patch field-level accuracy: **{metrics['scope_patch_field_accuracy']:.1%}**.",
        f"- Manual reverse-case gate: **{manual_correct}/{len(manual_y)}** ({metrics['manual_gate_accuracy']:.1%}).", "",
        "## Reverse-case protocol", "",
        "For each held-out repair, the positive case is the original extracted model with its audited finding; its paired reverse case is the corrected final model with no finding and must yield NO_CHANGE. The 13 manual before/after pairs were also held out from training. Their before states must yield REPAIR; corrected states must yield NO_CHANGE.", "",
        "## Conclusion", "",
        "This is a pilot only. The model is not integrated. A positive gate prediction does not itself fix a scheme; it only permits the nearest vetted patch candidate to be considered. Exact patch scores are the relevant test for whether the case retriever actually fixes held-out examples. Any false repair on a corrected reverse case is a safety failure. See metrics and per-case JSON for full details.", "",
    ]
    (HERE / "TRAINING_EVALUATION_REPORT.md").write_text("\n".join(report), encoding="utf-8")
    print(json.dumps({k: metrics[k] for k in (
        "train_repair_examples", "train_schemes", "train_no_change_examples",
        "scope_holdout_repair_examples", "scope_gate_correct", "scope_gate_total",
        "scope_action_accuracy", "scope_patch_exact_fields", "scope_patch_total",
        "scope_patch_field_accuracy", "manual_reverse_pairs", "manual_gate_correct", "manual_gate_total",
        "manual_gate_accuracy", "manual_scheme_overlap_excluded_from_training",
    )}, indent=2))


if __name__ == "__main__":
    main()
