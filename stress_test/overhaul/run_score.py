"""Score a results file against a ground truth (+ optional supplement) with the behavioural scorer.

    python -I run_score.py GT.json RESULTS.json [--supplement SUPP.json] [--out SCORE.json] [--present-only]
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import extraction_scorer as scorer  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("gt")
ap.add_argument("results")
ap.add_argument("--supplement", default="")
ap.add_argument("--out", default="")
ap.add_argument("--present-only", action="store_true")
ap.add_argument("--quiet", action="store_true")
a = ap.parse_args()
sys.stdout.reconfigure(encoding="utf-8")
gt = json.load(open(a.gt, encoding="utf-8"))
res = json.load(open(a.results, encoding="utf-8"))
supp = json.load(open(a.supplement, encoding="utf-8")) if a.supplement else None
if a.present_only:
    have = {r["scheme_code"] for r in res["results"]}
    gt = {**gt, "schemes": [s for s in gt["schemes"] if s["scheme_code"] in have]}
out = scorer.score(gt, res, supp)
if a.out:
    json.dump(out, open(a.out, "w", encoding="utf-8"), indent=1, default=str)
m = out["metrics"]
print(json.dumps({k: (v["rate"] if isinstance(v, dict) and "rate" in v else v) for k, v in m.items()}, indent=1))
if not a.quiet:
    for cid, v in out["conditions"].items():
        if v["label"] not in ("correct", "fallback_ok", "document_listed"):
            print(f"{cid:9s} {v['label']:18s} {str(v.get('detail',''))[:80]:80s} | {v['source_text'][:60]}")
    for code, p in out["schemes"].items():
        lg = p.get("logic_structural")
        if lg and not lg["correct"]:
            print("STRUCT", code, json.dumps(lg["mismatches"][:2])[:400])
