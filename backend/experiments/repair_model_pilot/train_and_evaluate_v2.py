#!/usr/bin/env python3
"""Paired-state repair pilot: learn repair vs already-fixed, then test patches."""
from __future__ import annotations
import json
from pathlib import Path
import joblib, sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.pipeline import Pipeline

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE / "trained_v2"
CORE = ("attribute", "operator", "value", "negate", "kind", "mandatory", "applies_when",
        "evidence", "subject", "description", "condition_text", "exclusion_form")

def jl(p): return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
def js(p): return json.loads(p.read_text(encoding="utf-8-sig"))
def compact(x):
    if isinstance(x, dict): return " ".join(f"{k} {compact(x[k])}" for k in sorted(x))
    if isinstance(x, list): return " ".join(compact(y) for y in x)
    return str(x if x is not None else "")

def state_feature(row, state, is_reverse=False):
    patch = row.get("target_patch") or {}
    rule = patch.get("before") if state == "before" else patch.get("after")
    status = "missing rule before addition" if state == "before" and rule is None else (
        "rule removed from eligibility" if state == "after" and rule is None else "rule present")
    finding = row.get("audit_finding") or {}
    # The exact same finding and source are provided for both sides of the pair.
    # Only the audited rule state changes between REPAIR and NO_CHANGE.
    return "\n".join((
        "SCHEME " + str(row.get("scheme_name", "")),
        "SOURCE EVIDENCE " + str(finding.get("evidence", "")),
        "AUDIT FINDING " + str(finding.get("reason", "")),
        "RULE STATUS " + status,
        "RULE " + compact(rule or {}),
        "PATCH RATIONALE " + str(patch.get("rationale", "")),
    ))

def patch_equal(row, candidate):
    gold, got = row["target_patch"], candidate["target_patch"]
    if gold["action"] != got["action"]: return False
    want = gold.get("after")
    have = got.get("after")
    if want is None:
        return have is None and all((gold.get("before") or {}).get(k) == (got.get("before") or {}).get(k) for k in CORE)
    return have is not None and all(want.get(k) == have.get(k) for k in CORE)

def main():
    rows = jl(HERE / "repair_actions.jsonl")
    train = [r for r in rows if r["split"] == "train_candidate"]
    held = [r for r in rows if r["split"] == "holdout"]
    manual = jl(HERE / "manual_repair_holdout.jsonl")
    # Paired training: each audited pre-state is REPAIR, its recorded corrected
    # rule state under the same audit/source is NO_CHANGE.
    X, y = [], []
    for r in train:
        X.extend([state_feature(r, "before"), state_feature(r, "after", True)])
        y.extend(["REPAIR", "NO_CHANGE"])
    gate = Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=1, max_features=50000, sublinear_tf=True)),
        ("classifier", LogisticRegression(C=1.0, class_weight="balanced", max_iter=3000, random_state=20261205)),
    ]).fit(X, y)

    action_model = Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=1, max_features=50000, sublinear_tf=True)),
        ("classifier", LogisticRegression(C=1.0, class_weight="balanced", max_iter=3000, random_state=20261205)),
    ]).fit([state_feature(r, "before") for r in train], [r["target_patch"]["action"] for r in train])

    # Scope held-out reverse pairs: same finding, before vs corrected rule.
    testX, expected, kinds, ids = [], [], [], []
    for r in held:
        testX.extend([state_feature(r, "before"), state_feature(r, "after", True)])
        expected.extend(["REPAIR", "NO_CHANGE"])
        kinds.extend(["scope_before", "scope_after"]); ids.extend([r["example_id"], r["example_id"]])

    # Manual review pairs have no per-rule patch record, so use full before/after
    # payload as the reviewed state and retain the auditor's exact finding.
    manual_states = []
    for r in manual:
        source = compact(r.get("source_catalogue") or {})
        note = r.get("auditor_finding", "")
        for label, payload, kind in (("REPAIR", r.get("before_extraction") or {}, "manual_before"),
                                     ("NO_CHANGE", r.get("corrected_extraction") or {}, "manual_after")):
            text = "\n".join(("SCHEME " + str(r.get("scheme_name", "")), "SOURCE EVIDENCE " + source,
                               "AUDIT FINDING " + note, "RULE STATUS full scheme state", "RULE " + compact(payload),
                               "PATCH RATIONALE " + note))
            testX.append(text); expected.append(label); kinds.append(kind); ids.append("manual:" + str(r["scheme_id"]))
            manual_states.append((label, text, kind, r["scheme_id"]))

    pred = gate.predict(testX).tolist()
    scope_n = len(held) * 2
    scope_acc = accuracy_score(expected[:scope_n], pred[:scope_n]) if scope_n else 0
    manual_acc = accuracy_score(expected[scope_n:], pred[scope_n:]) if manual else 0

    # Nearest audited patch retrieval on the 17 unseen repairs. This is scored
    # against target semantic fields; no retrieved patch is applied.
    v = TfidfVectorizer(ngram_range=(1, 2), min_df=1, max_features=50000, sublinear_tf=True)
    train_text = [state_feature(r, "before") for r in train]
    train_mat = v.fit_transform(train_text)
    action_preds = action_model.predict([state_feature(r, "before") for r in held]).tolist()
    patch_rows = []
    for r, action_pred in zip(held, action_preds):
        sims = cosine_similarity(v.transform([state_feature(r, "before")]), train_mat)[0]
        j = int(sims.argmax()); candidate = train[j]
        patch_rows.append({"example_id": r["example_id"], "scheme_id": r["scheme_id"],
                           "expected_action": r["target_patch"]["action"], "predicted_action": action_pred,
                           "action_correct": action_pred == r["target_patch"]["action"],
                           "nearest_similarity": round(float(sims[j]), 4), "retrieved_example_id": candidate["example_id"],
                           "patch_exact": patch_equal(r, candidate),
                           "gold_target_patch": r["target_patch"], "retrieved_target_patch": candidate["target_patch"]})

    reverse = [{"case_id": ids[i], "kind": kinds[i], "expected": expected[i], "predicted": pred[i], "correct": expected[i] == pred[i]}
               for i in range(len(testX))]
    OUT.mkdir(parents=True, exist_ok=True)
    metrics = {
        "task": "paired-state repair/no-change classifier plus nearest audited patch retrieval; isolated pilot",
        "sklearn": sklearn.__version__, "train_repairs": len(train), "train_schemes": len({r['scheme_id'] for r in train}),
        "paired_training_rows": len(X), "scope_holdout_repairs": len(held), "scope_reverse_pairs": len(held),
        "scope_pair_accuracy": round(scope_acc, 4), "scope_pair_correct": int(sum(a == b for a,b in zip(expected[:scope_n],pred[:scope_n]))),
        "scope_pair_total": scope_n, "scope_confusion_matrix_labels": ["NO_CHANGE", "REPAIR"],
        "scope_confusion_matrix": confusion_matrix(expected[:scope_n], pred[:scope_n], labels=["NO_CHANGE","REPAIR"]).tolist(),
        "manual_reverse_pairs": len(manual), "manual_pair_accuracy": round(manual_acc, 4),
        "manual_pair_correct": int(sum(a == b for a,b in zip(expected[scope_n:],pred[scope_n:]))),
        "manual_pair_total": len(manual)*2,
        "manual_confusion_matrix": confusion_matrix(expected[scope_n:], pred[scope_n:], labels=["NO_CHANGE","REPAIR"]).tolist(),
        "scope_action_accuracy": round(accuracy_score([r['target_patch']['action'] for r in held], action_preds), 4),
        "retrieved_patch_exact": sum(x['patch_exact'] for x in patch_rows), "retrieved_patch_total": len(patch_rows),
        "training_decision": "not safe to integrate unless the held-out pair and exact patch gates pass",
    }
    joblib.dump({"gate": gate, "action_model": action_model, "patch_vectorizer": v,
                 "training_example_ids": [r["example_id"] for r in train]}, OUT / "repair_pilot.joblib")
    (OUT / "metrics.json").write_text(json.dumps(metrics, indent=2)+"\n", encoding="utf-8")
    (OUT / "reverse_case_results.jsonl").write_text("".join(json.dumps(r)+"\n" for r in reverse), encoding="utf-8")
    (OUT / "scope_holdout_patch_results.json").write_text(json.dumps(patch_rows, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
    report = ["# Repair model pilot v2: paired reversal evaluation", "",
              "The first setup used no-finding negative examples and did not test the same issue before and after correction. This run fixes that: every validated training patch contributes a before-state REPAIR example and its recorded corrected state under the same source/finding as NO_CHANGE.", "",
              f"- Training: {len(train)} patches across {len({r['scheme_id'] for r in train})} schemes; {len(X)} paired examples.",
              f"- Unseen scope holdout: {len(held)} repair pairs; gate correct {metrics['scope_pair_correct']}/{scope_n} ({scope_acc:.1%}).",
              f"- Manual reverse holdout: {len(manual)} pairs; gate correct {metrics['manual_pair_correct']}/{len(manual)*2} ({manual_acc:.1%}).",
              f"- Unseen action-class accuracy: {metrics['scope_action_accuracy']:.1%}.",
              f"- Nearest retrieved patch exact: {metrics['retrieved_patch_exact']}/{metrics['retrieved_patch_total']}.", "",
              f"Reverse tests keep the same audit finding and compare pre-repair vs corrected state. No patch was applied. A retrieved patch is considered exact only when its action and all {len(CORE)} core target fields (or, for removals, all {len(CORE)} precondition fields) match the held-out audited repair.", "",
              "Decision: pilot only. Exact per-case outputs are in scope_holdout_patch_results.json and reverse_case_results.jsonl. No production integration is justified unless these metrics pass the project’s safety bar.", ""]
    (HERE / "TRAINING_EVALUATION_REPORT_V2.md").write_text("\n".join(report), encoding="utf-8")
    print(json.dumps(metrics, indent=2))

if __name__ == "__main__": main()
