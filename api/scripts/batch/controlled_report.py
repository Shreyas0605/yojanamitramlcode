"""Controlled batch comparison: fresh NVIDIA extraction vs first-250 AI baseline.

Read-only analysis of the generated controlled scope. Writes CONTROLLED_REPORT.md / .json.
"""
from __future__ import annotations

import argparse
import gzip
import json
import re
import sqlite3
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "scope250"))

from ymcore import attributes as A  # noqa: E402
from ymcore import logic as L  # noqa: E402
import build_validation as BV  # noqa: E402
import pipeline_hardening as PH  # noqa: E402

THRESHOLD_ATTRS = {"age", "gender", "social_category", "annual_family_income", "annual_income",
                   "disability_percentage", "exam_percentage", "land_size_acres", "income_slab"}


def load_json(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def tree_shape(node):
    out = {"all": 0, "any": 0, "max_depth": 0}
    def walk(n, d):
        if isinstance(n, str) or not isinstance(n, dict):
            out["max_depth"] = max(out["max_depth"], d); return
        if "req" in n:
            out["max_depth"] = max(out["max_depth"], d); return
        out[n.get("op", "all")] = out.get(n.get("op", "all"), 0) + 1
        for it in n.get("items") or []:
            walk(it, d + 1)
    if node:
        walk(node, 0)
    return out


def req_metrics(rules, recs):
    reqs = [rq for s in rules.values() for rq in s["requirements"].values()]
    n = len(reqs)
    verb = sum(1 for rq in reqs if rq.get("attribute") in ("__condition__", "__unverified__"))
    mapped = sum(1 for rq in reqs if rq.get("attribute_class") in
                 ("standard", "existing_registry", "existing_custom", "new_custom"))
    classes = Counter(rq.get("attribute_class") for rq in reqs)
    exclusions = sum(1 for rq in reqs if rq.get("kind") == "exclusion" or rq.get("negate"))
    relax = sum(1 for rq in reqs if rq.get("relaxation"))
    conditional = sum(1 for rq in reqs if rq.get("applies_when"))
    ev = Counter()
    ambiguous = 0
    for s in rules.values():
        rec = recs.get(s["scheme_id"], {})
        for rq in s["requirements"].values():
            a = PH.associate_evidence(rec, rq.get("evidence") or "")
            ev[a["method"]] += 1
            ambiguous += int(a["ambiguous"])
    return {"requirements": n, "verbatim": verb, "verbatim_pct": round(100*verb/max(1,n),1),
            "mapped": mapped, "mapped_pct": round(100*mapped/max(1,n),1),
            "attribute_classes": dict(classes), "exclusions": exclusions,
            "relaxations": relax, "conditional": conditional,
            "evidence_methods": dict(ev), "evidence_ambiguous": ambiguous}


def threshold_metrics(rules):
    rows = []
    for s in rules.values():
        for rid, rq in s["requirements"].items():
            aid = A.REGISTRY.resolve(rq.get("attribute") or "")
            if aid not in THRESHOLD_ATTRS:
                continue
            op, val, ev = rq.get("operator"), rq.get("value"), rq.get("evidence") or ""
            numeric_ok = None
            if isinstance(val, (int, float)) and not isinstance(val, bool):
                numeric_ok = bool(rq.get("relaxation") or rq.get("conversion")
                                  or BV._value_in_text(val, ev))
            elif isinstance(val, list):
                numeric_ok = all(not isinstance(v, (int, float)) or rq.get("relaxation")
                                 or BV._value_in_text(v, ev) for v in val)
            rows.append({"scheme_id": s["scheme_id"], "rule_id": rid, "attribute": aid,
                         "operator": op, "value": val, "negate": rq.get("negate"),
                         "applies_when": rq.get("applies_when"), "threshold_in_evidence": numeric_ok,
                         "evidence": ev[:200]})
    return rows


def logic_metrics(rules, val):
    shapes = {sid: tree_shape(s["logic"]) for sid, s in rules.items()}
    mandatory_missing = []
    contradictions = []
    for sid, s in rules.items():
        ids = set(L.tree_requirement_ids(s["logic"]))
        for rid, rq in s["requirements"].items():
            if rq.get("mandatory") and rid not in ids:
                mandatory_missing.append((sid, rid))
        for c in (val.get(str(sid)) or {}).get("logic_conflicts") or []:
            contradictions.append((sid, c.get("type")))
    return {"tree_shapes": shapes,
            "total_all_nodes": sum(x["all"] for x in shapes.values()),
            "total_any_nodes": sum(x["any"] for x in shapes.values()),
            "mandatory_missing": mandatory_missing, "logic_conflicts": contradictions}


def gate_metrics(pv):
    conf = Counter(s["confidence"]["label"] for s in pv.values())
    return {"confidence": dict(conf),
            "structurally_valid": sum(1 for s in pv.values() if s["confidence"].get("structural_pass")),
            "semantically_verified": sum(1 for s in pv.values() if s["confidence"].get("semantic_verified")),
            "publishable": sum(1 for s in pv.values() if s["confidence"].get("publishable")),
            "blocked": sum(1 for s in pv.values() if s["confidence"]["label"] == "blocked"),
            "review_queue": sum(len(s["review_queue"]) for s in pv.values()),
            "review_codes": dict(Counter(i["issue"] for s in pv.values() for i in s["review_queue"]))}


def baseline_ai_metrics(rules):
    groups = defaultdict(list)
    for s in rules.values():
        groups[s.get("source_method")].append(s)
    out = {}
    for method, schemes in groups.items():
        reqs = [rq for s in schemes for rq in s["requirements"].values()]
        verb = sum(1 for rq in reqs if rq.get("attribute") in ("__condition__", "__unverified__"))
        mapped = sum(1 for rq in reqs if rq.get("attribute_class") in
                     ("standard", "existing_registry", "existing_custom", "new_custom"))
        out[method] = {"schemes": len(schemes), "requirements": len(reqs),
                       "verbatim_pct": round(100*verb/max(1,len(reqs)),1),
                       "mapped_pct": round(100*mapped/max(1,len(reqs)),1)}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--controlled", required=True)
    ap.add_argument("--start", type=int, default=251)
    ap.add_argument("--end", type=int, default=255)
    ap.add_argument("--baseline", default="data/scope250")
    args = ap.parse_args()
    cdir = Path(args.controlled)
    rules = {s["scheme_id"]: s for s in load_json(cdir / "rules_250.json")["schemes"]}
    val = load_json(cdir / "validation_250.json")["schemes"]
    pv = load_json(cdir / "pipeline_validation_250.json")["schemes"]
    with gzip.open(ROOT / "data" / "scheme_catalog.json.gz", "rt", encoding="utf-8") as f:
        recs = {s["id"]: s for s in json.load(f)["schemes"][args.start - 1:args.end]}
    ledger = {}
    lp = cdir / "llm_missing" / "_ledger.json"
    if lp.exists():
        ledger = load_json(lp)
    base_rules = {s["scheme_id"]: s for s in load_json(Path(args.baseline) / "rules_250.json")["schemes"]}
    base_pv = load_json(Path(args.baseline) / "pipeline_validation_250.json")["schemes"]

    m = req_metrics(rules, recs)
    thr = threshold_metrics(rules)
    logic = logic_metrics(rules, val)
    gate = gate_metrics(pv)
    baseline = baseline_ai_metrics(base_rules)
    base_gate = gate_metrics(base_pv)

    # per-scheme extraction provenance
    per = []
    for sid, s in sorted(rules.items(), key=lambda kv: kv[1]["catalogue_order"]):
        led = ledger.get(str(sid), {})
        rq = list(s["requirements"].values())
        verb = sum(1 for r in rq if r.get("attribute") in ("__condition__", "__unverified__"))
        mapped = sum(1 for r in rq if r.get("attribute_class") in
                     ("standard", "existing_registry", "existing_custom", "new_custom"))
        per.append({"scheme_id": sid, "scheme_name": s["scheme_name"],
                    "source_method": s.get("source_method"), "provider": s.get("provider"),
                    "model": s.get("model"), "extraction_status": led.get("status"),
                    "elapsed_s": led.get("elapsed_s"), "requirements": len(rq),
                    "mapped_pct": round(100*mapped/max(1,len(rq)),1),
                    "verbatim_pct": round(100*verb/max(1,len(rq)),1),
                    "confidence": (pv.get(str(sid)) or {}).get("confidence", {}).get("label"),
                    "publishable": (pv.get(str(sid)) or {}).get("confidence", {}).get("publishable"),
                    "review_items": len((pv.get(str(sid)) or {}).get("review_queue") or []),
                    "engine_tests": (val.get(str(sid)) or {}).get("total"),
                    "engine_passed": (val.get(str(sid)) or {}).get("passed")})

    report = {"controlled_scope": f"{args.start}-{args.end}", "schemes": per,
              "metrics": m, "thresholds": thr, "logic": logic, "gate": gate,
              "baseline_by_source": baseline, "baseline_gate": base_gate,
              "extraction_ledger": ledger}
    (cdir / "CONTROLLED_REPORT.json").write_text(json.dumps(report, indent=1, ensure_ascii=False),
                                                 encoding="utf-8")

    sched = {}
    for sp in (cdir / "llm_missing" / "_parallel_summary_reconciled.json",
               cdir / "llm_missing" / "_parallel_summary.json"):
        if sp.exists():
            try:
                sched = json.loads(sp.read_text(encoding="utf-8"))
                break
            except Exception:
                sched = {}
    L_ = [f"# Controlled NVIDIA Extraction Report — Positions {args.start}–{args.end} "
          f"({len(per)} schemes)\n",
          "Fresh AI extraction; deterministic fallback was not used. Provider/vendor: NVIDIA "
          "primary model, with the repository chain allowing the NVIDIA alternate model "
          "(`nvidia_alt`) inside the same vendor. No vendor switch is performed.\n",
          "## Per-scheme\n",
          "| Scheme | Source | Status | Latency | Reqs | Mapped % | Verbatim % | Gate | Review | Engine |",
          "|---|---|---|---:|---:|---:|---:|---|---:|---|"]
    for p in per:
        L_.append(f"| {p['scheme_id']} {p['scheme_name'][:40]} | {p['source_method']} | "
                  f"{p['extraction_status']} | {p['elapsed_s']}s | {p['requirements']} | "
                  f"{p['mapped_pct']}% | {p['verbatim_pct']}% | {p['confidence']} | "
                  f"{p['review_items']} | {p['engine_passed']}/{p['engine_tests']} |")
    L_ += ["", f"## Aggregate vs first-250 AI baseline ({len(per)} controlled schemes)\n",
           f"| Metric | Controlled {len(per)} | First-250 AI sources |",
           "|---|---:|---|",
           f"| Requirements | {m['requirements']} | see baseline table |",
           f"| Attribute-mapped % | {m['mapped_pct']}% | {baseline} |",
           f"| Verbatim-only % | {m['verbatim_pct']}% | {baseline} |",
           f"| Exclusions/negated | {m['exclusions']} | — |",
           f"| Relaxations | {m['relaxations']} | — |",
           f"| Conditional (applies_when) | {m['conditional']} | — |",
           f"| Evidence methods | {m['evidence_methods']} | — |",
           f"| Evidence ambiguous | {m['evidence_ambiguous']} | — |",
           "", "## Gate\n",
           f"Controlled: {gate}", "", f"First-250 baseline gate: {base_gate}", "",
           "## Logic\n",
           f"All nodes {logic['total_all_nodes']}, any nodes {logic['total_any_nodes']}, "
           f"mandatory missing {len(logic['mandatory_missing'])}, conflicts {logic['logic_conflicts']}",
           "", "## Threshold handling\n"]
    for r in thr:
        L_.append(f"- s{r['scheme_id']} {r['rule_id']} {r['attribute']} {r['operator']} {r['value']} "
                  f"neg={r['negate']} in_evidence={r['threshold_in_evidence']} "
                  f"aw={r['applies_when']}")
    L_.append("\n## API behaviour\n")
    for sid, led in sorted(ledger.items(), key=lambda kv: int(kv[0])):
        L_.append(f"- {sid}: status={led.get('status')} reqs={led.get('reqs')} "
                  f"elapsed={led.get('elapsed_s')}s error={led.get('error')}")
    L_.append("\n## Scheduler / recovery / rate limits\n")
    if sched:
        L_.append(f"- Schemes: {sched.get('schemes')}; workers: {sched.get('workers')}; "
                  f"wall: {sched.get('wall_seconds')}s; throughput: "
                  f"{sched.get('schemes_per_minute')}/min; avg latency: {sched.get('avg_latency_s')}s")
        L_.append(f"- Initial job statuses: {sched.get('initial_status_counts') or sched.get('status_counts')}")
        L_.append(f"- Final (reconciled) statuses: {sched.get('final_status_counts')}")
        for r in sched.get("recoveries") or []:
            L_.append(f"- Recovery: scheme {r.get('scheme_id')} initial={r.get('initial_status')} "
                      f"final_payload={r.get('final_payload_status')} dir={r.get('recovery_dir')}")
        pk = sched.get("per_key") or {}
        L_.append(f"- Per-key rate-limit events: { {k: v.get('rate_limit_events') for k, v in pk.items()} }")
        L_.append("- Rate-limit counts are observed metrics only; they do not justify scaling to a "
                  "larger batch or imply linear worker scaling.")
    else:
        L_.append("- No scheduler summary found for this extraction directory.")
    L_.append("\n## Interpretation limits\n")
    L_.append("- Attribute-mapped % includes proposed custom attributes and is not evidence of "
              "logical correctness, scope correctness, or publication readiness.")
    (cdir / "CONTROLLED_REPORT.md").write_text("\n".join(L_), encoding="utf-8")
    print("wrote", cdir / "CONTROLLED_REPORT.md")
    print(json.dumps({"controlled": m, "gate": gate, "baseline": baseline}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
