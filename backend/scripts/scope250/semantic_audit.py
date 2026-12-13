"""Source-versus-rules semantic audit for the first 250 schemes (read-only).

The acceptance suite proves the implemented checks pass; this audit asks whether the
extracted rules faithfully represent the source text. It flags, per scheme and rule:

  * OR/AND reconstruction (flattened alternatives, any-groups without an OR cue)
  * conditional eligibility not modelled with applies_when
  * exclusion polarity and exclusions missing from the tree
  * numeric thresholds absent from the evidence
  * ownership/control statements without both elements
  * benefit conditions left in eligibility
  * possible subject mismatch (girl child/child/student/household vs applicant)
  * document/proof conditions left in eligibility
  * source exclusions not represented by any rule

Flags are review pointers, not verdicts. Outputs:
  data/scope250/SEMANTIC_AUDIT_250.md
  data/scope250/semantic_audit_250.json
"""
from __future__ import annotations

import gzip
import json
import re
from collections import Counter, OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
OUT = ROOT / "data" / "scope250"

OR_CUE = re.compile(r"\b(or|either|alternatively|whichever|as applicable|any of)\b", re.I)
AND_CUE = re.compile(r"\b(and|both|along with|as well as|together with)\b", re.I)
COND_CUE = re.compile(r"\b(if|in case|in the event|where the|for (the )?(category|categories|students?|women|sc|st|obc|ews|applicants?)|relax(ed|ation)|as may be|subject to|provided that)\b", re.I)
EXCL_CUE = re.compile(r"\b(not eligible|ineligible|excluded|exclusion|shall not be eligible|not be considered|"
                      r"not covered|defaulter|disqualified|already (availed|received|benefited)|"
                      r"previously (availed|received)|debarred)\b", re.I)
BENEFIT_CUE = re.compile(r"\b(loan amount|interest rate|subsid\w*|premium|sum assured|coverage of|financial assistance of|scholarship amount|maturity|benefit amount|grant of)\b", re.I)
OWNERSHIP_CUE = re.compile(r"\b(shareholding|controlling stake|equity stake|51\s*%)\b", re.I)
SUBJECT_CUE = re.compile(r"\b(girl child|child|student|household|family)\b.{0,30}\b(must|should|shall|eligible)\b", re.I)
DOC_CUE = re.compile(r"\b(certificate|document|proof of|noc|no objection)\b", re.I)
ELIG_CUE = re.compile(r"\b(must|should|shall|eligible|eligibility|only|at least|below|above|not exceed)\b", re.I)

HIGH = "high"
MED = "medium"
LOW = "low"


def ntext(s):
    return re.sub(r"[^a-z0-9]+", " ", str(s or "").lower()).strip()


def tokens(s):
    return {t for t in ntext(s).split() if len(t) > 2}


def leaves(node, out=None):
    if out is None:
        out = []
    if isinstance(node, str):
        out.append(node)
    elif isinstance(node, dict):
        if "req" in node:
            out.append(node["req"])
        for it in node.get("items") or []:
            leaves(it, out)
    return out


def walk(node, parent_op=None):
    yield node, parent_op
    if isinstance(node, dict) and "items" in node:
        for it in node.get("items") or []:
            yield from walk(it, node.get("op"))


def indian_number(n: int) -> str:
    s = str(n)
    if len(s) <= 3:
        return s
    head, tail = s[:-3], s[-3:]
    parts = []
    while len(head) > 2:
        parts.insert(0, head[-2:])
        head = head[:-2]
    if head:
        parts.insert(0, head)
    return ",".join(parts) + "," + tail


WORDS = {0: "zero", 1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven",
         8: "eight", 9: "nine", 10: "ten", 11: "eleven", 12: "twelve", 15: "fifteen", 18: "eighteen",
         20: "twenty", 21: "twenty one", 30: "thirty", 35: "thirty five", 40: "forty", 45: "forty five",
         50: "fifty", 60: "sixty", 65: "sixty five", 70: "seventy", 75: "seventy five", 100: "hundred"}


def number_in_text(num, text) -> bool:
    if isinstance(num, bool):
        return False
    try:
        f = float(num)
    except (TypeError, ValueError):
        return False
    t = str(text or "")
    tn = re.sub(r"[\s,₹]", "", t.lower())
    tn_words = re.sub(r"\s+", " ", t.lower())
    if not f.is_integer():
        for v in (str(f), f"{f:.1f}", f"{f:.2f}".rstrip("0").rstrip(".")):
            if v in tn:
                return True
        return False
    i = int(f)
    if any(v in tn for v in (str(i), indian_number(i), f"{i:,}")):
        return True
    w = WORDS.get(i)
    if w and re.search(rf"\b{w}\b", tn_words):
        return True
    if i == 18 and re.search(r"\badult\b", t, re.I):
        return True
    if i == 60 and re.search(r"senior citizen", t, re.I):
        return True
    for unit, mult in (("lakh", 100000), ("lac", 100000), ("crore", 10000000), ("thousand", 1000)):
        q = i / mult
        if abs(q - round(q, 2)) < 1e-9:
            qs = ("%.2f" % q)
            variants = {qs, qs.rstrip("0").rstrip(".")}
            if any(re.search(rf"\b{re.escape(v)}\s*{unit}", t, re.I) for v in variants):
                return True
    if re.search(rf"{i}\s*%", t):
        return True
    return False


STOP = {"the", "and", "for", "with", "that", "this", "are", "must", "should", "shall", "applicant", "belongs",
        "belong", "has", "have", "held", "holding", "held", "from", "into", "their", "whose", "which"}


def _desc_tokens(rq):
    return {t for t in tokens(rq.get("description") or "") if t not in STOP}


def _or_connects(evidence, ra, rb) -> bool:
    """Does an explicit A or B in the sentence connect these two descriptions?"""
    a, b = _desc_tokens(ra), _desc_tokens(rb)
    if not a or not b:
        return False
    clean = re.sub(r"\bon or (after|before)\b|\bor (equivalent|more|less|above|below)\b|\bone or more\b",
                   " ", evidence, flags=re.I)
    for m in re.finditer(r"\bor\b", clean, re.I):
        left, right = clean[:m.start()], clean[m.end():]
        lt, rt = tokens(left), tokens(right)
        f_ab = len(a & lt) / len(a), len(b & rt) / len(b)
        f_ba = len(b & lt) / len(b), len(a & rt) / len(a)
        if min(f_ab) >= 0.5 and max(f_ab) >= 0.6:
            return True
        if min(f_ba) >= 0.5 and max(f_ba) >= 0.6:
            return True
    return False


def audit_scheme(rec, sch):
    reqs = sch["requirements"]
    moved = sch.get("post_enrolment_or_procedural") or {}
    tree = sch["logic"]
    logic_ids = set(leaves(tree))
    alt_any = set()
    for node, _parent in walk(tree):
        if isinstance(node, dict) and node.get("op") == "any":
            alt_any.update(leaves(node))
    flags = []

    def add(rid, check, severity, message, evidence=None):
        flags.append({"rule_id": rid, "check": check, "severity": severity, "message": message,
                      "evidence": (evidence or "")[:500]})

    # --- OR/AND reconstruction ------------------------------------------------
    for node, parent in walk(tree):
        if not isinstance(node, dict):
            continue
        op = node.get("op")
        kids = [x for x in (node.get("items") or []) if isinstance(x, (str, dict))]
        leaf_kids = [k for k in kids if isinstance(k, str) or "req" in k]
        if op == "all":
            for i in range(len(leaf_kids)):
                for j in range(i + 1, len(leaf_kids)):
                    a, b = leaf_kids[i], leaf_kids[j]
                    ra, rb = reqs.get(a if isinstance(a, str) else a.get("req")), reqs.get(b if isinstance(b, str) else b.get("req"))
                    if not ra or not rb:
                        continue
                    ea, eb = ra.get("evidence") or "", rb.get("evidence") or ""
                    if not (ntext(ea) and ntext(ea) == ntext(eb) and OR_CUE.search(ea)):
                        continue
                    aa, ab = ra.get("attribute") or "", rb.get("attribute") or ""
                    if any(w in aa for w in ("shareholding", "stake", "equity")) or \
                            any(w in ab for w in ("shareholding", "stake", "equity")):
                        continue          # ownership AND control are deliberately separate
                    if _or_connects(ea, ra, rb):
                        add(ra["id"], "or_and_mismatch", HIGH,
                            "The same sentence explicitly connects these two mandatory requirements with OR; "
                            "verify they belong in an any-group.", ea)
                        break
        if op == "any" and len(kids) >= 2:
            ev = " ".join((reqs.get(k if isinstance(k, str) else k.get("req"), {}) or {}).get("evidence", "")
                          for k in leaf_kids)
            if ev and not OR_CUE.search(ev):
                add(None, "any_without_or_cue", MED,
                    "An OR group was created but its branch evidence contains no explicit 'or/either' cue.", ev)

    # --- conditional eligibility ---------------------------------------------
    for rid, rq in reqs.items():
        ev = rq.get("evidence") or ""
        if rid in alt_any or rq.get("applies_when") or not rq.get("mandatory"):
            continue              # structural alternatives and explicit conditions are already modelled
        relaxation = re.search(r"relax", ev, re.I)
        category_specific = re.search(r"for (the )?(sc|st|obc|ews|minority|disabled|pwd|ph)\b", ev, re.I) \
            and rq.get("attribute") in ("age", "annual_family_income", "annual_income", "disability_percentage")
        if relaxation or category_specific:
            add(rid, "conditional_not_modeled", HIGH,
                "The source conditions this requirement on a category or relaxation but no applies_when is "
                "attached.", ev)
    # --- exclusions -----------------------------------------------------------
    for rid, rq in reqs.items():
        ev = rq.get("evidence") or ""
        if EXCL_CUE.search(ev) and rq["kind"] == "inclusion" and not rq["negate"] \
                and not re.search(r"not covered under category|not covered in category", ev, re.I) \
                and not (re.search(r"not be considered", ev, re.I) and re.search(r"\b(if not|without)\b", ev, re.I)):
            add(rid, "exclusion_polarity", HIGH,
                "Exclusion wording is modelled as a positive inclusion requirement.", ev)
        if rq["kind"] == "exclusion" and rid not in logic_ids and rq.get("mandatory"):
            add(rid, "exclusion_not_in_tree", HIGH,
                "A mandatory exclusion is not part of the eligibility tree.", ev)

    # --- numeric thresholds ---------------------------------------------------
    for rid, rq in reqs.items():
        ev = rq.get("evidence") or ""
        op, val = rq.get("operator"), rq.get("value")
        if op in ("gte", "lte", "gt", "lt", "eq", "between", "in") and val is not None:
            nums = []
            if isinstance(val, bool):
                continue
            if isinstance(val, list):
                nums = [x for x in val if isinstance(x, (int, float)) and not isinstance(x, bool)]
            elif isinstance(val, (int, float)) and not isinstance(val, bool):
                nums = [val]
            if op == "between" and len(nums) == 2:
                lo, hi = nums
                variants = [lo, hi, hi + 1, lo - 1]
                ok = any(number_in_text(v, ev) for v in variants)
            else:
                ok = any(number_in_text(n, ev) for n in nums)
            if not ok and rq.get("attribute") in ("annual_income", "annual_family_income") and \
                    re.search(r"per month|monthly|total pay|\bpm\b", ev, re.I):
                ok = any(number_in_text(n / 12, ev) for n in nums)
            if not ok and rq.get("attribute") == "land_size_acres" and re.search(r"hectare", ev, re.I):
                ok = any(number_in_text(n / 2.47105, ev) for n in nums)   # acres -> hectares
            if nums and not ok:
                sev = MED if re.search(r"relax", ev, re.I) else HIGH
                add(rid, "threshold_not_in_evidence", sev,
                    f"Numeric target {nums} is not literally present in the evidence quote.", ev)
    # unmodelled thresholds in eligibility sentences
    for rid, rq in reqs.items():
        ev = rq.get("evidence") or ""
        if OWNERSHIP_CUE.search(ev):
            owns = any(("shareholding" in (r.get("attribute") or "") or "percentage" in (r.get("attribute") or "")
                        or (r.get("operator") == "gte" and isinstance(r.get("value"), (int, float))))
                       for r in reqs.values())
            control = any(("control" in (r.get("attribute") or "") or "stake" in (r.get("attribute") or ""))
                          for r in reqs.values())
            if not (owns and control):
                add(rid, "ownership_control_incomplete", HIGH,
                    "The source states a shareholding/control rule but the requirement set does not capture "
                    "both an ownership threshold and a control condition.", ev)
                break

    # --- benefit conditions in eligibility ------------------------------------
    for rid in logic_ids:
        rq = reqs.get(rid)
        if not rq:
            continue
        ev = rq.get("evidence") or ""
        if BENEFIT_CUE.search(ev) and not ELIG_CUE.search(ev):
            add(rid, "benefit_in_eligibility", MED,
                "Benefit/amount wording is inside the eligibility tree.", ev)

    # --- subject mismatch -----------------------------------------------------
    for rid, rq in reqs.items():
        ev = rq.get("evidence") or ""
        if SUBJECT_CUE.search(ev) and rq.get("subject") == "applicant" and \
                any(w in (rq.get("attribute") or "") for w in ("age", "gender", "marital")):
            if re.search(r"girl child|child|student|household", ev, re.I):
                add(rid, "possible_subject_mismatch", MED,
                    "The statement's subject appears to be a child/student/household, but the rule is scoped to "
                    "the applicant.", ev)

    # --- document/proof conditions -------------------------------------------
    for rid in logic_ids:
        rq = reqs.get(rid)
        if rq and DOC_CUE.search(rq.get("evidence") or "") and rq.get("attribute") == "__condition__":
            add(rid, "document_in_eligibility", MED,
                "A certificate/document/proof statement is inside the eligibility tree as a verbatim question.",
                rq.get("evidence"))

    # --- unrepresented source sentences --------------------------------------
    req_ev = [tokens(r.get("evidence") or "") | tokens(r.get("description") or "") for r in list(reqs.values()) + list(moved.values())]
    for field in ("eligibility", "exclusions"):
        text = rec.get(field) or ""
        for line in re.split(r"[\n•]|\",\s*\"|\.\s+(?=[A-Z])", text):
            s = line.strip().strip('[]"')
            if len(s) < 25:
                continue
            if field == "exclusions" and not EXCL_CUE.search(s):
                continue
            if field == "eligibility" and not ELIG_CUE.search(s):
                continue
            if field == "eligibility" and (BENEFIT_CUE.search(s) or DOC_CUE.search(s)
                                           or re.search(r"\b(apply|submit|visit|register|approach|kyc)\b", s, re.I)):
                continue
            st = tokens(s)
            if not st:
                continue
            best = max((len(st & rt) / len(st) for rt in req_ev), default=0.0)
            if best < 0.30:
                if field == "exclusions" and re.search(
                        r"death|suicide|claim|waiting period|maturity|debarred|joining|renewal|premium", s, re.I):
                    check, sev = "claim_exclusion_not_modelled", MED
                elif field == "exclusions":
                    check, sev = "unrepresented_exclusion", HIGH
                else:
                    check, sev = "unrepresented_eligibility", MED
                add(None, check, sev, f"A source {field} sentence is not represented by any extracted rule.", s)

    # de-duplicate
    seen, uniq = set(), []
    for f in flags:
        key = (f["rule_id"], f["check"], ntext(f["message"]), ntext(f["evidence"]))
        if key in seen:
            continue
        seen.add(key)
        uniq.append(f)
    return uniq


CHECK_LABELS = {
    "or_and_mismatch": "OR cue inside an AND group",
    "any_without_or_cue": "OR group without explicit cue",
    "conditional_not_modeled": "conditional eligibility not modelled",
    "exclusion_polarity": "exclusion modelled as inclusion",
    "exclusion_not_in_tree": "exclusion outside the tree",
    "exclusion_without_cue": "exclusion without exclusion wording",
    "threshold_not_in_evidence": "numeric threshold absent from evidence",
    "ownership_control_incomplete": "ownership/control rule incomplete",
    "benefit_in_eligibility": "benefit wording in eligibility",
    "possible_subject_mismatch": "possible subject mismatch",
    "document_in_eligibility": "document/proof condition in eligibility",
    "unrepresented_exclusion": "source exclusion not represented",
    "unrepresented_eligibility": "source eligibility sentence not represented",
    "claim_exclusion_not_modelled": "claim/post-enrolment exclusion not modelled",
}


def main():
    rules = json.loads((OUT / "rules_250.json").read_text(encoding="utf-8"))["schemes"]
    with gzip.open(ROOT / "data" / "scheme_catalog.json.gz", "rt", encoding="utf-8") as f:
        recs = {s["id"]: s for s in json.load(f)["schemes"][:250]}
    results = OrderedDict()
    counts = Counter()
    sev = Counter()
    for sch in sorted(rules, key=lambda x: x["catalogue_order"]):
        flags = audit_scheme(recs[sch["scheme_id"]], sch)
        results[str(sch["scheme_id"])] = {"scheme_id": sch["scheme_id"],
                                          "scheme_name": sch["scheme_name"],
                                          "catalogue_order": sch["catalogue_order"],
                                          "source_method": sch["source_method"],
                                          "flags": flags}
        for f in flags:
            counts[f["check"]] += 1
            sev[f["severity"]] += 1
    (OUT / "semantic_audit_250.json").write_text(
        json.dumps({"schema_version": "scope250-semantic-v1", "counts": dict(counts),
                    "severity": dict(sev), "schemes": results}, indent=1, ensure_ascii=False),
        encoding="utf-8")

    L = ["# Semantic Audit — Source vs Extracted Rules (First 250 Schemes)\n",
         "This audit is **separate from the acceptance suite**. Passing 22/22 implementation checks proves the "
         "pipeline behaves as coded; this report asks whether the extracted rules faithfully represent the source. "
         "Flags are review pointers, not automatic corrections.\n",
         f"High-severity flags: **{sev.get(HIGH, 0)}**; medium: **{sev.get(MED, 0)}**; low: **{sev.get(LOW, 0)}**.\n",
         "## Flags by check\n", "| Check | Flags |\n|---|---:|"]
    for k, n in counts.most_common():
        L.append(f"| {CHECK_LABELS.get(k, k)} (`{k}`) | {n} |")
    # high-risk schemes
    high_schemes = [r for r in results.values() if any(f["severity"] == HIGH for f in r["flags"])]
    L.append(f"\n## Schemes with high-severity flags ({len(high_schemes)})\n")
    L.append("| # | id | Scheme | High flags | Checks |\n|---:|---:|---|---:|---|")
    for r in high_schemes:
        hf = [f for f in r["flags"] if f["severity"] == HIGH]
        checks = sorted({f["check"] for f in hf})
        L.append(f"| {r['catalogue_order']} | {r['scheme_id']} | {r['scheme_name']} | {len(hf)} | "
                 f"{', '.join(checks)[:120]} |")
    L.append("\n## Per-scheme findings\n")
    for sid, r in results.items():
        if not r["flags"]:
            continue
        L.append(f"### {r['catalogue_order']}. {r['scheme_name']} (scheme_id {sid})\n")
        L.append("| Severity | Check | Rule | Finding | Evidence / source |\n|---|---|---|---|---|")
        for f in sorted(r["flags"], key=lambda x: {"high": 0, "medium": 1, "low": 2}[x["severity"]]):
            ev = (f.get("evidence") or "").replace("|", "\\|").replace("\n", " ")[:220]
            msg = f["message"].replace("|", "\\|")
            L.append(f"| {f['severity']} | `{f['check']}` | {f['rule_id'] or '—'} | {msg} | {ev} |")
        L.append("")
    L.append("## Recommended manual-review order\n")
    L.append("1. High-severity `or_and_mismatch` and `ownership_control_incomplete` flags (logic and thresholds).")
    L.append("2. High-severity `exclusion_polarity` / `exclusion_not_in_tree` / `unrepresented_exclusion`.")
    L.append("3. High-severity `conditional_not_modeled` (age relaxations, category exceptions).")
    L.append("4. Medium `possible_subject_mismatch`, `benefit_in_eligibility`, `document_in_eligibility`.")
    L.append("5. Low flags are stylistic/review-only.")
    (OUT / "SEMANTIC_AUDIT_250.md").write_text("\n".join(L), encoding="utf-8")
    print(f"semantic audit: {sev.get(HIGH,0)} high, {sev.get(MED,0)} medium, {sev.get(LOW,0)} low; "
          f"{len(high_schemes)} schemes with high flags")
    return dict(counts), dict(sev)


if __name__ == "__main__":
    main()
