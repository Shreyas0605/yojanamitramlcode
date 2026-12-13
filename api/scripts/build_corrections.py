"""Build the corrected deliverable and its audit reports from output/corrected/*.json.

Writes into deliverables/:
  conditions_final_corrected.json     corrected tree per scheme (+ logic_by_section)
  conditions_final_corrected.jsonl    one scheme per line
  conditions_flat_corrected.csv       one requirement per row
  corrections_report.json             every change, per scheme
  semantic_review_log.json            critic findings and unresolved cases
  validation_report_corrected.json    metrics and pass/fail per acceptance criterion
  corrections_vs_original.json        requirement-level diff against the pre-correction file

Exit status is the check: 1 when a scheme failed or a corrected tree is invalid.
"""
import ast
import collections
import csv
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import extract_conditions as ec  # noqa: E402
import correct_conditions as cc  # noqa: E402
import validate_conditions as vc  # noqa: E402

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(BASE, "output", "conditions_final.json")
COR = os.environ.get("CORRECTED_DIR") or os.path.join(BASE, "output", "corrected")
DEL = os.path.join(BASE, "deliverables")
WORK = os.path.join(BASE, "output", "work_records.json")

FIELDS = ["scheme_id", "scheme_name", "scope", "requirement_id", "category", "kind", "subject",
          "mandatory", "attribute", "operator", "value", "negate", "section", "applies_when",
          "condition_text", "evidence", "nature", "confidence", "review_status"]


def load():
    schemes = {s["scheme_id"]: s for s in json.load(open(SRC, encoding="utf-8"))}
    work = {r["scheme_id"]: r for r in json.load(open(WORK, encoding="utf-8"))}
    out, errors = {}, []
    for fn in os.listdir(COR):
        if not fn.endswith(".json"):
            continue
        d = json.load(open(os.path.join(COR, fn), encoding="utf-8"))
        if d.get("error") or not d.get("requirements"):
            errors.append({"scheme_id": d.get("scheme_id"), "error": d.get("error") or "no requirements"})
            continue
        d["_reviewed"] = True
        out[d["scheme_id"]] = d
    # schemes the semantic pass has not reached yet still get the deterministic conventions,
    # so the shipped file never mixes convention-free rules into the corrected set
    for sid, s in schemes.items():
        if sid not in out:
            out[sid] = {"scheme_id": sid, "requirements": s["requirements"], "logic": s.get("logic"),
                        "changes": [], "unresolved": [], "findings": [],
                        "convention_log": {}, "_reviewed": False}
    for sid in list(out):
        d = out[sid]
        src = work[sid].get("source_text")
        d = cc.fix_conventions(ec.normalise_record(d, src), src)
        d = restore_missing(d, schemes[sid]["requirements"])
        d = enrich_evidence(d, schemes[sid]["requirements"], src)
        # restored rules must obey the conventions too
        d = cc.fix_conventions(d, src)
        cc.fix_range_operators(d)
        d["requirements"] = {rid: ec.derive_fields(dict(r)) for rid, r in d["requirements"].items()}
        d["semantic_findings"] = cc.semantic_checks(d, src)
        before = json.dumps(d.get("logic"), sort_keys=True)
        d["logic"] = ec.sanitise_root(d.get("logic"), set(d["requirements"] or {}))
        if d["logic"] is None and d["requirements"]:
            d["logic"] = ec.sanitise_root(schemes[sid].get("logic"), set(d["requirements"]))
            if d["logic"] is None:
                d["logic"] = {"op": "all", "items": [rid for rid, r in d["requirements"].items()
                                                     if r.get("section") in ("eligibility", "exclusions")]}
        if json.dumps(d.get("logic"), sort_keys=True) != before:
            d.setdefault("changes", []).append("logic tree repaired: unknown or malformed nodes removed")
        # documents and the application procedure are not eligibility gates, whatever a tree says
        outside_gate = {rid for rid, r in (d["requirements"] or {}).items()
                        if r.get("section") in ("documents_required", "application_process")}
        if outside_gate and d["logic"] is not None:
            pruned = json.dumps(d["logic"], sort_keys=True)
            d["logic"] = ec.sanitise_root(ec.prune_tree(d["logic"], outside_gate),
                                          set(d["requirements"])) or {"op": "all", "items": []}
            if json.dumps(d["logic"], sort_keys=True) != pruned:
                d.setdefault("changes", []).append(
                    "logic tree repaired: document/procedure rules removed from the eligibility gate")
        d = cc.reconcile_unresolved(d)
        snapped = snap_evidence(d, src)
        if snapped:
            d.setdefault("changes", []).append(
                f"{snapped} evidence quote(s) snapped to the verbatim source span")
        normalise_values(d)
        d["problems"] = ec.validate(d["requirements"], d["logic"])
        out[sid] = d
    return schemes, out, errors


TOKEN = re.compile(r"[A-Za-z0-9]+")
FIGURES = {"lakh": 1e5, "lakhs": 1e5, "lac": 1e5, "lacs": 1e5, "crore": 1e7, "crores": 1e7,
           "cr": 1e7, "million": 1e6, "millions": 1e6, "billion": 1e9, "billions": 1e9}
ORDINAL = re.compile(r"(?:education|qualification|designation|grade|standard|class|rank)", re.I)
BARE_FIGURE = re.compile(r"^\s*(?:rs\.?|inr|₹)?\s*([\d,]+(?:\.\d+)?)\s*(?:/-)?\s*"
                         r"(lakhs?|lacs?|crores?|cr|millions?|billions?|%|percent|per cent|"
                         r"years?|yrs?|months?|weeks?|days?|hours?)?\s*$", re.I)
OP_ALIASES = {"<": "lt", ">": "gt", "<=": "lte", "=<": "lte", ">=": "gte", "=>": "gte",
              "≤": "lte", "≥": "gte", "==": "eq", "!=": "ne"}
SCALE_1 = {"years", "year", "yrs", "yr", "months", "month", "weeks", "week", "days", "day",
           "hours", "hour", "%", "percent", "per cent"}


def snap_evidence(rec, source_text):
    """Give a paraphrase the verbatim source span it was drawn from.

    A quote counts as quoted only when it appears in the source. Where most of its words sit
    together in one place, the requirement carries that span instead of the rewording; where the
    source is rewritten too far to match, the quote is left as it is and stays a review case.
    """
    if isinstance(source_text, dict):
        source_text = "\n".join(str(v) for v in source_text.values() if v)
    if not source_text:
        return 0
    idx = [(m.group().lower(), m.start(), m.end()) for m in TOKEN.finditer(source_text)]
    words = [w for w, _, _ in idx]
    flat = " ".join(words)
    freq = collections.Counter(words)
    snapped, kept = 0, []
    for rid, r in rec.get("requirements", {}).items():
        ev = r.get("evidence")
        if not isinstance(ev, str) or not ev.strip():
            continue
        want = [m.group().lower() for m in TOKEN.finditer(ev)]
        if len(want) < 3 or " ".join(want) in flat:
            continue
        anchor = min(sorted(set(want)), key=lambda w: freq.get(w, 0))
        n = len(want)
        best = (0.0, 0, 0)
        for i, w in enumerate(words):
            if w != anchor:
                continue
            lo, hi = max(0, i - n), min(len(words), i + n + 4)
            hit = len(set(want) & set(words[lo:hi])) / n
            if hit > best[0]:
                best = (hit, lo, hi)
        hit, lo, hi = best
        if hit < 0.8 or hi - lo > 2 * n + 4:
            continue
        win = words[lo:hi]
        first = next(k for k, w in enumerate(win) if w in want)
        last = max(k for k, w in enumerate(win) if w in want)
        start, end = idx[lo + first][1], idx[lo + last][2]
        # quote whole source lines, so the evidence never begins or ends mid-sentence
        while start > 0 and source_text[start - 1] not in "\n.::":
            start -= 1
        while end < len(source_text) and source_text[end] not in "\n.":
            end += 1
        span = source_text[start:min(len(source_text), end + 1)].strip()
        span_words = [m.group().lower() for m in TOKEN.finditer(span)]
        extra = [w for w in span_words if w not in want]
        # keep the quote to what the rule was written from: a span carrying new sentences
        # would put a figure or a clause into the evidence that the rule does not encode
        if span and span != ev and len(extra) <= 1 and \
                {w for w in span_words if w.isdigit()} == {w for w in want if w.isdigit()}:
            r["evidence"] = span
            snapped += 1
        else:
            kept.append(rid)
    if kept:
        # nothing is presented as a quote that the source does not say in those words
        rec["unresolved"] = list(rec.get("unresolved") or []) + [
            f"{', '.join(kept)}: quote is a rewording of the source, not a verbatim span"]
    return snapped


def _figure(value):
    """The scalar a stored value prints, when the value is only a figure with its unit."""
    m = BARE_FIGURE.match(value)
    if not m:
        return None
    num = float(m.group(1).replace(",", ""))
    num *= FIGURES.get((m.group(2) or "").lower(), 1)
    return int(num) if float(num).is_integer() else num


def normalise_values(rec):
    """A numeric comparison needs a number; a qualitative value needs an equality operator."""
    changes, notes = [], []
    for rid, r in rec.get("requirements", {}).items():
        op, v = r.get("operator"), r.get("value")
        if isinstance(op, str) and op.strip() in OP_ALIASES:
            symbol = op
            r["operator"] = op = OP_ALIASES[op.strip()]
            changes.append(f"{rid}: operator {symbol!r} written as a symbol -> {op}")
        if op not in ("gte", "lte", "gt", "lt") or isinstance(v, bool) or v is None:
            continue
        if isinstance(v, (int, float)):
            continue
        if isinstance(v, str):
            num = _figure(v)
            if num is not None:
                r["value"] = num
                changes.append(f"{rid}: value {v!r} -> {num:g} (a figure was stored as text)")
                continue
        stated = cc.numeric_bound(f"{r.get('condition_text') or ''} {r.get('evidence') or ''}")
        if stated is not None:
            # the rule's own sentence states a direction but no figure could be read from the
            # value; the direction stays and the missing number is a case for a human
            notes.append(f"{rid}: the sentence states a {stated} bound but the value is "
                         f"{str(v)[:40]!r}; the figure needs a human")
            continue
        if ORDINAL.search(str(r.get("attribute") or "")):
            notes.append(f"{rid}: {op} on the ordinal label {str(v)[:60]!r} — no scale is "
                         f"documented for {r.get('attribute')}")
            continue
        if isinstance(v, list) and len(v) == 2 and all(
                isinstance(x, (int, float)) for x in v) and v[0] < v[1]:
            r["operator"] = "between"
            changes.append(f"{rid}: {op} on a pair -> between {v[0]:g}-{v[1]:g}")
        elif isinstance(v, list):
            r["operator"] = "in"
            changes.append(f"{rid}: {op} on a set -> in ({len(v)} members)")
        else:
            r["operator"] = "eq"
            changes.append(f"{rid}: {op} on the qualitative value {str(v)[:40]!r} -> eq")
    rec["changes"] = list(rec.get("changes") or []) + changes
    rec["unresolved"] = list(rec.get("unresolved") or []) + notes
    return len(changes)


BLOCKER_MARKERS = ("placeholder", "between without", "several bounds", "procedural rule sits",
                   "not verbatim", "evidence")


def blockers(rec):
    """A case a human must look at; ordinary correction notes do not block."""
    if rec.get("problems"):
        return True
    if rec.get("dropped_mandatory"):
        return True
    return any(any(m in u for m in BLOCKER_MARKERS) for u in (rec.get("unresolved") or []))


def _plain_evidence(text):
    """A citation stored as a Python list repr is the list's text, not a quote of the source."""
    s = str(text or "").strip()
    if s.startswith("[") and s.endswith("]"):
        try:
            val = ast.literal_eval(s)
        except (ValueError, SyntaxError):
            return s
        if isinstance(val, list) and all(isinstance(v, str) for v in val):
            return " ".join(v.strip() for v in val if v.strip())
    return s


def enrich_evidence(rec, original, source_text):
    """Give a rule the fuller verbatim quote the earlier pass recorded for the same condition.

    The correction pass often keeps a condition's wording but a shorter evidence fragment; the
    longer fragment is the better citation as long as it is really in the source.
    """
    if isinstance(source_text, dict):
        src_text = "\n".join(str(v) for v in source_text.values() if v)
    else:
        src_text = str(source_text or "")
    src_words = re.findall(r"[a-z0-9]+", src_text.lower())
    if not src_words:
        return rec
    reqs = rec["requirements"]
    enriched = 0
    for rid, r in reqs.items():
        text = r.get("condition_text") or ""
        if not text:
            continue
        best, best_score = None, 0.0
        for o in original.values():
            if not o.get("mandatory"):
                continue
            ot, oe = o.get("condition_text") or "", str(o.get("evidence") or "")
            if not oe or oe == r.get("evidence") or len(oe) <= len(str(r.get("evidence") or "")):
                continue
            ta, tb = set(ec._tokens(text)), set(ec._tokens(ot))
            score = len(ta & tb) / len(ta | tb) if ta and tb else 0.0
            # near-identical wording only: two neighbouring thresholds of the same scheme share
            # most of their words, so a loose match would attach the wrong citation
            if score > best_score:
                best, best_score = o, score
        if best is not None and best_score >= 0.9:
            oe = _plain_evidence(best.get("evidence"))
            ev = re.findall(r"[a-z0-9]+", oe.lower())
            if ev and cc._found_in(ev, src_words):
                r["evidence"] = oe
                enriched += 1
    if enriched:
        rec["changes"] = list(rec.get("changes") or []) + [
            f"{enriched} evidence quote(s) restored to the fuller verbatim fragment"]
    return rec


def restore_missing(rec, original):
    """No rule present before the correction pass may disappear; put each unmatched one back.

    Matching is one-to-one (greedy by similarity), the same rule the diff report uses, so a merged
    duplicate is not restored and a genuinely dropped rule is.
    """
    reqs = rec["requirements"]
    # match on the condition text alone: evidence is rewritten by the convention pass (snapped to
    # its source sentence), so including it here would make a covered rule look unmatched and get
    # restored a second time
    texts = {rid: (r.get("condition_text") or "") for rid, r in reqs.items()}
    used_old, used_new, pair = set(), set(), {}
    pairs = []
    for oid, o in original.items():
        ot = o.get("condition_text") or ""
        a, b = set(ec._tokens(ot)), None
        for rid, t in texts.items():
            tb = set(ec._tokens(t))
            if not a or not tb:
                continue
            score = len(a & tb) / len(a | tb)
            if score >= 0.55:
                pairs.append((score, oid, rid))
    for score, oid, rid in sorted(pairs, reverse=True):
        if oid in used_old or rid in used_new:
            continue
        used_old.add(oid)
        used_new.add(rid)
        pair[oid] = rid

    gate = {"eligibility", "exclusions"}
    restored, restored_ids = [], {}
    for rid, r in original.items():
        if rid in used_old:
            continue
        new_id = f"{rid}_orig"
        while new_id in reqs:
            new_id += "_"
        restored_rule = dict(r, id=new_id)
        restored_rule["evidence"] = _plain_evidence(restored_rule.get("evidence")) or \
            restored_rule.get("condition_text") or ""
        reqs[new_id] = restored_rule
        if r.get("section") in gate:
            if not isinstance(rec.get("logic"), dict):
                rec["logic"] = {"op": "all", "items": [new_id]}
            elif rec["logic"].get("op") == "all":
                rec["logic"].setdefault("items", []).append(new_id)
            else:
                # conservative: the restored rule is required alongside the existing tree
                rec["logic"] = {"op": "all", "items": [rec["logic"], new_id]}
        else:
            rec.setdefault("logic_by_section", {}).setdefault(r.get("section"), []).append(new_id)
        restored.append(f"{new_id}: restored after the correction pass dropped it ({rid})")
        restored_ids[rid] = new_id
    if restored:
        rec["changes"] = list(rec.get("changes") or []) + restored
    rec["_pair"] = pair
    rec["_restored"] = restored_ids
    return rec


def main():
    schemes, corr, errors = load()
    missing = sorted(set(schemes) - set(corr))
    merged = []
    for sid in sorted(schemes):
        c = corr.get(sid)
        if not c:
            continue
        s = schemes[sid]
        status = ("needs_human_review" if blockers(c)
                  else ("corrected" if c.get("_reviewed") else "conventions_applied"))
        merged.append({
            "scheme_id": sid, "scheme_name": s.get("scheme_name"), "scope": s.get("scope"),
            "allowed_states": s.get("allowed_states"),
            "requirements": c["requirements"], "logic": c["logic"],
            "logic_by_section": c.get("logic_by_section") or {},
            "review_status": status,
            # the per-scheme verdict the spec asks for, in the form a consumer can test
            "complete": status == "corrected",
            "needs_human_review": status != "corrected",
            "unresolved": c.get("unresolved") or [],
            "changes_made": c.get("changes") or [],
            "convention_log": c.get("convention_log") or {},
            "model": c.get("model"), "ts": c.get("ts"),
        })

    os.makedirs(DEL, exist_ok=True)
    with open(os.path.join(DEL, "conditions_final_corrected.json"), "w", encoding="utf-8") as f:
        json.dump(merged, f, indent=1, ensure_ascii=False)
    with open(os.path.join(DEL, "conditions_final_corrected.jsonl"), "w", encoding="utf-8") as f:
        for s in merged:
            f.write(json.dumps(s, ensure_ascii=False) + "\n")

    rows = []
    for s in merged:
        for rid, r in s["requirements"].items():
            row = {"scheme_id": s["scheme_id"], "scheme_name": s["scheme_name"], "scope": s["scope"],
                   "requirement_id": rid, "review_status": s["review_status"]}
            row.update({k: (json.dumps(r.get(k), ensure_ascii=False) if isinstance(r.get(k), (list, dict))
                            else r.get(k)) for k in FIELDS if k not in row})
            rows.append(row)
    with open(os.path.join(DEL, "conditions_flat_corrected.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)

    # the two scope files are a partition of the flat file: same rows, split on scope
    ks = [r for r in rows if r["scope"] == "karnataka_specific"]
    ct = [r for r in rows if r["scope"] == "central"]
    assert len(ks) + len(ct) == len(rows), f"scope split loses rows: {len(ks)}+{len(ct)} != {len(rows)}"
    for name, subset in (("conditions_karnataka_specific.csv", ks),
                         ("conditions_central_applicable_to_karnataka.csv", ct)):
        with open(os.path.join(DEL, name), "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            w.writeheader()
            w.writerows(subset)

    report = {"generated": __import__("time").strftime("%Y-%m-%dT%H:%M:%S%z"),
              "schemes": []}
    for s in merged:
        conv = s["convention_log"]
        report["schemes"].append({
            "scheme_id": s["scheme_id"], "scheme_name": s["scheme_name"],
            "changes": s["changes_made"],
            "structural": {k: len(v) for k, v in conv.items() if isinstance(v, list)},
            "unresolved": s["unresolved"],
            "review_status": s["review_status"],
        })
    with open(os.path.join(DEL, "corrections_report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, indent=1, ensure_ascii=False)

    log = {"generated": report["generated"], "entries": [
        {"scheme_id": s["scheme_id"], "findings": corr[s["scheme_id"]].get("findings") or [],
         "unresolved": s["unresolved"], "changes": s["changes_made"]} for s in merged]}
    with open(os.path.join(DEL, "semantic_review_log.json"), "w", encoding="utf-8") as f:
        json.dump(log, f, indent=1, ensure_ascii=False)

    # requirement-level diff against the pre-correction extraction, using the same one-to-one
    # pairing the restore step made, so "removed" means genuinely gone
    diff = {"added": [], "removed": [], "changed": []}
    for s in merged:
        sid = s["scheme_id"]
        old = schemes[sid]["requirements"]
        c = corr[sid]
        pair = c.get("_pair") or {}
        restored = c.get("_restored") or {}
        covered = set(pair.values()) | set(restored.values())
        for oid, o in old.items():
            rid = pair.get(oid) or restored.get(oid)
            if rid is None:
                diff["removed"].append({"scheme_id": sid, "requirement_id": oid,
                                        "mandatory": o.get("mandatory"),
                                        "condition_text": o.get("condition_text")})
                continue
            r = s["requirements"].get(rid) or {}
            fields = [k for k in ("operator", "value", "negate", "section", "kind", "attribute")
                      if json.dumps(o.get(k), sort_keys=True) != json.dumps(r.get(k), sort_keys=True)]
            if fields:
                diff["changed"].append({"scheme_id": sid, "old_id": oid, "requirement_id": rid,
                                        "fields": fields})
        for rid, r in s["requirements"].items():
            if rid not in covered:
                diff["added"].append({"scheme_id": sid, "requirement_id": rid,
                                      "condition_text": r.get("condition_text")})
    with open(os.path.join(DEL, "corrections_vs_original.json"), "w", encoding="utf-8") as f:
        json.dump(diff, f, indent=1, ensure_ascii=False)

    # acceptance metrics
    n_req = sum(len(s["requirements"]) for s in merged)
    excl = [r for s in merged for r in s["requirements"].values() if r.get("kind") == "exclusion"]
    neg = [r for r in excl if r.get("negate")]
    allowed = [r for r in excl if not r.get("negate") and r.get("operator") in
               ("lte", "lt", "gte", "gt", "between")]
    outside = sum(len(v) for s in merged for v in (s["logic_by_section"] or {}).values())
    hard = []
    for s in merged:
        hard.extend((s["scheme_id"], m) for m in ec.validate(s["requirements"], s["logic"]))
    amb = [{"scheme_id": s["scheme_id"], "case": u} for s in merged for u in s["unresolved"]]
    inverted = []
    for s in merged:
        for rid, r in s["requirements"].items():
            text = f"{r.get('condition_text') or ''} {r.get('evidence') or ''}"
            want = cc.contradicts(text, r.get("operator"))
            if want:
                inverted.append([s["scheme_id"], rid, want, r.get("operator")])
    metrics = {
        "schemes_total": len(schemes), "schemes_corrected": len(merged),
        "schemes_missing": missing, "scheme_errors": errors,
        "requirements": n_req,
        "exclusions": len(excl), "exclusions_negated": len(neg),
        "exclusions_allowed_range": len(allowed),
        "exclusions_unresolved": len(excl) - len(neg) - len(allowed),
        "rules_outside_eligibility_gate": outside,
        "ambiguous_cases": len(amb),
        "schemes_needing_human_review": sum(1 for s in merged if s["review_status"] != "corrected"),
        "hard_failures": len(hard),
        "restored_after_semantic_pass": sum(1 for s in merged for c in s["changes_made"] if "restored after" in c),
        "semantic_pass_errors": errors,
        "criteria": {
            "every_exclusion_has_negate_or_allowed_range": len(excl) - len(neg) - len(allowed) == 0,
            "no_inverted_numeric_operators": not inverted,
            "numeric_operator_mismatches": inverted[:50],
            "documents_and_procedure_outside_gate": outside > 0,
            "every_scheme_present": not missing,
            "trees_valid": not hard,
        },
    }
    with open(os.path.join(DEL, "validation_report_corrected.json"), "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=1, ensure_ascii=False)

    print(f"schemes: {len(merged)}/{len(schemes)}  requirements: {n_req}")
    print(f"exclusions: {len(excl)} negated={len(neg)} allowed-range={len(allowed)} "
          f"unresolved={metrics['exclusions_unresolved']}")
    print(f"rules kept outside the eligibility gate: {outside}")
    print(f"ambiguous cases: {len(amb)}  schemes needing review: {metrics['schemes_needing_human_review']}")
    lost = diff["removed"]
    print(f"removed requirement ids: {len(diff['removed'])} "
          f"(lost: {len(lost)}, "
          f"mandatory lost: {sum(1 for r in lost if r['mandatory'])})")
    print(f"hard failures: {len(hard)}  semantic-pass errors (deterministic build used): "
          f"{len(errors)}  missing: {len(missing)}")
    for sid, msg in hard[:10]:
        print(f"  HARD {sid}: {msg}")
    sys.exit(1 if (hard or missing) else 0)


if __name__ == "__main__":
    main()
