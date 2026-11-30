"""
Grade YM-SLM's benchmark output with the EXISTING overhaul scorer and E2E simulator (unchanged), exactly as the
NVIDIA pipeline's runs were graded. Run with the APP venv from the project root:

    venv\\Scripts\\python -I slm\\score_bench.py iter1

Copies slm/runs/bench_<set>.json to slm/runs/<tag>_bench_<set>.json and writes .score.json / .e2e.json next to it.
"""
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OV = os.path.join(ROOT, "stress_test", "overhaul")
SETS = {"original": (os.path.join(OV, "inputs", "ORIGINAL_GROUND_TRUTH.json"),
                     os.path.join(OV, "benchmark", "ORIGINAL_GT_SUPPLEMENT.json")),
        "extended": (os.path.join(OV, "benchmark", "EXTENDED_GROUND_TRUTH.json"), None)}

tag = sys.argv[1] if len(sys.argv) > 1 else "iter1"
for name, (gt, supp) in SETS.items():
    src = os.path.join(HERE, "runs", f"bench_{name}.json")
    base = os.path.join(HERE, "runs", f"{tag}_bench_{name}")
    shutil.copy2(src, base + ".json")
    extra = ["--supplement", supp] if supp else []
    for script, args in (("run_score.py", [gt, base + ".json", "--out", base + ".score.json"]),
                         ("run_e2e.py", [gt, base + ".json", base + ".e2e.json"])):
        with open(base + f".{script[4:-3]}.log", "w", encoding="utf-8") as log:
            rc = subprocess.run([sys.executable, "-I", os.path.join(OV, script)] + args + extra, cwd=ROOT,
                                stdout=log, stderr=subprocess.STDOUT).returncode
        print(f"{name} {script}: exit {rc}")
