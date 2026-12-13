"""
Run YM-SLM on the two YojanaMitra benchmarks (identical inputs to the NVIDIA pipeline's runs) and write
results files in the run_benchmark.py format, so the EXISTING scorer and E2E simulator grade it unchanged:

    python bench.py [checkpoints/last.pt]                       (slm venv)
    then, with the app venv, from the project root:
    python -I stress_test/overhaul/run_score.py <GT> slm/runs/bench_<set>.json --out slm/runs/bench_<set>.score.json [--supplement ...]
    python -I stress_test/overhaul/run_e2e.py   <GT> slm/runs/bench_<set>.json slm/runs/bench_<set>.e2e.json [--supplement ...]
"""
from __future__ import annotations

import json
import os
import sys
import time

from infer import VERSION, Extractor

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    ckpt = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "checkpoints", "last.pt")
    ex = Extractor(ckpt)
    for tag in ("original", "extended"):
        rows = [json.loads(x) for x in open(os.path.join(HERE, "data", f"bench_{tag}_units.jsonl"), encoding="utf-8")]
        results, t_all = [], time.time()
        for r in rows:
            t0 = time.time()
            rs = ex.requirement_set(r["units"], only_candidates=True)
            results.append({"scheme_code": r["scheme_code"], "scheme_id": None, "name": r["name"],
                            "elapsed_s": round(time.time() - t0, 2), "status": rs["status"], "provider": "slm",
                            "model": f"{VERSION}@step{ex.step}", "error": None, "text_hash": "", "notes": rs["notes"],
                            "requirements": rs["requirements"], "logic": rs["logic"], "documents": [], "summary": "",
                            "combined_reviewed": False, "combined_complete": rs["status"] == "ok",
                            "dynamic_attributes_created": [], "eval_status_empty_profile": None,
                            "eval_reason_empty_profile": None, "unresolved_count": None, "questions_generated": [],
                            "unit_predictions": rs["unit_predictions"]})
        st = [x["status"] for x in results]
        meta = {"extraction_version": VERSION, "total_schemes": len(results), "ok_count": st.count("ok"),
                "incomplete_count": st.count("incomplete"), "failed_count": 0, "deferred_count": 0,
                "provider_order": "YM-SLM (local weights, no external AI API)", "checkpoint": os.path.basename(ckpt),
                "step": ex.step, "min_conf": ex.min_conf, "elapsed_s": round(time.time() - t_all, 1)}
        out = os.path.join(HERE, "runs", f"bench_{tag}.json")
        json.dump({"meta": meta, "results": results}, open(out, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        print(f"{tag}: {len(results)} schemes, {meta['ok_count']} complete, {meta['incomplete_count']} review required, "
              f"{meta['elapsed_s']}s -> {out}")


if __name__ == "__main__":
    main()
