"""Source-line coverage: every eligibility and exclusion statement must map to a rule.

Splits each scheme's source text into statements, matches each against the delivered
requirements, and lists the statements no rule covers. Exit status 1 when a scheme falls
below the coverage floor.

    python3 scripts/source_coverage.py [--floor 0.9] [--out output/coverage_report.json]
"""
import argparse
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = "/vercel/sandbox/uploads/e345f869-baa3-4b1c-b5ab-22ab78f8d010/original/schemes.json"
DELIVERY = os.path.join(ROOT, "deliverables", "conditions_final_corrected.json")

STOP = set("""a an the of to in on for and or is are was were be been being shall will must should
may can applicant scheme under this that these those with without from by as at it its their they
who whom whose any all such other than not no if then there here has have had do does did""".split())


def tokens(text):
    words = re.findall(r"[a-z0-9]+", str(text).lower())
    return {w for w in words if w not in STOP and len(w) > 2}


def statements(text):
    """Split a bulleted or numbered source section into its individual statements."""
    if not text:
        return []
    text = re.sub(r"&quot;|&amp;|&#39;|\*\*|__|\bnbsp\b", " ", str(text))
    parts = re.split(r"(?:\u2022|\u2013|\u2014|;|\n|\s-\s|(?<=\.)\s+(?=[A-Z0-9]))", text)
    out = []
    for part in parts:
        s = re.sub(r"^\s*(?:>+|\+|\*|-)\s*", "", part)
        s = re.sub(r"^\s*(?:\d+[.)]|[a-z][.)])\s*", "", s)
        s = re.sub(r"[\"'`]+", "", s).strip(" .;:,*")
        if len(s) < 15:
            continue
        if len(tokens(s)) < 4:
            # a heading or label ("Eligible Entities", "Fund utilization"), not a condition
            continue
        if re.fullmatch(r"(?i)(eligib\w*|exclusions?|documents? required|benefits?|read more|"
                        r"application process|note\s*\d*|who can apply)\W*", s):
            continue
        out.append(s)
    return out


def facts(text):
    return {n.replace(",", "") for n in re.findall(r"\d[\d,]*(?:\.\d+)?", str(text))}


def covered(stmt, rule_texts, floor=0.6):
    want, want_nums = tokens(stmt), facts(stmt)
    if not want:
        return True, 1.0
    best = _best(want, want_nums, rule_texts)
    if best >= floor:
        return True, round(best, 3)
    # a compound sentence is covered when each of its clauses is: "in existence for two years
    # and with sound finances" is two conditions, not one long unmatched statement
    clauses = [c for c in re.split(r"\s+(?:and|&)\s+", stmt) if len(tokens(c)) >= 3]
    if len(clauses) > 1:
        scores = [_best(tokens(c), facts(c), rule_texts) for c in clauses]
        if all(s >= 0.7 for s in scores):
            return True, round(sum(scores) / len(scores), 3)
        best = max(best, min(scores))
    return best >= floor, round(best, 3)


def _best(want, want_nums, rule_texts):
    best = 0.0
    for rid, text in rule_texts:
        have = tokens(text)
        if not have:
            continue
        recall = len(want & have) / len(want)
        # a rule that carries the sentence's own figures covers it even when the wording is
        # rewritten, which is the normal case for paraphrased conditions
        if want_nums and (want_nums & facts(text)) and recall >= 0.35:
            recall = max(recall, 0.6)
        best = max(best, recall)
    return best


def _reason(stmt, notes):
    """The recorded reason a statement needs no rule (heading, informational, termination rule...)."""
    want = tokens(stmt)
    if not want:
        return None
    for note in notes:
        have = tokens(note)
        if have and len(want & have) / len(want) >= 0.4:
            return note
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--floor", type=float, default=0.9)
    ap.add_argument("--out", default=os.path.join(ROOT, "output", "coverage_report.json"))
    ap.add_argument("--csv", default=os.path.join(ROOT, "deliverables", "unmapped_source_lines.csv"))
    a = ap.parse_args()

    src = {str(s["id"]): s for s in json.load(open(SOURCE, encoding="utf-8"))}
    delivery = json.load(open(DELIVERY, encoding="utf-8"))

    per_scheme, unmapped, reasoned, total = [], [], [], (0, 0)
    gap_notes = {}
    gap_dir = os.path.join(ROOT, "output", "gaps")
    if os.path.isdir(gap_dir):
        for name in os.listdir(gap_dir):
            if name.endswith(".json"):
                rec = json.load(open(os.path.join(gap_dir, name), encoding="utf-8"))
                gap_notes[str(rec.get("scheme_id"))] = [str(n) for n in (rec.get("notes") or [])]
    for scheme in delivery:
        sid = str(scheme["scheme_id"])
        s = src.get(sid) or {}
        rule_texts = [(rid, f"{r.get('condition_text') or ''} {r.get('evidence') or ''}")
                      for rid, r in (scheme.get("requirements") or {}).items()]
        stmts = statements(s.get("eligibility")) + statements(s.get("exclusions"))
        miss, explained = [], []
        for st in stmts:
            ok, score = covered(st, rule_texts)
            if not ok:
                reason = _reason(st, gap_notes.get(sid, []))
                if reason:
                    explained.append({"text": st, "reason": reason})
                    reasoned.append({"scheme_id": sid, "scheme_name": scheme.get("scheme_name"),
                                     "statement": st, "reason": reason})
                    continue
                miss.append({"text": st, "best_overlap": score})
                unmapped.append({"scheme_id": sid, "scheme_name": scheme.get("scheme_name"),
                                 "statement": st, "best_overlap": score})
        n = len(stmts)
        total = (total[0] + n - len(miss), total[1] + n)
        per_scheme.append({"scheme_id": sid, "statements": n, "unmapped": len(miss),
                           "reasoned": len(explained),
                           "coverage": round((n - len(miss)) / n, 3) if n else None})
        scheme["source_coverage"] = {"statements": n, "unmapped": len(miss),
                                     "reasoned": len(explained),
                                     "ratio": round((n - len(miss)) / n, 3) if n else None}

    graded = [p for p in per_scheme if p["statements"]]
    low = [p for p in graded if p["coverage"] is not None and p["coverage"] < a.floor]
    summary = {
        "schemes": len(delivery),
        "schemes_with_statements": len(graded),
        "schemes_without_source_text": len(delivery) - len(graded),
        "statements": total[1],
        "mapped": total[0],
        "coverage": round(total[0] / total[1], 4) if total[1] else None,
        "floor": a.floor,
        "schemes_below_floor": len(low),
        "fully_covered_schemes": sum(1 for p in graded if p["unmapped"] == 0),
        "unmapped_statements": len(unmapped),
        "reasoned_statements": len(reasoned),
        "per_scheme": per_scheme,
        "unmapped": unmapped,
        "reasoned": reasoned,
    }
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    json.dump(summary, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    with open(a.csv, "w", encoding="utf-8") as f:
        f.write("scheme_id,scheme_name,best_overlap,statement\n")
        for u in unmapped:
            f.write(f'{u["scheme_id"]},"{(u["scheme_name"] or "").replace(chr(34), "")}",'
                    f'{u["best_overlap"]},"{u["statement"].replace(chr(34), chr(39))}"\n')
    print(json.dumps({k: v for k, v in summary.items() if k != "per_scheme"}, indent=1))
    return 1 if low else 0


if __name__ == "__main__":
    sys.exit(main())
