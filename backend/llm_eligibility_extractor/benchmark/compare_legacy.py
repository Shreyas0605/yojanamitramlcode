"""
Final audit comparison: original text vs the catalogue's LEGACY structured conditions vs the new LLM extraction,
all scored against the same independent gold annotations with the same scorer.

    python benchmark/compare_legacy.py <run_dir>     -> benchmark/results/<run>_comparison.json + .md

The v0.5.0 deterministic extractor named in the brief is not present in this repository; the legacy baseline
here is the 21,521 structured conditions shipped in data/scheme_catalog.json.gz (field/operator/value rows).
Legacy rows carry no statement ids, so each is linked to the statement that contains its source_fragment when
one does (rows whose fragment is e.g. 'title_inference' cannot be traced and therefore cannot match).
"""
from __future__ import annotations

import glob
import gzip
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
from lee.preprocess import preprocess  # noqa: E402
import score  # noqa: E402

FIELD = {"category": "social_category", "annual_income": "annual_family_income", "residence": "residence_area",
         "residence_type": "residence_area", "land_ownership_size": "land_size_acres", "has_income_cert": "has_income_certificate"}
OP = {"eq": "equals", "neq": "not_equals", "one_of": "in", "in": "in", "not_one_of": "not_in", "gte": "greater_than_or_equal",
      "lte": "less_than_or_equal", "gt": "greater_than", "lt": "less_than", "exists": "exists", "not_exists": "not_exists",
      "boolean": "is_true"}


def legacy_record(scheme_row, rows):
    sch = preprocess(scheme_row)
    conds = []
    for i, r in enumerate(rows):
        try:
            val = json.loads(r["value"]) if isinstance(r["value"], str) else r["value"]
        except ValueError:
            val = r["value"]
        if isinstance(val, str):
            val = val.lower()
        elif isinstance(val, list):
            val = [v.lower() if isinstance(v, str) else v for v in val]
        op = OP.get(r["operator"], r["operator"])
        if isinstance(val, bool) and op == "equals":
            op, val = ("is_true" if val else "is_false"), None
        frag = " ".join((r.get("source_fragment") or "").split()).lower()
        sids = [s.id for s in sch.statements if frag and len(frag) > 8 and frag[:60] in " ".join(s.text.split()).lower()]
        conds.append({"condition_id": f"L{i + 1}", "condition_type": "inclusion", "attribute_key": FIELD.get(r["field"], r["field"]),
                      "attribute_status": "existing_standard", "operator": op, "value": val, "unit": None, "negated": False,
                      "statement_ids": sids, "condition_text": f"{r['field']} {r['operator']} {r['value']}",
                      "source_text": r.get("source_fragment") or "", "evidence_status": "verified" if sids else "not_found"})
    tree = {"node_id": "N1", "op": "AND", "children": [{"condition_id": c["condition_id"]} for c in conds]} if conds else None
    return {"conditions": conds, "logic_tree": tree, "unresolved_items": [], "statement_labels": {},
            "coverage": {"statements": len(sch.statements)}, "extraction_status": "legacy"}


V05_ZIP = os.path.join(os.path.dirname(os.path.dirname(HERE)), "deterministic_extractor", "EXTRACTOR_V0_5_FULL_OUTPUT.zip")
V05_OP = {"lte": "less_than_or_equal", "gte": "greater_than_or_equal", "lt": "less_than", "gt": "greater_than",
          "is_false": "is_false", "is_true": "is_true", "mentioned": "exists", "between_inclusive_unspecified": "between"}
V05_LABEL = {"eligibility_condition": "eligibility_condition", "eligibility_condition_candidate": "eligibility_condition",
             "non_eligibility_information": "description", "ambiguous_requiring_review": "ambiguous",
             "duplicate_statement": "irrelevant"}


def _n(s):
    return " ".join("".join(ch.lower() if ch.isalnum() else " " for ch in (s or "")).split())


def v05_record(scheme_row, v):
    """v0.5.0 checkpoint record -> the scorer's record format, WITHOUT improving it (no operator stays None,
    unmapped attributes stay unmapped). Its logic is what it implies: AND of inclusions, NOT of exclusions."""
    sch = preprocess(scheme_row)
    stm = [(s.id, s.section, _n(s.text)) for s in sch.statements]

    def sids(field, sentence):
        q = _n(sentence)[:60]
        return [i for i, sec, t in stm if sec == field and q and (q in t or t[:60] in _n(sentence))]
    conds = []
    for i, c in enumerate(v["conditions"]):
        m = c.get("attribute_mapping") or {}
        st = {"mapped_existing": "existing_standard", "proposed_pending_review": "proposed"}.get(m.get("status"), "unresolved")
        ids = sids(c.get("source_field"), c.get("source_sentence"))
        conds.append({"condition_id": f"V{i + 1}", "condition_type": c.get("kind", "inclusion"),
                      "attribute_key": m.get("attribute_key") or "", "attribute_status": st,
                      "operator": V05_OP.get(c.get("operator")), "value": c.get("value"), "unit": c.get("unit"),
                      "negated": bool(c.get("negated")), "statement_ids": ids, "condition_text": c.get("condition_text") or "",
                      "source_text": c.get("source_sentence") or "", "evidence_status": "verified" if ids else "not_found"})
    inc = [{"condition_id": c["condition_id"]} for c in conds if c["condition_type"] == "inclusion"]
    exc = [{"condition_id": c["condition_id"]} for c in conds if c["condition_type"] == "exclusion"]
    kids = inc + ([{"node_id": "NX", "op": "NOT", "children": exc}] if exc else [])
    labels = {}
    for a in v.get("statement_audit") or []:
        for i in sids(a.get("source_field"), a.get("source_sentence")):
            labels.setdefault(i, V05_LABEL.get(a.get("classification"), "description"))
    return {"conditions": conds, "logic_tree": {"node_id": "N1", "op": "AND", "children": kids} if kids else None,
            "unresolved_items": v.get("unresolved") or [], "statement_labels": labels,
            "coverage": {"statements": len(sch.statements)}, "extraction_status": "v0.5"}


def main(run_dir):
    cat = json.load(gzip.open(os.path.join(os.path.dirname(HERE), "inputs", "catalogue.json.gz"), "rt", encoding="utf-8"))
    by_id = {s["id"]: s for s in cat["schemes"]}
    rows = {}
    for c in cat["conditions"]:
        rows.setdefault(c["scheme_id"], []).append(c)
    sample = {x["scheme_id"]: x for x in json.load(open(os.path.join(HERE, "sample.json")))["sample"]}
    golds = {int(json.load(open(p, encoding="utf-8"))["scheme_id"]): json.load(open(p, encoding="utf-8"))
             for p in glob.glob(os.path.join(HERE, "gold", "*.json"))}
    new = {}
    for p in glob.glob(os.path.join(run_dir, "schemes", "*.json")):
        r = json.load(open(p, encoding="utf-8"))
        new[int(r["scheme_id"])] = r
    import zipfile
    z = zipfile.ZipFile(V05_ZIP) if os.path.exists(V05_ZIP) else None
    v05dir = next((n.split("checkpoint_records")[0] for n in z.namelist() if "checkpoint_records/" in n), None) if z else None
    out = {}
    for split in ("dev", "eval"):
        g = {k: v for k, v in golds.items() if sample.get(k, {}).get("split") == split}
        legacy = {k: legacy_record(by_id[k], rows.get(k, [])) for k in g}
        out[split] = {"legacy_structured_conditions": score.score_split(g, legacy)}
        if z:
            v05 = {k: v05_record(by_id[k], json.loads(z.read(f"{v05dir}checkpoint_records/{k}.json"))) for k in g}
            out[split]["v0_5_deterministic"] = score.score_split(g, v05)
        out[split]["llm_extraction"] = score.score_split(g, new)
    name = os.path.basename(run_dir.rstrip("/\\"))
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    json.dump(out, open(os.path.join(HERE, "results", f"{name}_comparison.json"), "w", encoding="utf-8"), indent=1)
    keys = ["condition_precision", "condition_recall", "condition_f1", "exclusion_recall", "exception_recall",
            "standard_attribute_mapping", "operator_accuracy", "value_accuracy", "negation_accuracy",
            "logic_tree_accuracy", "wrongly_eligible_rate_random_profiles", "evidence_correctness", "source_coverage",
            "condition_vs_noncondition_accuracy", "unresolved_statement_rate"]
    L = [f"# Comparison against the independent gold set: {name}", "",
         "Legacy = the catalogue's structured conditions; v0.5 = deterministic_extractor output (read from its zip, unchanged).", ""]
    for split in ("eval", "dev"):
        n = max(out[split]["llm_extraction"]["schemes"], out[split]["legacy_structured_conditions"]["schemes"])
        sides = [x for x in ("legacy_structured_conditions", "v0_5_deterministic", "llm_extraction") if x in out[split]]
        L += [f"## {split} split ({n} schemes; new extraction covers {out[split]['llm_extraction']['schemes']})", "",
              "| Metric | " + " | ".join(sides) + " |", "|---" * (len(sides) + 1) + "|"]
        for k in keys:
            vals = []
            for side in sides:
                v = out[split][side][k]
                vals.append("–" if v is None else (f"{100 * v['value']:.1f}% ({v['numerator']}/{v['denominator']})"
                                                     if isinstance(v, dict) and v["value"] is not None else
                                                     ("–" if isinstance(v, dict) else f"{100 * v:.1f}%")))
            L.append(f"| {k.replace('_', ' ')} | " + " | ".join(vals) + " |")
        L.append("")
    open(os.path.join(HERE, "results", f"{name}_comparison.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main(sys.argv[1])
