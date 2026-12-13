#!/usr/bin/env python3
"""Grouped-CV model selection followed by a locked scheme-held-out test."""
from __future__ import annotations
import json
from pathlib import Path
import joblib, sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold, cross_val_predict
from sklearn.metrics import accuracy_score, balanced_accuracy_score, confusion_matrix
from sklearn.metrics.pairwise import cosine_similarity

HERE=Path(__file__).resolve().parent
OUT=HERE/"trained_v3"
CORE=("attribute","operator","value","negate","kind","mandatory","applies_when","evidence","subject","description","condition_text","exclusion_form")
def jl(p): return [json.loads(s) for s in p.read_text(encoding="utf-8").splitlines() if s.strip()]
def compact(x):
    if isinstance(x,dict): return " ".join(f"{k} {compact(x[k])}" for k in sorted(x))
    if isinstance(x,list): return " ".join(compact(y) for y in x)
    return str(x if x is not None else "")
def state_feature(row,state):
    p=row.get("target_patch") or {}; rule=p.get("before") if state=="before" else p.get("after")
    status=("missing rule before addition" if state=="before" and rule is None else
            "rule removed from eligibility" if state=="after" and rule is None else "rule present")
    f=row.get("audit_finding") or {}
    return "\n".join(("SCHEME "+str(row.get("scheme_name","")),"SOURCE EVIDENCE "+str(f.get("evidence","")),
        "AUDIT FINDING "+str(f.get("reason","")),"RULE STATUS "+status,"RULE "+compact(rule or {}),
        "PATCH RATIONALE "+str(p.get("rationale",""))))
def rule_core_exact(a,b): return all((a or {}).get(k)==(b or {}).get(k) for k in CORE)
def exact_patch(gold,got):
    gp, rp=gold["target_patch"],got["target_patch"]
    if gp["action"]!=rp["action"]: return False
    if gp.get("after") is None:
        return rp.get("after") is None and rule_core_exact(gp.get("before"),rp.get("before"))
    return rp.get("after") is not None and rule_core_exact(gp.get("after"),rp.get("after"))
def make_model(c, char_weight):
    features=[("word",TfidfVectorizer(ngram_range=(1,2),min_df=1,max_features=50000,sublinear_tf=True))]
    if char_weight:
        features.append(("char",TfidfVectorizer(analyzer="char_wb",ngram_range=(2,5),min_df=1,max_features=80000,sublinear_tf=True)))
    return Pipeline([("tfidf",FeatureUnion(features,transformer_weights={"word":1.0,"char":char_weight} if char_weight else None)),
                     ("classifier",LogisticRegression(C=c,class_weight="balanced",max_iter=4000,random_state=20261205))])
def main():
    allrows=jl(HERE/"repair_actions.jsonl")
    train=[r for r in allrows if r["split"]=="train_candidate"]
    hold=[r for r in allrows if r["split"]=="holdout"]
    manual=jl(HERE/"manual_repair_holdout.jsonl")
    X=[]; y=[]; groups=[]
    for r in train:
        X.extend([state_feature(r,"before"),state_feature(r,"after")]); y.extend(["REPAIR","NO_CHANGE"]); groups.extend([r["scheme_id"]]*2)
    cv=GroupKFold(n_splits=5)
    choices=[]
    for c in (0.1,1.0,10.0):
        for char_weight in (0.0,0.5,1.0):
            model=make_model(c,char_weight)
            pred=cross_val_predict(model,X,y,groups=groups,cv=cv,n_jobs=1)
            choices.append({"C":c,"char_weight":char_weight,"accuracy":round(accuracy_score(y,pred),4),
                            "balanced_accuracy":round(balanced_accuracy_score(y,pred),4),
                            "confusion_matrix":confusion_matrix(y,pred,labels=["NO_CHANGE","REPAIR"]).tolist()})
    # Selection uses only grouped folds over training schemes; conservative tie-break
    # prefers fewer false repairs (matrix row NO_CHANGE, col REPAIR).
    selected=max(choices,key=lambda q:(q["balanced_accuracy"],-q["confusion_matrix"][0][1],q["accuracy"]))
    model=make_model(selected["C"],selected["char_weight"]).fit(X,y)

    testX=[]; truth=[]; kinds=[]; caseids=[]
    for r in hold:
        testX.extend([state_feature(r,"before"),state_feature(r,"after")]); truth.extend(["REPAIR","NO_CHANGE"])
        kinds.extend(["scope_before","scope_after"]); caseids.extend([r["example_id"]]*2)
    manual_text=[]
    for r in manual:
        for label,key,kind in (("REPAIR","before_extraction","manual_before"),("NO_CHANGE","corrected_extraction","manual_after")):
            # The same saved auditor finding and source are presented on both sides.
            t="\n".join(("SCHEME "+str(r.get("scheme_name","")),"SOURCE EVIDENCE "+compact(r.get("source_catalogue") or {}),
                "AUDIT FINDING "+str(r.get("auditor_finding","")),"RULE STATUS full scheme state",
                "RULE "+compact(r.get(key) or {}),"PATCH RATIONALE "+str(r.get("auditor_finding",""))))
            testX.append(t); truth.append(label); kinds.append(kind); caseids.append("manual:"+str(r["scheme_id"]))
            manual_text.append((t,label,kind,r["scheme_id"]))
    pred=model.predict(testX).tolist(); nscope=len(hold)*2

    # Train action head on vetted repair examples only. This does not produce rule JSON.
    actionX=[state_feature(r,"before") for r in train]; actionY=[r["target_patch"]["action"] for r in train]
    action_model=make_model(selected["C"],selected["char_weight"]).fit(actionX,actionY)
    # Nearest patch uses the same word+char representation and strict field equality.
    patch_vec=make_model(selected["C"],selected["char_weight"]).named_steps["tfidf"]
    trainM=patch_vec.fit_transform(actionX)
    patch_rows=[]; acts=action_model.predict([state_feature(r,"before") for r in hold])
    for r,ap in zip(hold,acts):
        sims=cosine_similarity(patch_vec.transform([state_feature(r,"before")]),trainM)[0]
        j=int(sims.argmax()); src=train[j]
        patch_rows.append({"example_id":r["example_id"],"scheme_id":r["scheme_id"],"expected_action":r["target_patch"]["action"],
            "predicted_action":ap,"action_correct":ap==r["target_patch"]["action"],"retrieval_similarity":round(float(sims[j]),4),
            "retrieved_example_id":src["example_id"],"exact_patch":exact_patch(r,src),
            "gold_patch":r["target_patch"],"retrieved_patch":src["target_patch"]})
    reverse=[{"case_id":caseids[i],"kind":kinds[i],"expected":truth[i],"predicted":pred[i],"correct":truth[i]==pred[i]}
             for i in range(len(testX))]
    scope_pred,scope_truth=pred[:nscope],truth[:nscope]
    manual_pred,manual_truth=pred[nscope:],truth[nscope:]
    OUT.mkdir(parents=True,exist_ok=True)
    metrics={"task":"group-CV selected paired-state classifier plus exact audited-patch retrieval; isolated pilot",
        "sklearn":sklearn.__version__,"training_repairs":len(train),"training_schemes":len({r['scheme_id'] for r in train}),
        "paired_training_rows":len(X),"group_cv_folds":5,"cv_candidates":choices,"selected_cv_candidate":selected,
        "scope_holdout_repairs":len(hold),"scope_pairs_correct":sum(a==b for a,b in zip(scope_truth,scope_pred)),"scope_pairs_total":nscope,
        "scope_pair_accuracy":round(accuracy_score(scope_truth,scope_pred),4),
        "scope_confusion_matrix":confusion_matrix(scope_truth,scope_pred,labels=["NO_CHANGE","REPAIR"]).tolist(),
        "scope_repaired_state_false_positives":sum(1 for k,t,p in zip(kinds[:nscope],scope_truth,scope_pred) if k=="scope_after" and t=="NO_CHANGE" and p=="REPAIR"),
        "manual_pairs":len(manual),"manual_pair_correct":sum(a==b for a,b in zip(manual_truth,manual_pred)),"manual_pair_total":len(manual_truth),
        "manual_pair_accuracy":round(accuracy_score(manual_truth,manual_pred),4),
        "manual_confusion_matrix":confusion_matrix(manual_truth,manual_pred,labels=["NO_CHANGE","REPAIR"]).tolist(),
        "manual_corrected_state_false_positives":sum(1 for k,t,p in zip(kinds[nscope:],manual_truth,manual_pred) if k=="manual_after" and t=="NO_CHANGE" and p=="REPAIR"),
        "action_accuracy":round(accuracy_score([r['target_patch']['action'] for r in hold],acts),4),
        "exact_patch_retrieval":sum(x['exact_patch'] for x in patch_rows),"exact_patch_total":len(patch_rows),
        "decision":"no integration unless reverse-case safety and exact patch retrieval pass"}
    joblib.dump({"gate":model,"action_model":action_model,"training_scheme_ids":sorted({r["scheme_id"] for r in train}),
                 "training_example_ids":[r["example_id"] for r in train]},OUT/"repair_pilot.joblib")
    (OUT/"metrics.json").write_text(json.dumps(metrics,indent=2)+"\n",encoding="utf-8")
    (OUT/"reverse_case_results.jsonl").write_text("".join(json.dumps(r)+"\n" for r in reverse),encoding="utf-8")
    (OUT/"scope_holdout_patch_results.json").write_text(json.dumps(patch_rows,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    report=["# Robust repair-model pilot v3", "", "Training used five-fold GroupKFold by scheme; model and regularization selection used only the 29 training schemes. The eight-scheme holdout and 13 manual pairs were not used for selection.",
        f"",f"- Training: {len(train)} vetted repairs across {len({r['scheme_id'] for r in train})} schemes.",
        f"- Selected by grouped CV: `C={selected['C']}`, character n-gram weight `{selected['char_weight']}`; CV balanced accuracy {selected['balanced_accuracy']:.1%}.",
        f"- Scheme-held-out paired gate: {metrics['scope_pairs_correct']}/{nscope} ({metrics['scope_pair_accuracy']:.1%}); repaired-state false positives {metrics['scope_repaired_state_false_positives']}/{len(hold)}.",
        f"- Manual reverse pairs: {metrics['manual_pair_correct']}/{len(manual_truth)} ({metrics['manual_pair_accuracy']:.1%}); corrected-state false positives {metrics['manual_corrected_state_false_positives']}/{len(manual)}.",
        f"- Action accuracy: {metrics['action_accuracy']:.1%}; exact patch retrieval: {metrics['exact_patch_retrieval']}/{len(hold)}.",
        "", "Every reverse pair keeps the identical finding and compares the original vs corrected state. Exact patch matching checks all 12 rule fields, including evidence and description. The model only retrieves candidates; it does not apply them.",
        "", "Grouped CV selected model and exact holdout results are in `trained_v3/metrics.json`. This pilot is not production-safe unless all reverse states avoid false repairs and exact patch retrieval is independently validated.", ""]
    (HERE/"TRAINING_EVALUATION_REPORT_V3.md").write_text("\n".join(report),encoding="utf-8")
    print(json.dumps({k:metrics[k] for k in ("selected_cv_candidate","scope_pairs_correct","scope_pairs_total","scope_pair_accuracy","scope_repaired_state_false_positives","manual_pair_correct","manual_pair_total","manual_pair_accuracy","manual_corrected_state_false_positives","action_accuracy","exact_patch_retrieval","exact_patch_total")},indent=2))
if __name__=="__main__": main()
