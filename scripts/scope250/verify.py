"""Acceptance checks for the first-250-scheme scope (read-only)."""
from __future__ import annotations

import gzip
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
OUT = ROOT / "data" / "scope250"


def load(p):
    return json.loads((OUT / p).read_text(encoding="utf-8"))


def main():
    with gzip.open(ROOT / "data" / "scheme_catalog.json.gz", "rt", encoding="utf-8") as f:
        catalogue = json.load(f)["schemes"][:250]
    expected_ids = [s["id"] for s in catalogue]
    rules = load("rules_250.json")["schemes"]
    val = load("validation_250.json")["schemes"]
    attrs = load("attributes_250.json")
    manifest = load("manifest.json")

    checks = []

    def check(name, ok, detail=""):
        checks.append((name, bool(ok), detail))

    ids = [s["scheme_id"] for s in rules]
    check("250 schemes present", len(rules) == 250, f"{len(rules)}")
    check("catalogue order preserved", ids == expected_ids,
          "order matches first 250 catalogue entries" if ids == expected_ids else "ORDER MISMATCH")
    check("catalogue_order is 1..250",
          sorted(s["catalogue_order"] for s in rules) == list(range(1, 251)))
    files = {int(p.stem) for p in (OUT / "rules").glob("*.json")}
    check("per-scheme rule files written", files == set(ids), f"{len(files)} files")

    req_ids_ok = True
    mandatory_ok = True
    evidence_ok = True
    operator_ok = True
    for s in rules:
        reqs = s["requirements"]
        tids = set()
        stack = [s["logic"]]
        while stack:
            n = stack.pop()
            if isinstance(n, str):
                tids.add(n)
            elif isinstance(n, dict):
                if "req" in n:
                    tids.add(n["req"])
                stack.extend(n.get("items") or [])
        if not tids <= set(reqs):
            req_ids_ok = False
        if any(r["mandatory"] and rid not in tids for rid, r in reqs.items()):
            mandatory_ok = False
        for r in reqs.values():
            if not (r.get("evidence") or "").strip():
                evidence_ok = False
            if r.get("operator") not in {"eq", "neq", "in", "not_in", "gt", "gte", "lt", "lte", "between",
                                         "is_true", "is_false", "exists", "not_exists", "contains_any",
                                         "contains_all", "not_contains"}:
                operator_ok = False
    check("all logic references resolve", req_ids_ok)
    check("all mandatory requirements are in the tree", mandatory_ok)
    check("every requirement has evidence", evidence_ok)
    check("all operators valid", operator_ok)

    bad_ratio = [s["scheme_id"] for s in rules
                 if s["requirements"] and val[str(s["scheme_id"])]["pass_ratio"] < 1.0
                 and not val[str(s["scheme_id"])]["logic_conflicts"]]
    check("non-empty schemes pass all validation cases", not bad_ratio, f"failing: {bad_ratio[:20]}")

    unresolved = {sid: len(v["logic_conflicts"]) for sid, v in val.items() if v["logic_conflicts"]}
    check("no unresolved logic conflicts", not unresolved, f"{list(unresolved)[:20]}")

    check("no unmapped attributes", not attrs["counts"].get("unmapped"),
          str(attrs["counts"]))
    used = {r["attribute"] for s in rules for r in s["requirements"].values()}
    listed = {a["id"] for a in attrs["attributes"]}
    check("attribute registry covers every used attribute", used <= listed)

    zero = [s["scheme_id"] for s in rules if not s["requirements"]]
    documented = all((s.get("notes") or {}).get("incomplete_reasons") or s.get("source_method") == "none"
                     for s in rules if not s["requirements"])
    check("zero-requirement schemes are documented", not zero or documented, f"ids: {zero[:30]}")

    tr_present = all(s.get("traceability", {}).get("statements") is not None for s in rules)
    linked = sum(s.get("traceability", {}).get("coverage", {}).get("rules_total", 0) for s in rules)
    expected_rules = sum(len(s["requirements"]) + len(s.get("post_enrolment_or_procedural", {})) for s in rules)
    check("traceability table present for every scheme", tr_present)
    check("every extracted rule linked to a source statement", linked == expected_rules,
          f"{linked}/{expected_rules}")
    source_texts_ok = all(all((st.get("source_text") or "").strip() and st.get("source_id")
                              for st in s.get("traceability", {}).get("statements", [])) for s in rules)
    check("every source statement has an id and verbatim text", source_texts_ok)
    ellipsis = [(s["scheme_id"], st["source_id"]) for s in rules
                for st in s.get("traceability", {}).get("statements", [])
                if "..." in st.get("source_text", "") or "…" in st.get("source_text", "")]
    check("no abbreviated (ellipsis) source statements", not ellipsis, f"{ellipsis[:10]}")
    ev_ellipsis = [s["scheme_id"] for s in rules
                   if any("..." in (r.get("evidence") or "") or "…" in (r.get("evidence") or "")
                          for r in s["requirements"].values())]
    check("no abbreviated requirement evidence", not ev_ellipsis, f"{ev_ellipsis[:10]}")

    check("progress report exists", (OUT / "PROGRESS_REPORT_250.md").exists())
    check("quality report exists", (OUT / "QUALITY_REPORT_250.md").exists())
    check("traceability report exists", (OUT / "TRACEABILITY_250.md").exists())
    check("semantic audit exists", (OUT / "SEMANTIC_AUDIT_250.md").exists()
          and (OUT / "semantic_audit_250.json").exists())
    check("attribute-specificity audit exists", (OUT / "ATTRIBUTE_SPECIFICITY_AUDIT_250.md").exists()
          and (OUT / "specificity_audit_250.json").exists())
    check("lifecycle audit exists", (OUT / "LIFECYCLE_AUDIT_250.md").exists()
          and (OUT / "lifecycle_audit_250.json").exists())
    check("exception register exists", (OUT / "EXCEPTION_REGISTER_250.md").exists()
          and (OUT / "exception_register_250.json").exists())
    check("every scheme has lifecycle metadata", all(bool(s.get("lifecycle")) for s in rules))
    cust_path = OUT / "custom_attributes_250.json"
    cust = json.loads(cust_path.read_text(encoding="utf-8")) if cust_path.exists() else {}
    check("custom attribute registry exists", bool(cust))
    check("every referenced attribute is resolvable", (cust.get("validation") or {}).get("all_resolvable", False),
          f"errors={len((cust.get('validation') or {}).get('errors', []))}")
    pending = (cust.get("db_registration") or {}).get("pending", [])
    check("all scope-created custom attributes registered", not pending, f"pending={len(pending)}")
    qr = (OUT / "QUALITY_REPORT_250.md").read_text(encoding="utf-8") if (OUT / "QUALITY_REPORT_250.md").exists() else ""
    check("quality report states implementation/semantic/review status",
          all(k in qr for k in ("IMPLEMENTATION:", "SEMANTIC:", "REVIEW REQUIRED")))
    check("manifest totals match", manifest.get("total_requirements") ==
          sum(len(s["requirements"]) for s in rules))

    hard = [c for c in checks if not c[1]]
    print(f"Scope-250 acceptance: {len(checks) - len(hard)}/{len(checks)} checks passed\n")
    for name, ok, detail in checks:
        print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))
    print(f"\nSchemes: {len(rules)}; requirements: {sum(len(s['requirements']) for s in rules)}; "
          f"zero-requirement: {len(zero)}")
    return 0 if not hard else 1


if __name__ == "__main__":
    sys.exit(main())
