"""
Score an extraction run against the independent gold annotations (benchmark/gold/*.json).
Development and evaluation splits are reported separately; only the eval split is the accuracy claim.

Matching: each gold condition is matched one-to-one to an extracted condition that cites an overlapping
statement AND means the same thing (same attribute, or, for custom concepts, similar wording). 'between' is
split into its two bounds on both sides; an exclusion written as "excluded property is_true" and a requirement
written as "is_false" are treated as the same requirement (polarity normalisation).

Logic accuracy is behavioural: both trees are evaluated on random truth assignments of their leaves (matched
leaves share a variable); a scheme's logic is correct only if the two trees always agree. The same assignments
give a 'wrongly eligible' rate (extracted logic says eligible, gold says not).
"""
from __future__ import annotations

import glob
import json
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
NEG = {"is_true": "is_false", "is_false": "is_true", "equals": "not_equals", "not_equals": "equals", "in": "not_in",
       "not_in": "in", "greater_than": "less_than_or_equal", "less_than_or_equal": "greater_than",
       "less_than": "greater_than_or_equal", "greater_than_or_equal": "less_than", "exists": "not_exists",
       "not_exists": "exists"}
POSITIVE = {"is_true", "equals", "in", "greater_than", "greater_than_or_equal", "less_than", "less_than_or_equal", "exists"}
CONDITION_LABELS = {"eligibility_condition", "exclusion", "exception", "priority"}


def toks(s):
    return {t for t in re.findall(r"[a-z0-9]+", (s or "").lower()) if len(t) > 2 and t not in
            {"the", "and", "applicant", "must", "should", "shall", "have", "has", "for", "with", "from", "who", "are", "not"}}


def atoms(c, side):
    """Normalised atomic predicates of one condition (between -> two bounds; polarity -> requirement form)."""
    t = c.get("type") or c.get("condition_type")
    op, val = c.get("operator"), c.get("value")
    flip = (t == "exclusion" and op in POSITIVE) != bool(c.get("negated"))
    parts = [(op, val)]
    if op == "between" and isinstance(val, list) and len(val) == 2:
        parts = [("greater_than_or_equal", val[0]), ("less_than_or_equal", val[1])]
    out = []
    for i, (o, v) in enumerate(parts):
        o2 = NEG.get(o, o) if flip else o
        out.append({"cid": c.get("id") or c.get("condition_id"), "part": i, "flip": flip, "type": t, "op": o2, "value": v,
                    "unit": c.get("unit"), "key": c.get("attribute_key") or "", "stmts": set(c.get("statement_ids") or []),
                    "words": toks(f"{c.get('concept', '')} {c.get('condition_text', '')} {c.get('evidence_quote', '')} "
                                  f"{c.get('source_text', '')} {c.get('attribute_key', '')}"),
                    "status": c.get("attribute_status"), "evidence": c.get("evidence_status"), "side": side})
    return out


def same_value(a, b):
    if isinstance(a, list) or isinstance(b, list):
        A = {str(x).lower() for x in (a if isinstance(a, list) else [a])}
        B = {str(x).lower() for x in (b if isinstance(b, list) else [b])}
        return A == B
    try:
        return abs(float(a) - float(b)) < 1e-6
    except (TypeError, ValueError):
        return str(a).strip().lower() == str(b).strip().lower()


def key_match(g, p):
    gk, pk = g["key"], p["key"]
    if gk and not gk.startswith("custom:") and gk == pk:
        return 1.0
    sim = len(g["words"] & p["words"]) / max(1, len(g["words"] | p["words"]))
    return sim if sim >= 0.2 else 0.0


def match(gold_atoms, pred_atoms):
    pairs, used = [], set()
    cands = []
    for gi, g in enumerate(gold_atoms):
        for pi, p in enumerate(pred_atoms):
            if not (g["stmts"] & p["stmts"]):
                continue
            km = key_match(g, p)
            if km == 0:
                continue
            score = km + (0.5 if g["op"] == p["op"] else 0) + (0.3 if same_value(g["value"], p["value"]) else 0)
            cands.append((score, gi, pi))
    gdone = set()
    for score, gi, pi in sorted(cands, reverse=True):
        if gi in gdone or pi in used:
            continue
        gdone.add(gi)
        used.add(pi)
        pairs.append((gold_atoms[gi], pred_atoms[pi]))
    return pairs


def tree_eval(node, val):
    if node is None:
        return True
    if isinstance(node, str):
        return val(node)
    if "condition_id" in node:
        return val(node["condition_id"])
    items = node.get("items") if "items" in node else node.get("children")
    op = node.get("op")
    vals = [tree_eval(x, val) for x in items]
    if op == "AND":
        return all(vals)
    if op == "OR":
        return any(vals)
    return not any(vals)          # NOT over several children = none of them applies


def logic_check(gold, rec, pairs, rng, gA=None, pA=None, n=400):
    """Compare trees on random truth values. Each atom (a normalised requirement) is a variable; matched atoms
    share one. A tree leaf (a condition) is true when ALL its atoms hold, each read in the leaf's own polarity
    (an exclusion written as 'excluded property is_true' is the negation of its requirement)."""
    shared = {}
    for k, (g, p) in enumerate(pairs):
        shared[id(g)] = shared[id(p)] = f"m{k}"
    gvars, pvars = {}, {}
    for side, atoms_, out in (("g", gA or [], gvars), ("p", pA or [], pvars)):
        for i, a in enumerate(atoms_):
            out.setdefault(a["cid"], []).append((shared.get(id(a), f"{side}{i}"), a["flip"]))
    names = sorted({v for lst in list(gvars.values()) + list(pvars.values()) for v, _ in lst})

    def leaf(vars_, asg):
        def f(cid):
            lst = vars_.get(cid)
            if not lst:
                return True
            req = all(asg[v] for v, _ in lst)           # the normalised requirement holds
            return (not req) if lst[0][1] else req       # literal value of the written condition
        return f
    agree, fe, total = 0, 0, 0
    shared_names = {v for v in names if v.startswith("m")}
    struct_agree = 0
    for _ in range(n):
        asg = {x: rng.random() < 0.5 for x in names}
        g = tree_eval(gold.get("logic"), leaf(gvars, asg))
        p = tree_eval(rec.get("logic_tree"), leaf(pvars, asg))
        # structure-only view: conditions found by only one side are held at "requirement met"
        asg2 = {x: (asg[x] if x in shared_names else True) for x in names}
        g2 = tree_eval(gold.get("logic"), leaf(gvars, asg2))
        p2 = tree_eval(rec.get("logic_tree"), leaf(pvars, asg2))
        struct_agree += g2 == p2
        agree += g == p
        fe += p and not g
        total += 1
    return agree == total, fe / total, struct_agree == total


def rate(a, b):
    return {"value": round(a / b, 4) if b else None, "numerator": a, "denominator": b}


def score_split(golds, recs):
    rng = random.Random(7)
    M = dict.fromkeys(["g", "p", "tp", "g_excl", "tp_excl", "p_excl", "tp_pexcl", "g_exc", "tp_exc", "std_n", "std_ok", "cus_n",
                       "cus_ok", "op_ok", "val_n", "val_ok", "unit_ok", "neg_ok", "ev_ok", "logic_ok", "logic_n",
                       "cov_n", "cov_ok", "lab_n", "lab_ok", "bin_ok", "unres", "stmts", "struct_ok"], 0)
    fe_rates, per_scheme = [], []
    for sid, gold in golds.items():
        rec = recs.get(sid)
        if rec is None:
            continue
        gA = [a for c in gold["conditions"] for a in atoms(c, "g")]
        pA = [a for c in rec["conditions"] for a in atoms(c, "p")]
        pairs = match(gA, pA)
        M["g"] += len(gA)
        M["p"] += len(pA)
        M["tp"] += len(pairs)
        M["g_excl"] += sum(a["type"] == "exclusion" for a in gA)
        M["tp_excl"] += sum(g["type"] == "exclusion" for g, _ in pairs)
        M["p_excl"] += sum(a["type"] == "exclusion" for a in pA)
        M["tp_pexcl"] += sum(p["type"] == "exclusion" for _, p in pairs)
        M["g_exc"] += sum(a["type"] == "exception" for a in gA)
        M["tp_exc"] += sum(g["type"] == "exception" for g, _ in pairs)
        for g, p in pairs:
            if g["key"] and not g["key"].startswith("custom:"):
                M["std_n"] += 1
                M["std_ok"] += g["key"] == p["key"]
            else:
                M["cus_n"] += 1
                M["cus_ok"] += p["status"] in ("proposed", "existing_custom")
            M["op_ok"] += g["op"] == p["op"]
            M["neg_ok"] += (g["op"] in POSITIVE) == (p["op"] in POSITIVE)
            if g["value"] is not None:
                M["val_n"] += 1
                M["val_ok"] += same_value(g["value"], p["value"])
                M["unit_ok"] += (g["unit"] or "").lower().replace("inr", "inr") == (p["unit"] or "").lower()
            M["ev_ok"] += p["evidence"] == "verified" and bool(g["stmts"] & p["stmts"])
        if gold.get("logic") or rec.get("logic_tree"):
            ok, fer, sok = logic_check(gold, rec, pairs, rng, gA, pA)
            M["logic_n"] += 1
            M["logic_ok"] += ok
            M["struct_ok"] += sok
            fe_rates.append(fer)
        glab, plab = gold.get("statements") or {}, rec.get("statement_labels") or {}
        cited = {x for c in rec["conditions"] for x in c["statement_ids"]}
        for s, lab in glab.items():
            M["lab_n"] += 1
            M["lab_ok"] += plab.get(s) == lab
            M["bin_ok"] += (plab.get(s) in CONDITION_LABELS) == (lab in CONDITION_LABELS)
            if lab in CONDITION_LABELS:
                M["cov_n"] += 1
                M["cov_ok"] += s in cited
        M["unres"] += len(rec["unresolved_items"])
        M["stmts"] += rec["coverage"]["statements"]
        per_scheme.append({"scheme_id": sid, "gold": len(gA), "pred": len(pA), "matched": len(pairs),
                           "status": rec["extraction_status"],
                           "missed": [f"{g['cid']}: {g['key']} {g['op']} {g['value']}" for g in gA if not any(g is x for x, _ in pairs)][:12],
                           "extra": [f"{p['cid']}: {p['key']} {p['op']} {p['value']}" for p in pA if not any(p is y for _, y in pairs)][:12]})
    P, R = (M["tp"] / M["p"] if M["p"] else 0), (M["tp"] / M["g"] if M["g"] else 0)
    return {"schemes": len(per_scheme),
            "condition_precision": rate(M["tp"], M["p"]), "condition_recall": rate(M["tp"], M["g"]),
            "condition_f1": round(2 * P * R / (P + R), 4) if P + R else 0,
            "exclusion_recall": rate(M["tp_excl"], M["g_excl"]), "exclusion_precision": rate(M["tp_pexcl"], M["p_excl"]),
            "exception_recall": rate(M["tp_exc"], M["g_exc"]),
            "standard_attribute_mapping": rate(M["std_ok"], M["std_n"]),
            "custom_attribute_discovery": rate(M["cus_ok"], M["cus_n"]),
            "operator_accuracy": rate(M["op_ok"], M["tp"]), "value_accuracy": rate(M["val_ok"], M["val_n"]),
            "unit_accuracy": rate(M["unit_ok"], M["val_n"]), "negation_accuracy": rate(M["neg_ok"], M["tp"]),
            "logic_tree_accuracy": rate(M["logic_ok"], M["logic_n"]),
            "logic_structure_accuracy_found_conditions_only": rate(M["struct_ok"], M["logic_n"]),
            "wrongly_eligible_rate_random_profiles": round(sum(fe_rates) / len(fe_rates), 4) if fe_rates else None,
            "evidence_correctness": rate(M["ev_ok"], M["tp"]),
            "source_coverage": rate(M["cov_ok"], M["cov_n"]),
            "statement_label_accuracy": rate(M["lab_ok"], M["lab_n"]),
            "condition_vs_noncondition_accuracy": rate(M["bin_ok"], M["lab_n"]),
            "unresolved_statement_rate": rate(M["unres"], M["stmts"]),
            "per_scheme": per_scheme}


def main(run_dir):
    sample = {x["scheme_id"]: x for x in json.load(open(os.path.join(HERE, "sample.json")))["sample"]}
    golds = {}
    for p in glob.glob(os.path.join(HERE, "gold", "*.json")):
        g = json.load(open(p, encoding="utf-8"))
        golds[int(g["scheme_id"])] = g
    recs = {}
    for p in glob.glob(os.path.join(run_dir, "schemes", "*.json")):
        r = json.load(open(p, encoding="utf-8"))
        recs[int(r["scheme_id"])] = r
    out = {}
    for split in ("dev", "eval"):
        g = {k: v for k, v in golds.items() if sample.get(k, {}).get("split") == split}
        out[split] = score_split(g, recs)
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    name = os.path.basename(run_dir.rstrip("/\\"))
    json.dump(out, open(os.path.join(HERE, "results", f"{name}_score.json"), "w", encoding="utf-8"), indent=1)
    for split, m in out.items():
        print(f"== {split}: {m['schemes']} schemes")
        for k, v in m.items():
            if k in ("per_scheme", "schemes"):
                continue
            print(f"  {k}: {v['value'] if isinstance(v, dict) else v}" + (f" ({v['numerator']}/{v['denominator']})" if isinstance(v, dict) else ""))
    return out


if __name__ == "__main__":
    main(sys.argv[1])
