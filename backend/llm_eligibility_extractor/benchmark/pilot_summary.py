"""Collect pilot numbers from the run files (no hand-entered values): python benchmark/pilot_summary.py pilot2 pilot3 pilot4"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "output", "1.0.0_d8494a984b6a3092")
KEYS = ["condition_precision", "condition_recall", "condition_f1", "exclusion_recall", "exclusion_precision", "exception_recall",
        "standard_attribute_mapping", "custom_attribute_discovery", "operator_accuracy", "value_accuracy", "unit_accuracy",
        "negation_accuracy", "logic_tree_accuracy", "logic_structure_accuracy_found_conditions_only", "wrongly_eligible_rate_random_profiles", "evidence_correctness",
        "source_coverage", "condition_vs_noncondition_accuracy", "statement_label_accuracy", "unresolved_statement_rate"]


def fmt(v):
    if isinstance(v, dict):
        return "–" if v["value"] is None else f"{100 * v['value']:.1f}% ({v['numerator']}/{v['denominator']})"
    return "–" if v is None else f"{100 * v:.1f}%"


def main(runs):
    scores = {r: json.load(open(os.path.join(HERE, "results", f"{r}_score.json"), encoding="utf-8")) for r in runs}
    L = []
    for split in ("eval", "dev"):
        L += [f"### {split} split", "", "| Metric | " + " | ".join(runs) + " |", "|---" * (len(runs) + 1) + "|"]
        for k in KEYS:
            L.append(f"| {k.replace('_', ' ')} | " + " | ".join(fmt(scores[r][split].get(k)) for r in runs) + " |")
        L.append("")
    L += ["### Run status and measured usage", "", "| Run | Status | Calls / scheme | Input tok / scheme | Output tok / scheme | Model s / scheme | Reviewer: schemes with omissions found / omitted statements / left after gap |",
          "|---|---|---|---|---|---|---|"]
    for r in runs:
        q = json.load(open(os.path.join(OUT, r, "quality_report.json"), encoding="utf-8"))
        c = json.load(open(os.path.join(OUT, r, "cost_report.json"), encoding="utf-8"))["per_scheme"]
        rv = f"{q.get('independent_reviews_with_issues', '–')} / {q.get('reviewer_omissions_found', '–')} / {q.get('reviewer_omissions_left_after_gap', '–')}"
        L.append(f"| {r} | {q['status']} | {c['calls']:.1f} | {c['input_tokens']:,.0f} | {c['output_tokens']:,.0f} | {c['latency_s']:.0f} | {rv} |")
    print("\n".join(L))
    open(os.path.join(HERE, "results", "pilot_summary.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")


if __name__ == "__main__":
    main(sys.argv[1:])
