#!/usr/bin/env bash
# Full evaluation of one training round, identical for every round:
#   bash slm/run_eval.sh iter1 [checkpoint]
# 1) held-out synthetic tests  2) both benchmarks  3) existing scorer + E2E simulator (app venv)
set -euo pipefail
TAG="${1:?tag}"
CKPT="${2:-checkpoints/last.pt}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/slm"
export PYTHONIOENCODING=utf-8
.venv/Scripts/python eval_synth.py "$CKPT" | tee "runs/${TAG}_eval_synth.log"
latest=$(ls -t runs/eval_synth_step*.json | head -1)
cp "$latest" "runs/${TAG}_eval_synth.json"
.venv/Scripts/python bench.py "$CKPT" | tee "runs/${TAG}_bench.log"
cd "$ROOT"
./venv/Scripts/python -I slm/score_bench.py "$TAG"
for s in original extended; do
  ./venv/Scripts/python -I -c "
import json,sys
s=json.load(open('slm/runs/${TAG}_bench_$s.score.json',encoding='utf-8'))['metrics']
e=json.load(open('slm/runs/${TAG}_bench_$s.e2e.json',encoding='utf-8'))['total']
print('$s', {k:s[k] for k in ('mandatory_recall','semantic_correctness_of_extracted','logic_structural_correctness','negative_conditions','subjective_handling','question_coverage_or_unresolved')}, 'incomplete_marked_complete', len(s['incomplete_marked_complete']), 'E2E', e)"
done
