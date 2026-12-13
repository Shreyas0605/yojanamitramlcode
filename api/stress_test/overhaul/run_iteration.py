"""
One full test iteration, reproducibly:

    python -I stress_test/overhaul/run_iteration.py iter5 [--workers 4] [--only original|extended]

  1. live extraction of both benchmarks in fresh temporary databases (run_benchmark.py)
  2. a retry pass for schemes deferred by provider outages (merged into the same results file)
  3. behavioural scoring against the immutable ground truth (run_score.py)
  4. end-to-end simulated applicants through the real pipeline (run_e2e.py)
  5. ITERATION_METRICS.md / .json (aggregate.py)
"""
import argparse
import json
import os
import subprocess
import sys

# the metrics table contains non-ASCII characters (→); Windows redirects stdout as cp1252
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
PY = sys.executable
SETS = {
    "original": (os.path.join(HERE, "inputs", "ORIGINAL_GROUND_TRUTH.json"),
                 os.path.join(HERE, "benchmark", "ORIGINAL_GT_SUPPLEMENT.json")),
    "extended": (os.path.join(HERE, "benchmark", "EXTENDED_GROUND_TRUTH.json"), None),
}

ap = argparse.ArgumentParser()
ap.add_argument("name")
ap.add_argument("--workers", type=int, default=4)
ap.add_argument("--only", default="")
ap.add_argument("--skip-extract", action="store_true")
a = ap.parse_args()


def run(args, log):
    with open(log, "w", encoding="utf-8") as fh:
        return subprocess.run([PY, "-I"] + args, cwd=ROOT, stdout=fh, stderr=subprocess.STDOUT).returncode


commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
for key, (gt, supp) in SETS.items():
    if a.only and key != a.only:
        continue
    base = os.path.join(HERE, "runs", f"{a.name}_{key}")
    if not a.skip_extract:
        run([os.path.join(HERE, "run_benchmark.py"), gt, base + ".json", "--workers", str(a.workers)], base + ".log")
        res = json.load(open(base + ".json", encoding="utf-8"))
        # provider outages: schemes deferred, or stored incomplete only because verification could not run
        deferred = [r["scheme_code"] for r in res["results"] if r["status"] == "deferred" or (
            r["status"] == "incomplete" and any("verification could not be completed" in x
                                                for x in (r.get("notes") or {}).get("incomplete_reasons", [])))]
        if deferred:
            run([os.path.join(HERE, "run_benchmark.py"), gt, base + ".retry.json", "--workers", "2",
                 "--codes", ",".join(deferred)], base + ".retry.log")
            retry = {r["scheme_code"]: r for r in json.load(open(base + ".retry.json", encoding="utf-8"))["results"]}
            res["results"] = [retry.get(r["scheme_code"], r) for r in res["results"]]
            res["meta"]["retried_deferred"] = deferred
            res["meta"]["deferred_count"] = sum(1 for r in res["results"] if r["status"] == "deferred")
        res["meta"]["commit"] = commit
        json.dump(res, open(base + ".json", "w", encoding="utf-8"), indent=1, default=str)
    score_args = [os.path.join(HERE, "run_score.py"), gt, base + ".json", "--out", base + ".score.json"]
    e2e_args = [os.path.join(HERE, "run_e2e.py"), gt, base + ".json", base + ".e2e.json"]
    if supp:
        score_args += ["--supplement", supp]
        e2e_args += ["--supplement", supp]
    run(score_args, base + ".score.log")
    run(e2e_args, base + ".e2e.log")
run([os.path.join(HERE, "aggregate.py")], os.path.join(HERE, "runs", f"{a.name}.aggregate.log"))
print(open(os.path.join(HERE, "ITERATION_METRICS.md"), encoding="utf-8").read())
