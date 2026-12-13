"""Build the explicit clarification queue for every scheme that is not fully
corrected.

Reads deliverables/conditions_final_corrected.json plus the per-scheme
checkpoints in output/corrected/, classifies every open note into a small set
of question types, and writes reports/human_review_queue.{csv,md,html}.

Run: python3 scripts/human_review_report.py
"""
import csv
import difflib
import json
import os
import re
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(BASE, "deliverables", "conditions_final_corrected.json")
CKPT = os.path.join(BASE, "output", "corrected")
OUT = os.path.join(BASE, "reports", "human_review_queue")

DROP_RE = re.compile(r"^(\S+?): mandatory requirement dropped without replacement: (.*)$", re.S)
ID_RE = re.compile(r"^([A-Z][A-Z0-9]*(?:_[A-Za-z0-9]+)+|R\d+[A-Z]?)\b")
ID_PREFIX_RE = re.compile(
    r"^(?:orig:\s*)?(?:[A-Z][A-Z0-9_]*(?:/[A-Z0-9_]+)?(?:\s*,\s*)?)+\s*:\s*")


def rule_id(note):
    m = ID_RE.match(note.strip())
    return m.group(1) if m else ""

TYPES = {
    "kept_out_of_gate_by_section": (
        "Rule kept, but as a non-gating document/process rule",
        "The rule survives under the same id in a documents/process/benefits/exclusions section, "
        "so the text was not lost; it simply does not gate eligibility.",
        "Confirm the rule is a document/procedure statement rather than a condition."),
    "moved_out_of_gate": (
        "Rule moved out of the eligibility gate",
        "The rule survives under an _orig id in a documents/process/benefits section, so nothing "
        "was lost, but it no longer gates eligibility.",
        "Confirm the rule is really a document/procedure/benefit statement, not a condition."),
    "nonmandatory": (
        "Rule kept but marked optional",
        "The rule sits in eligibility but is flagged non-mandatory, so failing it does not "
        "disqualify an applicant.",
        "Confirm the source makes it optional; if not, set it mandatory and wire it into the tree."),
    "unwired": (
        "Rule is mandatory but not in the logic tree",
        "The rule is marked mandatory yet the tree never references it, so it is never checked.",
        "Wire the rule into the tree, or correct its mandatory flag."),
    "stale_note": (
        "Note claims a loss that the data does not show",
        "The rule is present and mandatory and the tree uses it: the 'dropped' note is stale.",
        "No data change; delete the stale note when the queue is signed off."),
    "text_kept_elsewhere": (
        "Rule text survives under a different id",
        "The dropped rule's wording is still in the scheme under another rule id, so the "
        "question is only whether that surviving rule is placed and gated correctly.",
        "Confirm the surviving rule covers this requirement and sits in the right section."),
    "dropped_missing": (
        "Rule id gone, no close match left in the scheme",
        "The rule id is gone and no current rule carries its wording closely: either real "
        "information loss or the text was reworded, and only a person can tell which.",
        "Read the three nearest rules listed here and restore the rule if none covers it."),
    "band_envelope": (
        "Slab limits collapsed into one range",
        "The source gives different limits for different bands, but the rule stores a single "
        "outer range, so a value inside the range may be wrongly accepted.",
        "Split into per-band rules using the slab edges in the source; if the source never "
        "prints them, keep the envelope and record that limitation."),
    "placeholder_value": (
        "No usable value in the source",
        "The rule carries a placeholder or an open-ended reference instead of a checkable value, "
        "so it cannot be evaluated mechanically.",
        "Supply the concrete threshold/list from the scheme guidelines, or mark the rule unverifiable."),
    "unreadable_bound": (
        "Bound cannot be read as a number",
        "The sentence states a limit but the value is not a usable figure (or the field's scale is "
        "undefined), so the rule cannot be evaluated.",
        "Supply the numeric limit or mark the rule unverifiable."),
    "range_collapsed": (
        "Two-sided range stored as a one-sided bound",
        "The sentence gives both a lower and an upper limit, but the rule keeps only one side, so "
        "applicants beyond the other end are not excluded.",
        "Store the range (gte + lte) or confirm which single bound governs."),
    "operator_changed": (
        "Operator differs from the sentence",
        "The stored comparison differs from what the sentence says (for example gt stored as gte, "
        "which admits the boundary value).",
        "Confirm which reading is right; at a boundary this changes who qualifies."),
    "gap_statement": (
        "Leftover gap-pass statement",
        "A statement the gap pass could not turn into a clean condition (a header or loose prose).",
        "Decide whether it carries a condition; if not, drop it."),
    "evidence_drift": (
        "Evidence quote does not match the source",
        "The stored quote is not word-for-word from the scheme text, so the rule's grounding "
        "cannot be audited automatically.",
        "Replace the quote with the exact source sentence, or confirm the governing sentence."),
    "source_defect": (
        "Source text itself is defective",
        "Typo, HTML entity, garbled or copy-pasted clause kept verbatim in the evidence.",
        "Confirm the reading used; no data change unless the meaning is actually different."),
    "source_ambiguous": (
        "Source is ambiguous; a reading was chosen",
        "The text supports more than one reading and the pipeline picked one, without a "
        "second independent pass to settle it.",
        "Confirm the reading, or supply the value the source leaves out."),
    "logic_broken_ref": (
        "Logic tree points at a rule that does not exist",
        "The boolean tree references an attribute no requirement defines, so that branch cannot "
        "be evaluated.",
        "Add the missing rule or remove the reference from the tree."),
    "not_second_pass": (
        "Never went through the independent review",
        "Only deterministic conventions were applied: no model re-read of the text against the "
        "conditions, so nothing has checked this scheme semantically.",
        "Run the review pass for this scheme (scripts/correct_conditions.py) or read it by hand."),
}


def gate_ids(node, acc):
    if isinstance(node, str):
        acc.add(node)
    elif isinstance(node, dict):
        for k, v in node.items():
            if k == "op":
                continue
            gate_ids(v, acc)
    elif isinstance(node, list):
        for x in node:
            gate_ids(x, acc)
    return acc


def classify(scheme, rec):
    """Return a list of issue dicts for one scheme."""
    issues = []
    reqs = scheme["requirements"]
    in_gate = gate_ids(scheme.get("logic") or {}, set())
    texts = {rid: (r.get("condition_text") or r.get("description") or r.get("value") or "")
             for rid, r in reqs.items()}

    def add(kind, rid, note, detail=None):
        issues.append({"kind": kind, "rid": rid, "note": note,
                       "detail": detail or note})

    for note in rec.get("dropped_mandatory") or []:
        m = DROP_RE.match(note.strip())
        rid, desc = (m.group(1), m.group(2).strip()) if m else ("?", note)
        best = max(((difflib.SequenceMatcher(None, desc.lower(),
                                            str(texts[k]).lower()).ratio(), k)
                    for k in reqs), default=(0.0, None))
        if best[0] >= 0.80:
            tgt = reqs[best[1]]
            where = (f"text now lives in {best[1]} "
                     f"(section={tgt.get('section')}, mandatory={bool(tgt.get('mandatory'))}, "
                     f"{'in the gate' if best[1] in in_gate else 'not in the gate'})")
            add("text_kept_elsewhere", rid, note, f"{desc}\n    {where}")
        elif rid in reqs:
            r = reqs[rid]
            sec = r.get("section")
            if sec != "eligibility":
                add("kept_out_of_gate_by_section", rid, note,
                    f"{desc}\n    kept as {rid} in section={sec}, not in the tree")
            elif rid not in in_gate and not r.get("mandatory"):
                add("nonmandatory", rid, note, desc)
            elif rid not in in_gate:
                add("unwired", rid, note,
                    f"{desc}\n    stored: section={sec}, mandatory=True, not in tree")
            else:
                add("stale_note", rid, note, desc)
        elif rid + "_orig" in reqs:
            r = reqs[rid + "_orig"]
            add("moved_out_of_gate", rid, note,
                f"{desc}\n    kept as {rid}_orig in section={r.get('section')}")
        else:
            top = sorted(((difflib.SequenceMatcher(None, desc.lower(),
                                                  str(texts[k]).lower()).ratio(), k)
                          for k in reqs), reverse=True)[:3]
            near = " ".join(f"\n    nearest: {k} (similarity {r:.2f})" for r, k in top if k)
            add("dropped_missing", rid, note, desc + near)

    for problem in rec.get("problems") or []:
        add("logic_broken_ref", "", str(problem), str(problem))

    seen = set()
    for note in scheme.get("unresolved") or []:
        body = ID_PREFIX_RE.sub("", note).strip()
        if body in seen:
            continue
        seen.add(body)
        low = body.lower()
        rid = rule_id(note)
        if "several bounds" in low or "bands need splitting" in low:
            add("band_envelope", rid, note, body)
        elif "figure needs a human" in low:
            add("unreadable_bound", rid, note, body)
        elif ("cannot be read mechanically" in low or "no scale is documented" in low
              or "value is a list under operator" in low):
            add("unreadable_bound", rid, note, body)
        elif "placeholder" in low:
            add("placeholder_value", rid, note, body)
        elif ("rewording of the source" in low or "not a verbatim span" in low
              or "not verbatim" in low):
            add("evidence_drift", rid, note, body)
        elif re.search(r"source states .*?; kept (lt|gt|lte|gte|eq|in|ne)\b", low) and \
                " and " in low and len(set(re.findall(
                    r"\b(?:lt|gt|lte|gte|between|eq|in|ne)\b", low))) > 1:
            add("range_collapsed", rid, note, body)
        elif any(w in low for w in ("does not state", "does not specify", "does not define",
                                    "does not clarify", "not provided", "not specified",
                                    "unclear", "assumes", "no additional criteria",
                                    "not explicitly", "ambiguous", "needs merging",
                                    "should be merged", "cannot be verified")):
            add("source_ambiguous", rid, note, body)
        elif "tree uses" in low or "differs only at the boundary" in low:
            add("operator_changed", rid, note, body)
        elif any(w in low for w in ("typo", "typographical", "html entity", "copy/paste",
                                    "anomaly", "error for", "does not specify scheme name")):
            add("source_defect", rid, note, body)
        elif "gap pass" in low:
            add("gap_statement", rid, note, body)
        # else: mechanical note (operator kept as the source states, empty section, header)

    if scheme["review_status"] == "conventions_applied" and not issues:
        add("not_second_pass", "", "no independent review pass recorded", "")
    return issues


def main():
    schemes = json.load(open(DATA))
    flagged = [s for s in schemes if s["needs_human_review"]]
    rows, per_scheme = [], []
    n_notes = n_listed = 0
    for s in flagged:
        sid = str(s["scheme_id"])
        path = os.path.join(CKPT, sid + ".json")
        rec = json.load(open(path)) if os.path.exists(path) else {}
        issues = classify(s, rec)
        groups = {}
        for i in issues:
            groups.setdefault(i["kind"], []).append(i)
        n_notes += len(dict.fromkeys(s.get("unresolved") or [])) + len(rec.get("dropped_mandatory") or [])
        n_listed += sum(len(v) for v in groups.values())
        entry = {"scheme_id": sid, "scheme_name": s["scheme_name"],
                 "scope": s["scope"], "review_status": s["review_status"],
                 "requirements": len(s["requirements"]), "groups": groups,
                 "findings": len(s.get("unresolved") or []),
                 "status": "needs_human_review"}
        per_scheme.append(entry)
        for kind, items in groups.items():
            label, why, action = TYPES[kind]
            ids = sorted({i["rid"] for i in items if i["rid"]})
            example = " || ".join(i["detail"].replace("\n", " ").strip()
                                  for i in items[:3])
            if len(items) > 3:
                example += f" || … {len(items) - 3} more"
            rows.append({
                "scheme_id": sid, "scheme_name": s["scheme_name"], "scope": s["scope"],
                "review_status": s["review_status"],
                "issue_type": label,
                "rules": "; ".join(ids) if ids else "-",
                "count": len(ids) if ids else len(items),
                "what_needs_clarification": why,
                "example_from_data": example[:600],
                "suggested_action": action,
            })

    per_scheme.sort(key=lambda e: (-len(e["groups"]), int(e["scheme_id"])))
    rows.sort(key=lambda r: (int(r["scheme_id"]), r["issue_type"]))


    with open(OUT + ".csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    by_type = {}
    for r in rows:
        by_type.setdefault(r["issue_type"], []).append(r)
    n_schemes = len(per_scheme)
    n_rules = sum(r["count"] for r in rows if r["rules"] != "-")

    md = ["# What each flagged scheme needs clarified", "",
          f"{n_schemes} schemes are not fully corrected: "
          f"{sum(1 for e in per_scheme if e['review_status'] == 'needs_human_review')} "
          "`needs_human_review` plus "
          f"{sum(1 for e in per_scheme if e['review_status'] == 'conventions_applied')} "
          "`conventions_applied` (never re-read by a model). "
          f"{len(rows)} clarification items covering {n_rules} rules.", "",
          f"Of {n_notes} distinct open notes the pipeline recorded for these schemes, {n_listed} "
          "are listed here; the rest are mechanical (the operator was kept exactly as the source "
          "states, or a section is empty) and need no decision.", "",
          "## By question type", "", "| Type | Schemes | Items | Rules |", "|---|---|---|---|"]
    for label, items in sorted(by_type.items(), key=lambda kv: -len(kv[1])):
        md.append(f"| {label} | {len({i['scheme_id'] for i in items})} | {len(items)} | "
                  f"{sum(i['count'] for i in items)} |")
    md += ["", "## Per scheme", "",
           "| scheme_id | scheme | review_status | reqs | what is unclear |", "|---|---|---|---|---|"]
    for e in per_scheme:
        parts = []
        for kind, items in sorted(e["groups"].items()):
            label = TYPES[kind][0]
            ids = sorted({i["rid"] for i in items if i["rid"]})
            tag = f"{label} ({', '.join(ids[:6])}{'…' if len(ids) > 6 else ''})" if ids else label
            parts.append(tag)
        md.append(f"| {e['scheme_id']} | {e['scheme_name'][:60]} | {e['review_status']} | "
                  f"{e['requirements']} | {'; '.join(parts)} |")
    open(OUT + ".md", "w").write("\n".join(md) + "\n")

    head = "".join(f"<tr><td>{r['scheme_id']}</td><td>{esc(r['scheme_name'])}</td>"
                   f"<td>{esc(r['scope'])}</td><td>{esc(r['issue_type'])}</td>"
                   f"<td>{esc(r['rules'])}</td><td>{esc(r['example_from_data'])}</td>"
                   f"<td>{esc(r['suggested_action'])}</td></tr>" for r in rows)
    summary = "".join(
        f"<tr><td>{esc(label)}</td><td>{len({i['scheme_id'] for i in items})}</td>"
        f"<td>{len(items)}</td><td>{sum(i['count'] for i in items)}</td>"
        f"<td>{esc(TYPES[kind][1])}</td></tr>"
        for label, items in sorted(by_type.items(), key=lambda kv: -len(kv[1]))
        for kind in [next(k for k, v in TYPES.items() if v[0] == label)])
    html = f"""<!doctype html><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Clarification queue — schemes not fully corrected</title>
<style>
body{{font:14px/1.45 system-ui,sans-serif;margin:24px auto;max-width:1200px;padding:0 14px;color:#111}}
h1{{font-size:20px}}h2{{font-size:16px;margin-top:28px}}
.scroll{{overflow-x:auto;-webkit-overflow-scrolling:touch}}
table{{border-collapse:collapse;width:100%;font-size:13px;min-width:640px}}
td,th{{border:1px solid #ddd;padding:6px;text-align:left;vertical-align:top}}
th{{background:#f4f4f4;position:sticky;top:0}}
tbody tr:nth-child(even){{background:#fafafa}}
code{{background:#f2f2f2;padding:1px 3px;border-radius:3px}}
@media (max-width:700px){{table{{font-size:12px}}td,th{{padding:4px}}}}
</style>
<h1>What each flagged scheme needs clarified</h1>
<p>{n_schemes} schemes are not fully corrected, with {len(rows)} clarification items covering
{n_rules} rules. Each row names the exact rule ids and the phrase the pipeline could not settle.
Of {n_notes} distinct open notes recorded for these schemes, {n_listed} are listed here; the rest
are mechanical (operator kept exactly as the source states, or an empty section).</p>
<h2>By question type</h2>
<div class="scroll"><table><tr><th>Type</th><th>Schemes</th><th>Items</th><th>Rules</th><th>Why it blocks</th></tr>
{summary}</table></div>
<h2>Per scheme and rule</h2>
<div class="scroll"><table><tr><th>id</th><th>scheme</th><th>scope</th><th>what is unclear</th>
<th>rules</th><th>what the data says</th><th>what to do</th></tr>
{head}</table></div>
<script>document.title="Clarification queue"</script>"""
    open(OUT + ".html", "w").write(html)
    print(f"schemes={n_schemes} items={len(rows)} rules={n_rules}")
    for label, items in sorted(by_type.items(), key=lambda kv: -len(kv[1])):
        print(f"  {len({i['scheme_id'] for i in items}):4d} schemes | {len(items):3d} items | {label}")


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


if __name__ == "__main__":
    sys.exit(main())
