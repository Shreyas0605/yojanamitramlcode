"""Generate data/scope250/FINAL_LOGIC_REVIEW_250.json from the *final repaired models*.

The artifact is built programmatically from rules_250.json (final), the pre-repair baseline
backup, the attribute registry and the per-rule repair records. It is never hand-written.
"""
from __future__ import annotations

import gzip
import json
import sqlite3
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
OUT = ROOT / "data" / "scope250"
BASELINE = OUT / "backups" / "pre_repair_20261203" / "rules_250.json"
DB = ROOT / "instance" / "yojanamitra.db"
SCOPE_START = 1
SCOPE_END = 250
SCOPE_LABEL = "250"
sys.path.insert(0, str(ROOT))

from ymcore import attributes as A  # noqa: E402
from ymcore import logic as L  # noqa: E402

try:
    import repairs as RP  # noqa: E402
except ImportError:  # pragma: no cover
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import repairs as RP  # noqa: E402

REQ_FIELDS = ("id", "description", "condition_text", "kind", "subject", "attribute", "attribute_raw",
              "attribute_class", "profile_field", "operator", "value", "negate", "mandatory",
              "applies_when", "evidence", "section", "nature", "confidence", "structured_ids",
              "verification_basis", "review_flags", "relaxation", "conversion", "note", "disposition")


def load_rules(path):
    return {s["scheme_id"]: s for s in json.loads(path.read_text(encoding="utf-8"))["schemes"]}


def catalogue_ids():
    with gzip.open(ROOT / "data" / "scheme_catalog.json.gz", "rt", encoding="utf-8") as f:
        return [s["id"] for s in json.load(f)["schemes"][SCOPE_START - 1:SCOPE_END]]


def load_dynamic():
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    cols = [d[1] for d in con.execute("PRAGMA table_info(ym_attribute_definition)")]
    rows = [dict(zip(cols, r)) for r in con.execute("select * from ym_attribute_definition")]
    con.close()
    A.REGISTRY.load_dynamic(rows)


def attr_definition(aid):
    attr = A.REGISTRY.get(A.REGISTRY.resolve(aid))
    if attr is not None:
        d = attr.public()
        return {"id": aid, "canonical": A.REGISTRY.resolve(aid), "label": d["label"], "type": d["type"],
                "question": d["question"], "unit": d.get("unit"), "options": d.get("options") or [],
                "dynamic": d.get("dynamic"), "source": "registry"}
    d = RP.REPAIR_ATTR_DEFS.get(aid)
    if d:
        return {"id": aid, "canonical": aid, "label": d.get("label"), "type": d.get("data_type"),
                "question": d.get("question"), "unit": d.get("unit"), "options": d.get("options") or [],
                "dynamic": True, "source": "repair_definition"}
    return {"id": aid, "canonical": aid, "label": aid, "type": None, "question": None,
            "unit": None, "options": [], "dynamic": None, "source": "unresolved"}


def source_refs(sch):
    out = {}
    for st in (sch.get("traceability") or {}).get("statements") or []:
        for r in st.get("rules") or []:
            out.setdefault(r["rule_id"], {"source_id": st.get("source_id"),
                                          "section": st.get("section"),
                                          "source_statement": st.get("source_text")})
    return out


def alt_pathways(tree, reqs):
    out = []

    def walk(n):
        if isinstance(n, str):
            return
        if not isinstance(n, dict):
            return
        if n.get("op") == "any" and len(n.get("items") or []) >= 2:
            ids = L.tree_requirement_ids(n)
            out.append({"label": n.get("label"),
                        "requirement_ids": ids,
                        "descriptions": [reqs[i]["description"] for i in ids if i in reqs]})
        for it in n.get("items") or []:
            walk(it)

    walk(tree)
    return out


def classify_status(rep_records, review_items):
    if review_items:
        return "review_required"
    statuses = {r.get("status") for r in rep_records}
    if not statuses:
        return "unchanged"
    if statuses <= {"implemented_and_tested"}:
        return "implemented_and_tested"
    return "implemented_not_fully_verified"


def req_status(sid, rid, rep_by_rule, review_items, audit_rule_ids=()):
    rec = rep_by_rule.get(rid)
    for it in review_items:
        if rid in (it.get("rule_ids") or []):
            return "review_required"
    if rid in audit_rule_ids:
        return "review_required"
    if rec:
        return rec.get("status", "implemented_and_tested")
    return "unchanged"


def main(start=None, end=None, out_dir=None, label=None, baseline_path=None):
    global OUT, SCOPE_START, SCOPE_END, SCOPE_LABEL, BASELINE
    if start is not None:
        SCOPE_START = int(start)
    if end is not None:
        SCOPE_END = int(end)
    if out_dir is not None:
        OUT = Path(out_dir)
    SCOPE_LABEL = label or ("250" if (SCOPE_START, SCOPE_END) == (1, 250) else f"{SCOPE_START}_{SCOPE_END}")
    if baseline_path is not None:
        BASELINE = Path(baseline_path)
    elif out_dir is not None:
        BASELINE = OUT / "backups" / "pre_repair" / "rules_250.json"
    load_dynamic()
    defs_path = OUT / "llm_missing" / "_new_attribute_definitions.json"
    if defs_path.exists():
        try:
            for aid, d in json.loads(defs_path.read_text(encoding="utf-8")).items():
                A.REGISTRY.add_dynamic(A.attr_from_definition({**d, "id": aid}))
        except Exception:
            pass
    final = load_rules(OUT / "rules_250.json")
    baseline = load_rules(BASELINE) if BASELINE.exists() else {}
    expected = catalogue_ids()
    exc_path = OUT / "exception_register_250.json"
    exc = json.loads(exc_path.read_text(encoding="utf-8")) if exc_path.exists() else {"entries": []}
    pipeline = {}
    pipeline_path = OUT / "pipeline_validation_250.json"
    if pipeline_path.exists():
        pipeline = json.loads(pipeline_path.read_text(encoding="utf-8")).get("schemes", {})
    exc_res = {"summary": {}, "entries": []}
    exc_res_path = OUT / "EXCEPTION_RESOLUTION_250.json"
    if exc_res_path.exists():
        exc_res = json.loads(exc_res_path.read_text(encoding="utf-8"))
    exc_by_scheme = defaultdict(list)
    for e in exc_res.get("entries", []):
        exc_by_scheme[str(e.get("scheme_id"))].append(e)
    unresolved_by_scheme = {}
    for e in exc.get("entries", []):
        if e.get("status") == "unresolved":
            unresolved_by_scheme.setdefault(str(e.get("scheme_id")), []).append(e)

    schemes_out = []
    status_counts = Counter()
    rule_status_counts = Counter()
    for order, sid in enumerate(expected, 1):
        sch = final[sid]
        before = baseline.get(sid, {})
        reqs = sch.get("requirements") or {}
        before_reqs = before.get("requirements") or {}
        rep_records = sch.get("repairs") or []
        rep_by_rule = {r["rule_id"]: r for r in rep_records}
        review_items = sch.get("review_items") or []
        unresolved_for = unresolved_by_scheme.get(str(sid), [])
        audit_rule_ids = {e.get("rule_id") for e in unresolved_for if e.get("rule_id")}

        baseline_available = bool(before)
        changed_ids = sorted(set(reqs) | set(before_reqs)) if baseline_available else []
        changed_reqs = [rid for rid in changed_ids
                        if json.dumps(reqs.get(rid), sort_keys=True, ensure_ascii=False) !=
                        json.dumps(before_reqs.get(rid), sort_keys=True, ensure_ascii=False)]
        logic_changed = (sch.get("logic") != before.get("logic")) if baseline_available else False
        changed = bool(changed_reqs or logic_changed)

        srefs = source_refs(sch)
        used_attrs = set()
        for rq in reqs.values():
            used_attrs.add(rq.get("attribute"))
            aw = rq.get("applies_when") or {}
            if aw.get("attribute"):
                used_attrs.add(aw["attribute"])
        attrs = {a: attr_definition(a) for a in sorted(x for x in used_attrs if x)}

        final_requirements = []
        for rid, rq in reqs.items():
            sr = srefs.get(rid) or {}
            final_requirements.append({
                "rule_id": rid,
                **{k: rq.get(k) for k in REQ_FIELDS if k in rq},
                "source_reference": sr,
                "status": req_status(sid, rid, rep_by_rule, review_items, audit_rule_ids),
            })

        scheme_status = ("review_required" if (review_items or unresolved_for)
                         else classify_status(rep_records, review_items))
        status_counts[scheme_status] += 1
        for r in final_requirements:
            rule_status_counts[r["status"]] += 1

        item = {
            "scheme_id": sid,
            "catalogue_order": order,
            "scheme_name": sch.get("scheme_name"),
            "source_url": sch.get("source_url"),
            "lifecycle": sch.get("lifecycle"),
            "final_logic": sch.get("logic"),
            "final_requirements": final_requirements,
            "procedural_requirements": [
                {"rule_id": rid,
                 **{k: rq.get(k) for k in ("description", "attribute", "operator", "value", "negate",
                                            "mandatory", "evidence", "disposition", "note")}}
                for rid, rq in (sch.get("post_enrolment_or_procedural") or {}).items()
            ],
            "attribute_definitions": attrs,
            "alternative_pathways": alt_pathways(sch.get("logic"), reqs),
            "relaxations": [{"rule_id": rid, **rq["relaxation"]} for rid, rq in reqs.items()
                            if rq.get("relaxation")],
            "source_traceability": sch.get("traceability"),
            "repair_status": scheme_status,
        }
        pv = pipeline.get(str(sid))
        if pv:
            item["pipeline_validation"] = {
                "layers": {name: {"status": layer.get("status"),
                                  "findings": layer.get("findings")}
                           for name, layer in (pv.get("layers") or {}).items()},
                "confidence": pv.get("confidence"),
                "unrepresented_eligibility": pv.get("unrepresented_eligibility"),
                "review_queue": pv.get("review_queue"),
                "review_reference_integrity": pv.get("review_reference_integrity"),
            }
            if not rep_records and not review_items:
                # New-batch schemes have no pre-repair baseline: derive status from the pipeline.
                conf = pv.get("confidence") or {}
                new_status = ("review_required"
                              if pv.get("review_queue") or not conf.get("semantic_verified")
                              else "implemented_and_tested")
                if new_status != scheme_status:
                    status_counts[scheme_status] -= 1
                    status_counts[new_status] += 1
                    scheme_status = new_status
                    item["repair_status"] = new_status
            if SCOPE_LABEL != "250":
                rule_ids = {f.get("rule_id") for f in (pv.get("review_queue") or [])
                            if f.get("rule_id")}
                for r in final_requirements:
                    if r["rule_id"] in rule_ids and r["status"] == "unchanged":
                        rule_status_counts["unchanged"] -= 1
                        rule_status_counts["review_required"] += 1
                        r["status"] = "review_required"
            if pv.get("review_queue") and "unresolved" not in item:
                item["unresolved"] = {
                    "review_items": [],
                    "pipeline_review_queue": len(pv["review_queue"]),
                    "note": "machine review findings; see pipeline_validation.review_queue",
                }
        if exc_by_scheme.get(str(sid)):
            item["exception_dispositions"] = exc_by_scheme[str(sid)]
        if changed:
            changed_rules = []
            for rid in changed_reqs:
                f = reqs.get(rid)
                b = before_reqs.get(rid)
                rec = rep_by_rule.get(rid) or {}
                sr = srefs.get(rid) or {}
                changed_rules.append({
                    "rule_id": rid,
                    "previous": {k: (b or {}).get(k) for k in REQ_FIELDS} if b is not None else None,
                    "final": {k: (f or {}).get(k) for k in REQ_FIELDS} if f is not None else None,
                    "previous_attribute_mapping": (b or {}).get("attribute"),
                    "final_attribute_mapping": (f or {}).get("attribute"),
                    "previous_threshold": {"operator": (b or {}).get("operator"),
                                           "value": (b or {}).get("value")} if b else None,
                    "final_threshold": {"operator": (f or {}).get("operator"),
                                        "value": (f or {}).get("value")} if f else None,
                    "source_statement": (f or b or {}).get("evidence") or sr.get("source_statement"),
                    "source_url": sch.get("source_url"),
                    "reason": rec.get("reason") or (
                        "requirement moved out of executable eligibility; see repair record"
                        if b and not f else "logic-tree repair"),
                    "regression_tests": rec.get("audit_tests") or [],
                    "verification_status": req_status(sid, rid, rep_by_rule, review_items, audit_rule_ids),
                })
            item["changed"] = {
                "original_logic": before.get("logic"),
                "final_logic": sch.get("logic"),
                "changed_rule_ids": changed_reqs,
                "changed_rules": changed_rules,
                "removed_requirements": [rid for rid in before_reqs if rid not in reqs],
                "added_requirements": [rid for rid in reqs if rid not in before_reqs],
            }
        if review_items or unresolved_for:
            item["unresolved"] = {
                "review_items": review_items,
                "audit_flags": unresolved_for,
            }
        schemes_out.append(item)

    # ------------------------------------------------------------------ integrity
    final_ids = [s["scheme_id"] for s in schemes_out]
    checks = {
        "exactly_250_schemes": len(schemes_out) == 250,
        "catalogue_order_preserved": final_ids == expected,
        "catalogue_order_is_1_to_250": [s["catalogue_order"] for s in schemes_out] == list(range(1, 251)),
        "no_scheme_beyond_scope": set(final_ids) == set(expected),
        "every_scheme_has_logic": all(isinstance(s["final_logic"], dict) for s in schemes_out),
        "all_final_requirements_present": all(
            set(s["final_requirements"][i]["rule_id"] for i in range(len(s["final_requirements"]))) ==
            set(final[s["scheme_id"]]["requirements"]) for s in schemes_out),
        "artifact_matches_final_rules": all(
            s["final_logic"] == final[s["scheme_id"]]["logic"] for s in schemes_out),
        "changed_schemes_have_before_after": all(
            all("previous" in c and "final" in c and "reason" in c
                for c in s["changed"]["changed_rules"])
            for s in schemes_out if "changed" in s),
        "unresolved_items_marked": all(
            s["repair_status"] != "review_required" or "unresolved" in s for s in schemes_out),
        "eligibility_plus_procedural_equals_traceability": all(
            len(s["final_requirements"]) + len(s["procedural_requirements"]) ==
            final[s["scheme_id"]]["traceability"]["coverage"]["rules_total"] for s in schemes_out),
        "every_scheme_has_pipeline_validation": all("pipeline_validation" in s for s in schemes_out),
        "pipeline_requirement_accounting": bool(pipeline) and all(
            s["pipeline_validation"]["confidence"] is not None for s in schemes_out),
        "original_exceptions_preserved": (
            (exc_res.get("original_87_preserved", False) and len(exc_res.get("entries", [])) >= 87)
            if SCOPE_LABEL == "250" else True),
        "review_queue_statement_references_valid": all(
            (s.get("pipeline_validation") or {}).get("review_reference_integrity", {}).get("valid", False)
            for s in schemes_out),
        "no_semantic_false_promotions": all(
            not (s.get("pipeline_validation") or {}).get("confidence", {}).get("semantic_verified")
            or ((s["pipeline_validation"]["confidence"].get("label") == "high")
                and not s["pipeline_validation"].get("review_queue")
                and s["pipeline_validation"]["confidence"].get("structural_pass"))
            for s in schemes_out),
        "no_publishable_with_review_items": all(
            not (s.get("pipeline_validation") or {}).get("confidence", {}).get("publishable")
            or ((s["pipeline_validation"]["confidence"].get("semantic_verified") is True)
                and not s["pipeline_validation"].get("review_queue"))
            for s in schemes_out),
    }
    artifact = {
        "schema_version": "scope250-final-logic-review-v1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "scope": {"first": 1, "last": 250, "count": len(schemes_out),
                  "catalogue": "data/scheme_catalog.json.gz", "catalogue_order_preserved": True},
        "baseline": (str(BASELINE.relative_to(ROOT)) if BASELINE.is_absolute()
                     else str(BASELINE)),
        "sources": {
            "rules": "data/scope250/rules_250.json",
            "attribute_registry": "ym_attribute_definition (local SQLite)",
            "repairs": "data/scope250/rules_250.json -> scheme.repairs",
            "exception_register": "data/scope250/exception_register_250.json",
        },
        "test_suite": {"file": "tests/test_scope250_repairs.py",
                       "engine_suite": "data/scope250/validation_250.json"},
        "summary": {
            "schemes": len(schemes_out),
            "requirements": sum(len(s["final_requirements"]) for s in schemes_out),
            "procedural_requirements": sum(len(s["procedural_requirements"]) for s in schemes_out),
            "scheme_status": dict(status_counts),
            "rule_status": dict(rule_status_counts),
            "changed_schemes": sum(1 for s in schemes_out if "changed" in s),
            "review_required_schemes": sum(1 for s in schemes_out if s["repair_status"] == "review_required"),
            "blocked": sum(1 for s in schemes_out
                           if (s.get("pipeline_validation") or {}).get("confidence", {}).get("label")
                           == "blocked"),
            "pipeline_confidence": dict(Counter(
                (s.get("pipeline_validation") or {}).get("confidence", {}).get("label")
                for s in schemes_out if s.get("pipeline_validation"))),
            "pipeline_review_queue": sum(len((s.get("pipeline_validation") or {}).get("review_queue") or [])
                                         for s in schemes_out),
            "structurally_valid_schemes": sum(
                1 for s in schemes_out if (s.get("pipeline_validation") or {}).get("confidence", {}).get("structural_pass")),
            "semantically_verified_schemes": sum(
                1 for s in schemes_out if (s.get("pipeline_validation") or {}).get("confidence", {}).get("semantic_verified")),
            "publishable_schemes": sum(
                1 for s in schemes_out if (s.get("pipeline_validation") or {}).get("confidence", {}).get("publishable")),
            "exception_dispositions": exc_res.get("summary", {}),
        },
        "integrity": {**checks, "all_passed": all(checks.values())},
        "schemes": schemes_out,
    }
    out_path = OUT / f"FINAL_LOGIC_REVIEW_{SCOPE_LABEL}.json"
    out_path.write_text(json.dumps(artifact, indent=1, ensure_ascii=False), encoding="utf-8")
    print("wrote", out_path)
    print("summary:", json.dumps(artifact["summary"]))
    print("integrity:", json.dumps(checks))
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", type=int, default=1)
    ap.add_argument("--end", type=int, default=250)
    ap.add_argument("--out", type=str, default=None)
    ap.add_argument("--label", type=str, default=None)
    ap.add_argument("--baseline", type=str, default=None)
    _a = ap.parse_args()
    sys.exit(main(_a.start, _a.end, _a.out, _a.label, _a.baseline))
