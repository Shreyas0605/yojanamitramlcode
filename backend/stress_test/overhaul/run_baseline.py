"""Recompute the original stress-test metrics from the raw JSON with the behavioural scorer.
Reads the ORIGINAL deliverables (never modifies them); writes BASELINE_RECOMPUTED.json."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import extraction_scorer as scorer  # noqa: E402

ST = os.path.dirname(HERE)
src = sys.argv[1] if len(sys.argv) > 1 else ST
gt = json.load(open(os.path.join(src, "EXTRACTION_GROUND_TRUTH.json"), encoding="utf-8"))
res = json.load(open(os.path.join(src, "EXTRACTION_RESULTS.json"), encoding="utf-8"))
supp_p = os.path.join(HERE, "benchmark", "ORIGINAL_GT_SUPPLEMENT.json")
supp = json.load(open(supp_p, encoding="utf-8")) if os.path.exists(supp_p) else None
out = scorer.score(gt, res, supp)
json.dump(out, open(os.path.join(HERE, "BASELINE_RECOMPUTED.json"), "w", encoding="utf-8"), indent=1, default=str)
sys.stdout.reconfigure(encoding="utf-8")
print(json.dumps(out["metrics"], indent=1))
for cid, v in out["conditions"].items():
    if v["label"] not in ("correct",):
        print(f"{cid:9s} {v['label']:18s} {v.get('detail','')[:70]:70s} | {v['source_text'][:60]}")
