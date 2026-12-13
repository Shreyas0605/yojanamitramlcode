"""Add rules for source statements that no requirement covers.

Reads output/coverage_report.json (written by source_coverage.py), asks the model for the rules
that the unmapped statements need, merges them into the corrected checkpoint and lets the build
re-derive the tree. One checkpoint per scheme, so an interrupted run resumes.

    WORKERS=8 python3 scripts/close_gaps.py [scheme_id ...]
"""
import concurrent.futures as cf
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import extract_conditions as ec  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COV = os.path.join(ROOT, "output", "coverage_report.json")
COR = os.path.join(ROOT, "output", "corrected")
OUT = os.path.join(ROOT, "output", "gaps")
SOURCE = "/vercel/sandbox/uploads/e345f869-baa3-4b1c-b5ab-22ab78f8d010/original/schemes.json"
MODEL = os.environ.get("GAP_MODEL", ec.MODEL)
WORKERS = int(os.environ.get("WORKERS", "8"))

PROMPT = """You add the rules a strict extraction pass missed. Do not restate or rewrite the
existing rules; return ONLY the additional rules the listed source statements require.

SCHEME: {name}
SOURCE ELIGIBILITY:
{eligibility}

SOURCE EXCLUSIONS:
{exclusions}

UNCOVERED STATEMENTS (each needs at least one rule, or an explicit note saying it states no
condition):
{missing}

EXISTING RULES (for context, do not duplicate):
{existing}

Rules for the new rules:
- one atomic condition per rule, from the statement's own words, with the exact operator
  (<, <=, >, >=, ==, !=, between, in) and the figure at full scale (1 lakh = 100000)
- section is "eligibility" or "exclusions"; kind "inclusion" or "exclusion"
- nature: objective, documentary, procedural, administrative or subjective
- evidence is the verbatim fragment of the source the rule comes from
- documents and procedure are NOT eligibility conditions, but still return them with their nature
- id: "G1", "G2", ... in order
- if a statement states no condition, put it in "notes" with one line of reason

Reply as JSON:
{{"requirements": {{"G1": {{"section": "...", "kind": "...", "nature": "...",
  "condition_text": "...", "attribute": "...", "operator": "...", "value": "...",
  "evidence": "..."}}}}, "notes": ["..."]}}
"""

SINGLE = """One source statement from a government scheme needs either one rule or a stated reason.

SCHEME: {name}
SOURCE ELIGIBILITY:
{eligibility}

SOURCE EXCLUSIONS:
{exclusions}

STATEMENT:
{statement}

RULES ALREADY EXTRACTED (do not duplicate):
{existing}

Return this statement as ONE atomic condition with the exact operator from its own words and the
figure at full scale, even when the statement is a fragment: read it in the light of the source
above and keep its own wording in "evidence". If it truly states no checkable condition (a
heading, a table label, a repetition of a rule above), return no requirement and put the one-line
reason in "notes".

Reply as JSON:
{{"requirements": {{"G1": {{"section": "eligibility|exclusions", "kind": "inclusion|exclusion",
  "nature": "...", "condition_text": "...", "attribute": "...", "operator": "...", "value": "...",
  "evidence": "..."}}}}, "notes": ["..."]}}
"""


def load_targets():
    cov = json.load(open(COV, encoding="utf-8"))
    src = {str(s["id"]): s for s in json.load(open(SOURCE, encoding="utf-8"))}
    rows = [r for r in cov.get("unmapped") or []]
    if not rows:
        import csv
        rows = [{"scheme_id": r["scheme_id"], "statement": r["statement"]}
                for r in csv.DictReader(open(os.path.join(ROOT, "deliverables",
                                                          "unmapped_source_lines.csv")))]
    by = {}
    for r in rows:
        by.setdefault(str(r["scheme_id"]), []).append(r["statement"])
    return by, src


def run(sid, missing, src):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, f"{sid}.json")
    if os.path.exists(path):
        return sid, "cached"
    rec_path = os.path.join(COR, f"{sid}.json")
    if not os.path.exists(rec_path):
        return sid, "no checkpoint"
    rec = json.load(open(rec_path, encoding="utf-8"))
    if rec.get("error"):
        return sid, "error checkpoint"
    s = src.get(sid) or {}
    existing = {rid: {"condition_text": r.get("condition_text"), "operator": r.get("operator"),
                      "value": r.get("value")}
                for rid, r in (rec.get("requirements") or {}).items()}
    prompt = PROMPT.format(
        name=s.get("name") or rec.get("scheme_name") or sid,
        eligibility=(s.get("eligibility") or "")[:2500],
        exclusions=(s.get("exclusions") or "")[:1200],
        missing="\n".join(f"- {m}" for m in missing[:25]),
        existing=json.dumps(existing, ensure_ascii=False)[:4000])
    try:
        data = ec.parse_json(ec.chat(MODEL, prompt, max_tokens=4000))
    except Exception as e:  # noqa: BLE001
        json.dump({"scheme_id": sid, "error": str(e)}, open(path, "w"))
        return sid, f"failed: {e}"
    new, notes = collect(data)
    # every listed statement must be answered by a rule or a stated reason; ask again for the
    # ones a reply skipped, and record any that stay unanswered instead of dropping them
    for _ in range(3):
        unaddressed = [m for m in missing[:25]
                       if not any(_overlap(m, r) for r in new.values())
                       and not any(_overlap(m, {"evidence": n, "condition_text": n})
                                   for n in notes)]
        if not unaddressed or only_retry(missing, unaddressed):
            break
        retry_prompt = PROMPT.format(
            name=s.get("name") or rec.get("scheme_name") or sid,
            eligibility=(s.get("eligibility") or "")[:2500],
            exclusions=(s.get("exclusions") or "")[:1200],
            missing="\n".join(f"- {m}" for m in unaddressed),
            existing=json.dumps({k: v.get("condition_text") for k, v in new.items()},
                                ensure_ascii=False)[:2000])
        try:
            more, more_notes = collect(ec.parse_json(ec.chat(MODEL, retry_prompt, max_tokens=3000)))
        except Exception:  # noqa: BLE001
            break
        if not more and not more_notes:
            break
        for rid, r in more.items():
            new[f"G{len(new) + 1}"] = r
        notes += more_notes
    unaddressed = [m for m in missing[:25]
                   if not any(_overlap(m, r) for r in new.values())
                   and not any(_overlap(m, {"evidence": n, "condition_text": n}) for n in notes)]
    # a bulk list lets a fragment answer go missing: ask about each one on its own
    for m in unaddressed[:6]:
        one = SINGLE.format(
            name=s.get("name") or rec.get("scheme_name") or sid,
            eligibility=(s.get("eligibility") or "")[:2500],
            exclusions=(s.get("exclusions") or "")[:1200],
            statement=m[:1200],
            existing=json.dumps({k: (v.get("condition_text"), v.get("operator"), v.get("value"))
                                 for k, v in new.items()}, ensure_ascii=False)[:2000])
        try:
            more, more_notes = collect(ec.parse_json(ec.chat(MODEL, one, max_tokens=1500)))
        except Exception:  # noqa: BLE001
            continue
        for rid, r in more.items():
            new[f"G{len(new) + 1}"] = r
        notes += more_notes
    unaddressed = [m for m in missing[:25]
                   if not any(_overlap(m, r) for r in new.values())
                   and not any(_overlap(m, {"evidence": n, "condition_text": n}) for n in notes)]
    notes += [f"no rule or reason returned for: {m[:200]}" for m in unaddressed]
    json.dump({"scheme_id": sid, "requirements": new, "notes": notes,
               "model": MODEL, "unaddressed": unaddressed}, open(path, "w"), ensure_ascii=False)
    return sid, f"{len(new)} rules"


def only_retry(missing, unaddressed):
    """Guard against asking twice for the same list (the second reply repeats the first)."""
    return len(unaddressed) == len(missing) and not unaddressed


def _overlap(statement, rule):
    want = set(re.findall(r"[a-z0-9]+", statement.lower()))
    have = set(re.findall(r"[a-z0-9]+", " ".join(
        str(rule.get(k) or "") for k in ("condition_text", "evidence", "value")).lower()))
    return bool(want) and len(want & have) / len(want) >= 0.3


def collect(data):
    new, notes = {}, list(data.get("notes") or [])
    for rid, r in (data.get("requirements") or {}).items():
        if not isinstance(r, dict) or not r.get("condition_text"):
            continue
        # a row of a scoring table ("Fund Utilisation Max Score 1500") carries a mark, not a
        # condition: it belongs in the scheme description, not in the eligibility gate
        if re.search(r"\bmax(?:imum)?\s+score\s*\d+\.?\s*$|\bscore\s*[:=]\s*\d+\.?\s*$",
                     str(r["condition_text"]), re.I):
            notes.append(f"{rid}: {r['condition_text'][:120]} is a scoring row, not a condition")
            continue
        r["section"] = r.get("section") if r.get("section") in ("eligibility", "exclusions") \
            else "eligibility"
        r["kind"] = "exclusion" if r["section"] == "exclusions" else "inclusion"
        new[f"G{len(new) + 1}"] = r
    return new, notes


def merge(sid):
    """Fold the gap rules into the corrected checkpoint, then let the build re-derive the tree."""
    gap_path = os.path.join(OUT, f"{sid}.json")
    rec_path = os.path.join(COR, f"{sid}.json")
    gap = json.load(open(gap_path, encoding="utf-8"))
    rec = json.load(open(rec_path, encoding="utf-8"))
    added = 0
    known = [str(r.get("condition_text") or "") for r in rec["requirements"].values()]
    for rid, r in (gap.get("requirements") or {}).items():
        text = str(r.get("condition_text") or "")
        if text and any(ec.same_rule(text, k) for k in known):
            continue  # a resumed run re-reads the same reply; never add the rule twice
        target = rid
        n = 2
        while target in rec["requirements"]:
            target = f"{rid}_{n}"
            n += 1
        rec["requirements"][target] = dict(r, id=target)
        rec.setdefault("logic_by_section", {}).setdefault(r["section"], []).append(target)
        known.append(text)
        added += 1
    pending = [f"gap pass: {n}" for n in (gap.get("notes") or [])]
    seen = set(rec.get("unresolved") or [])
    rec["unresolved"] = list(rec.get("unresolved") or []) + [
        p for p in pending if p not in seen][:20]
    if added:
        rec["changes"] = list(rec.get("changes") or []) + [
            f"gap pass added {added} rule(s) for statements no rule covered"]
    json.dump(rec, open(rec_path, "w"), ensure_ascii=False)
    return added


def main():
    targets, src = load_targets()
    only = set(sys.argv[1:])
    if only:
        targets = {k: v for k, v in targets.items() if k in only}
    print(f"schemes with unmapped statements: {len(targets)}", flush=True)
    with cf.ThreadPoolExecutor(WORKERS) as pool:
        futs = [pool.submit(run, sid, miss, src) for sid, miss in targets.items()]
        for f in cf.as_completed(futs):
            sid, status = f.result()
            print(f"{sid}: {status}", flush=True)
    total = 0
    for sid in targets:
        if os.path.exists(os.path.join(OUT, f"{sid}.json")):
            gap = json.load(open(os.path.join(OUT, f"{sid}.json"), encoding="utf-8"))
            if gap.get("requirements"):
                total += merge(sid)
    print(f"merged {total} rules across {len(targets)} schemes", flush=True)


if __name__ == "__main__":
    main()
