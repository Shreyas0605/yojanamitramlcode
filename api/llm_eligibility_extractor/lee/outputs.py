"""
Build the run's output files from the per-scheme checkpoints:

scheme_extractions.json, conditions.json, attribute_registry.json, custom_attribute_proposals.json,
logic_trees.json, unresolved_items.json, extraction_manifest.json, quality_report.json, cost_report.json,
failed_schemes.json, EXTRACTION_REPORT.md
"""
from __future__ import annotations

import glob
import hashlib
import json
import os
import re
import time
from collections import Counter, defaultdict

from . import VERSION
from .providers import price
from .registry import toks


def _key(k: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", (k or "").lower().replace("new:", "")).strip("_")


def dedupe_proposals(records: list, registry) -> list:
    """Merge only GENUINELY identical concepts (same canonical key, data type and unit). Similar ones are
    linked for human review, never merged. Nothing is approved automatically."""
    groups = defaultdict(list)
    for r in records:
        for p in r.get("custom_attribute_proposals") or []:
            groups[(_key(p["key"]), p.get("data_type"), (p.get("unit") or "").lower())].append((r["scheme_id"], p))
    merged = []
    for (k, dt, unit), items in groups.items():
        first = items[0][1]
        merged.append({
            "key": f"new:{k}", "display_name": first.get("display_name"), "definition": first.get("definition"),
            "data_type": dt, "unit": first.get("unit"), "values": sorted({v for _, p in items for v in p.get("values") or []}),
            "synonyms": sorted({v for _, p in items for v in p.get("synonyms") or []}),
            "related_but_distinct": sorted({v for _, p in items for v in p.get("related_but_distinct") or []}),
            "verification": first.get("verification"),
            "source_scheme_ids": sorted({sid for sid, _ in items}),
            "source_evidence": [e for _, p in items for e in (p.get("source_evidence") or [])][:5],
            "definitions_seen": sorted({p.get("definition", "") for _, p in items})[:5],
            "confidence": round(sum(float(p.get("confidence", 0)) for _, p in items) / len(items), 3),
            "review_status": "pending_review"})
    # possible duplicates (similar names/definitions) -> linked for review, not merged
    sigs = [(m["key"], set(toks(f"{m['key']} {m['display_name'] or ''}"))) for m in merged]
    for m in merged:
        a = set(toks(f"{m['key']} {m['display_name'] or ''}"))
        sim = [k for k, b in sigs if k != m["key"] and a and b and len(a & b) / len(a | b) >= 0.6]
        m["possible_duplicates"] = sim[:5]
        near = registry.retrieve(f"{m['key']} {m['display_name']} {m['definition']}", k=3)
        m["similar_existing_custom"] = [x["key"] for x in near]
    return sorted(merged, key=lambda m: (-len(m["source_scheme_ids"]), m["key"]))


def build(run_dir: str, registry, catalogue_hash: str, catalogue_path: str):
    recs = [json.load(open(p, encoding="utf-8")) for p in sorted(glob.glob(os.path.join(run_dir, "schemes", "*.json")),
                                                                   key=lambda p: int(os.path.basename(p)[:-5]))]
    w = lambda name, obj: json.dump(obj, open(os.path.join(run_dir, name), "w", encoding="utf-8"), ensure_ascii=False, indent=1)  # noqa: E731
    w("scheme_extractions.json", recs)
    w("conditions.json", [dict(c, scheme_id=r["scheme_id"]) for r in recs for c in r["conditions"]])
    w("logic_trees.json", [{"scheme_id": r["scheme_id"], "logic_tree": r["logic_tree"]} for r in recs])
    props = dedupe_proposals(recs, registry)
    w("custom_attribute_proposals.json", props)
    w("attribute_registry.json", {"existing_standard": list(registry.standard.values()),
                                  "existing_custom_count": len(registry.custom),
                                  "existing_custom_used_in_this_run": sorted({c["attribute_key"] for r in recs for c in r["conditions"]
                                                                              if c["attribute_status"] == "existing_custom"}),
                                  "proposed": props})
    w("unresolved_items.json", [dict(u, scheme_id=r["scheme_id"]) for r in recs for u in r["unresolved_items"]])
    w("failed_schemes.json", [{"scheme_id": r["scheme_id"], "status": r["extraction_status"],
                               "reasons": (r["quality"].get("flags") or [])[:10] + [u["reason"] for u in r["unresolved_items"]][:5]}
                              for r in recs if r["extraction_status"] != "completed"])
    # quality
    flags = Counter()
    for r in recs:
        for f in r["quality"].get("flags") or []:
            flags[re.sub(r"\bC\d+(_\d+)?\b|\bS\d+\b|N\w+|'[^']*'|\[[^\]]*\]|\d+", "#", f)[:90]] += 1
    st = Counter(r["extraction_status"] for r in recs)
    conds = [c for r in recs for c in r["conditions"]]
    quality = {"schemes": len(recs), "status": dict(st), "conditions": len(conds),
               "conditions_by_type": dict(Counter(c["condition_type"] for c in conds)),
               "attribute_status": dict(Counter(c["attribute_status"] for c in conds)),
               "evidence_status": dict(Counter(c["evidence_status"] for c in conds)),
               "statements": sum(r["coverage"]["statements"] for r in recs),
               "statements_classified": sum(r["coverage"]["classified"] for r in recs),
               "condition_statements": sum(r["coverage"]["condition_statements"] for r in recs),
               "condition_statements_cited": sum(r["coverage"]["condition_statements_cited"] for r in recs),
               "unresolved_items": sum(len(r["unresolved_items"]) for r in recs),
               "independent_reviews": sum(1 for r in recs if r["quality"].get("independent_review")),
               "independent_reviews_with_issues": sum(1 for r in recs if (r["quality"].get("independent_review") or {}).get("omitted")
                                                      or (r["quality"].get("independent_review") or {}).get("unsupported")),
               "reviewer_omissions_found": sum(len((r["quality"].get("independent_review") or {}).get("omitted") or []) for r in recs),
               "reviewer_omissions_left_after_gap": sum(len((r["quality"].get("independent_review") or {}).get("omitted_after_gap") or []) for r in recs),
               "top_flags": flags.most_common(25), "custom_attribute_proposals": len(props)}
    w("quality_report.json", quality)
    # cost
    calls = [json.loads(x) for x in open(os.path.join(run_dir, "logs", "calls.jsonl"), encoding="utf-8")] \
        if os.path.exists(os.path.join(run_dir, "logs", "calls.jsonl")) else []
    by = defaultdict(lambda: {"calls": 0, "failed_calls": 0, "input_tokens": 0, "output_tokens": 0, "latency_s": 0.0})
    for c in calls:
        b = by[(c["provider"], c["model"], c["purpose"].replace("_repair", ""))]
        b["calls"] += 1
        b["failed_calls"] += not c.get("ok")
        b["input_tokens"] += c.get("input_tokens", 0)
        b["output_tokens"] += c.get("output_tokens", 0)
        b["latency_s"] += c.get("latency_s", 0)
    rows, total = [], 0.0
    for (pv, model, purpose), b in sorted(by.items()):
        pi, po = price(pv, model)
        usd = None if pi is None else (b["input_tokens"] * pi + b["output_tokens"] * po) / 1e6
        total += usd or 0
        rows.append(dict(b, provider=pv, model=model, purpose=purpose, usd=usd))
    n = max(1, len(recs))
    cost = {"by_provider_model_purpose": rows, "total_usd": round(total, 4),
            "per_scheme": {"input_tokens": sum(r["input_tokens"] for r in rows) / n,
                           "output_tokens": sum(r["output_tokens"] for r in rows) / n,
                           "calls": sum(r["calls"] for r in rows) / n, "usd": total / n,
                           "latency_s": sum(r["latency_s"] for r in rows) / n},
            "prices_usd_per_mtok": {f"{p}/{m}": price(p, m) for (p, m, _) in by}}
    w("cost_report.json", cost)
    outs = {}
    for f in ("scheme_extractions.json", "conditions.json", "attribute_registry.json", "custom_attribute_proposals.json",
              "logic_trees.json", "unresolved_items.json", "quality_report.json", "cost_report.json", "failed_schemes.json"):
        outs[f] = hashlib.sha256(open(os.path.join(run_dir, f), "rb").read()).hexdigest()
    w("extraction_manifest.json", {"extraction_version": VERSION, "catalogue_path": os.path.relpath(catalogue_path, os.path.dirname(run_dir)),
                                   "catalogue_sha256": catalogue_hash, "built_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
                                   "providers": sorted({f"{c['provider']}/{c['model']}" for c in calls}),
                                   "schemes": len(recs), "status": dict(st), "output_sha256": outs})
    _report(run_dir, quality, cost, props, recs)
    return quality, cost


def _report(run_dir, q, cost, props, recs):
    pct = lambda a, b: f"{100 * a / b:.1f}%" if b else "–"  # noqa: E731
    L = [f"# Extraction report: {os.path.basename(run_dir)}", "",
         f"Version {VERSION}. Schemes: {q['schemes']}; status {q['status']}.", "",
         "| Measure | Value |", "|---|---|",
         f"| Conditions | {q['conditions']} {q['conditions_by_type']} |",
         f"| Attribute status | {q['attribute_status']} |",
         f"| Evidence verified in source | {pct(q['evidence_status'].get('verified', 0), q['conditions'])} |",
         f"| Statements classified | {pct(q['statements_classified'], q['statements'])} of {q['statements']} |",
         f"| Condition statements cited by a condition | {pct(q['condition_statements_cited'], q['condition_statements'])} |",
         f"| Unresolved items | {q['unresolved_items']} |",
         f"| Independent reviews / with issues | {q['independent_reviews']} / {q['independent_reviews_with_issues']} |",
         f"| Custom attribute proposals (deduplicated, all pending review) | {len(props)} |",
         f"| Cost | ${cost['total_usd']:.2f} total; per scheme {cost['per_scheme']['calls']:.1f} calls, "
         f"{cost['per_scheme']['input_tokens']:.0f} input + {cost['per_scheme']['output_tokens']:.0f} output tokens, "
         f"{cost['per_scheme']['latency_s']:.0f} s of model time |", "",
         "## Most frequent quality flags", ""]
    L += [f"* {n}× {f}" for f, n in q["top_flags"]]
    L += ["", "## Most-used proposed custom attributes", ""]
    L += [f"* `{p['key']}` ({p['data_type']}): {p['definition']} ({len(p['source_scheme_ids'])} schemes)" for p in props[:25]]
    open(os.path.join(run_dir, "EXTRACTION_REPORT.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
