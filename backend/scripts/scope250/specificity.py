"""Attribute-specificity audit: does each mapped attribute mean exactly what the source requires?

Flags broad-proxy substitutions (gender -> woman entrepreneur, income -> BPL/EWS,
farmer -> tenant/landless, disability flag -> disability percentage, land ownership flag ->
landholding threshold), missing thresholds/durations/registration status, and scope mismatches.

Outputs:
  data/scope250/ATTRIBUTE_SPECIFICITY_AUDIT_250.md
  data/scope250/specificity_audit_250.json
"""
from __future__ import annotations

import json
import re
from collections import Counter, OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
OUT = ROOT / "data" / "scope250"
HIGH, MED, LOW = "high", "medium", "low"


def txt(r):
    return f"{r.get('evidence') or ''} {r.get('description') or ''}"


def ntext(s):
    return re.sub(r"[^a-z0-9]+", " ", str(s or "").lower()).strip()


_GENERIC = {"certificate", "proof", "document", "applicant", "must", "should", "shall", "valid", "give",
            "provide", "submit", "produce", "the", "and", "for", "with", "from", "support", "being"}


def _doc_covers(sch, evidence) -> bool:
    """Is the documentary proof mentioned in the evidence already recorded as a document?"""
    evn = ntext(evidence)
    keys = [k for k in ("disability", "income", "caste", "domicile", "residence", "nationality", "eunuch",
                        "death", "marriage", "indigenous", "permanent resident", "heir", "pensioner",
                        "relationship", "civil surgeon", "identity") if k in evn]
    ev_tokens = {t for t in evn.split() if len(t) > 3 and t not in _GENERIC}
    for d in sch.get("documents") or []:
        dn = ntext(f"{d.get('name') or ''} {d.get('evidence') or ''}")
        if not re.search(r"certificate|proof|document", dn):
            continue
        if any(k in dn for k in keys):
            return True
        if ev_tokens & {t for t in dn.split() if len(t) > 3 and t not in _GENERIC}:
            return True
    return False


def audit_scheme(sch):
    reqs = sch["requirements"]
    flags = []
    attrs = {r["attribute"] for r in reqs.values()}
    has_numeric_duration = any(
        ("year" in r["attribute"] or "month" in r["attribute"] or r["attribute"] in ("years_in_state", "age"))
        and r["operator"] in ("gte", "lte", "gt", "lt", "between") for r in reqs.values())

    def add(rid, check, severity, broad, need, msg, evidence):
        flags.append({"rule_id": rid, "check": check, "severity": severity, "broad_attribute": broad,
                      "required_specificity": need, "message": msg, "evidence": (evidence or "")[:450]})

    for rid, r in reqs.items():
        ev = txt(r)
        attr = r.get("attribute") or ""
        e = (r.get("evidence") or "")
        d = (r.get("description") or "")

        # 1. woman entrepreneur vs gender
        if re.search(r"woman entrepreneur|women entrepreneur", ev, re.I) and attr == "gender":
            add(rid, "gender_for_woman_entrepreneur", HIGH, "gender=female", "is_woman_entrepreneur",
                "Being female does not establish woman-entrepreneur status.", e)
        # 2. tenant / landless / registered farmer vs generic farmer
        if re.search(r"tenant farmer|tenant cultivator|oral lessee|sharecropper", ev, re.I) and \
                attr in ("is_farmer", "occupation") and not re.search(r"including|all farmers|any farmer", d, re.I):
            add(rid, "generic_farmer_for_tenant", MED, attr, "is_tenant_farmer / tenant-specific status",
                "Tenant/sharecropper status is more specific than a generic farmer flag.", e)
        if re.search(r"\blandless\b", ev, re.I) and attr in ("is_farmer", "occupation", "owns_agricultural_land") \
                and not re.search(r"is_landless", attr):
            add(rid, "generic_farmer_for_landless", HIGH, attr, "is_landless",
                "Landless status is a distinct fact from being a farmer or owning land.", e)
        # 3. disability percentage / benchmark
        if re.search(r"\d+\s*%|percent disability|benchmark disability", ev, re.I) and attr == "is_disabled":
            add(rid, "disability_flag_for_percentage", HIGH, "is_disabled",
                "disability_percentage / benchmark-disability status",
                "A disability flag does not capture the percentage or benchmark requirement.", e)
        # 4. BPL / EWS vs income
        if re.search(r"\bBPL\b|below poverty line|poverty line", ev, re.I) and \
                attr in ("annual_family_income", "annual_income", "income_slab") and "is_bpl" not in attrs:
            add(rid, "income_for_bpl", HIGH, attr, "is_bpl / BPL-certified household",
                "An income amount does not establish BPL status.", e)
        if re.search(r"\bEWS\b|economically weaker", ev, re.I) and \
                attr in ("annual_family_income", "annual_income", "income_slab") and "is_ews" not in attrs:
            add(rid, "income_for_ews", HIGH, attr, "is_ews / EWS certificate",
                "An income amount does not establish EWS status.", e)
        # 5. income certificate vs income threshold
        if re.search(r"income certificate", ev, re.I) and attr in ("annual_family_income", "annual_income"):
            add(rid, "income_for_certificate", HIGH, attr, "income_certificate_available (separate fact)",
                "Possessing an income certificate is distinct from meeting an income threshold.", e)
        # 6. land threshold on a boolean ownership flag
        if re.search(r"(at least|minimum|more than|up to|upto)\s*[\d.,]+\s*(acre|hectare|sq)", ev, re.I) and \
                attr in ("owns_agricultural_land", "is_farmer") and not any(
                    a in ("land_size_acres",) or "land_size" in a or "holding" in a for a in attrs):
            add(rid, "land_flag_for_threshold", HIGH, attr, "numeric landholding threshold",
                "Land ownership/ farmer status does not capture the landholding threshold.", e)
        # 7. threshold encoded in a boolean attribute name
        if re.fullmatch(r"x_.*(percent|_percent|_pct|sqm|hectare|acres|or_more|at_least|minimum|_51|_40).*", attr) \
                and r.get("operator") in ("is_true", "is_false"):
            if not any(a in ("land_size_acres", "disability_percentage") or "percentage" in a for a in attrs):
                add(rid, "threshold_in_boolean_name", MED, attr, "separate numeric threshold attribute",
                    "The threshold is embedded in the attribute name and is not independently evaluable.", e)
        # 8. caste mismatch: description names a different category than the value
        if attr == "social_category":
            val = r.get("value")
            vals = {str(x).lower() for x in (val if isinstance(val, list) else [val])}
            named = set()
            for code, words in (("sc", r"scheduled caste|\bSC\b"), ("st", r"scheduled tribe|\bST\b"),
                                ("obc", r"other backward|\bOBC\b"), ("ews", r"\bEWS\b|economically weaker")):
                if re.search(words, d, re.I):
                    named.add(code)
            if named and vals and not (named & vals):
                add(rid, "caste_value_mismatch", HIGH, f"social_category={sorted(vals)}",
                    f"category {sorted(named)}", "The mapped category value does not match the category named "
                    "in the rule description.", e)
        # 9. age bracket incomplete
        if attr == "age" and r.get("operator") in ("gte", "gt", "lte", "lt") and \
                re.search(r"between\s+\d+\s*(and|to|-)\s*\d+|\d+\s*(to|-)\s*\d+\s*year", ev, re.I):
            has_lo = any(x["attribute"] == "age" and x["operator"] in ("gte", "gt") for x in reqs.values())
            has_hi = any(x["attribute"] == "age" and x["operator"] in ("lte", "lt") for x in reqs.values())
            if not (has_lo and has_hi):
                add(rid, "age_bracket_incomplete", HIGH, f"age {r['operator']} {r.get('value')}",
                    "both lower and upper age bounds", "The source states an age range but only one bound "
                    "is captured.", e)
        # 10. registration status generic
        if re.search(r"registered (with|under|as)|registration (number|no)", ev, re.I) and \
                attr in ("occupation", "is_farmer", "is_shg_member") and "regist" not in attr:
            add(rid, "registration_status_generic", MED, attr, "registration-specific attribute",
                "Registration with a specific body is a distinct fact from occupation/membership.", e)
        # 11. duration qualifier
        time_in_name = re.search(r"year|month|duration|native|resident|permanent|within|since|"
                                 r"blacklist|incapacity|absence|age", attr, re.I)
        if re.search(r"(for|last|past)\s+\d+\s*(years|yrs)|minimum\s+\d+\s*(years|yrs)", ev, re.I) and \
                not (attr in ("years_in_state", "age", "__condition__") or time_in_name or has_numeric_duration) and \
                r.get("operator") not in ("gte", "lte", "gt", "lt"):
            add(rid, "duration_qualifier_missing", MED, attr, "duration/validity attribute",
                "A duration qualifier appears in the source but the mapped attribute is not time-based.", e)
        # 12. self-declared vs documentary verification
        vb = r.get("verification_basis")
        doc_proof = re.search(
            r"\b(must|should|shall|required)\b.{0,50}\b(certificate|documentary proof|proof of)\b|"
            r"\bcertificate of\b.{0,30}\b(disability|income|caste|domicile|residence|marriage|death)\b", ev, re.I)
        if vb == "applicant_reported" and doc_proof and not _doc_covers(sch, e):
            add(rid, "documentary_evidence_on_self_declared", HIGH, attr, "documentary attribute / separate proof",
                "The source requires documentary proof, but the mapped attribute is applicant-reported.", e)
        if vb == "documentary" and re.search(r"\b(self[- ]declaration|declare|declaration)\b", ev, re.I):
            add(rid, "self_declaration_on_documentary", MED, attr, "applicant-reported attribute",
                "The source allows a self-declaration, but the mapped attribute implies documentary evidence.", e)
        # 13. household/family scope
        if re.search(r"household income|family income", ev, re.I) and attr == "annual_income":
            add(rid, "scope_mismatch_income", HIGH, "annual_income (individual)", "annual_family_income (household)",
                "Household/family income is not the same fact as the applicant's individual income.", e)
    # de-duplicate
    seen, uniq = set(), []
    for f in flags:
        k = (f["rule_id"], f["check"], ntext(f["evidence"]))
        if k in seen:
            continue
        seen.add(k)
        uniq.append(f)
    return uniq


LABELS = {
    "gender_for_woman_entrepreneur": "gender used for woman entrepreneur",
    "generic_farmer_for_tenant": "generic farmer for tenant farmer",
    "generic_farmer_for_landless": "generic farmer/land owner for landless",
    "disability_flag_for_percentage": "disability flag for percentage/benchmark",
    "income_for_bpl": "income used for BPL status",
    "income_for_ews": "income used for EWS status",
    "income_for_certificate": "income used for income certificate",
    "land_flag_for_threshold": "land flag used for a threshold",
    "threshold_in_boolean_name": "threshold encoded in boolean name",
    "caste_value_mismatch": "caste value mismatch",
    "age_bracket_incomplete": "age bracket incomplete",
    "registration_status_generic": "registration status too generic",
    "duration_qualifier_missing": "duration qualifier missing",
    "scope_mismatch_income": "individual vs household income scope",
    "documentary_evidence_on_self_declared": "documentary proof on a self-declared attribute",
    "self_declaration_on_documentary": "self-declaration on a documentary attribute",
}


def main():
    rules = json.loads((OUT / "rules_250.json").read_text(encoding="utf-8"))["schemes"]
    results = OrderedDict()
    counts, sev = Counter(), Counter()
    for sch in sorted(rules, key=lambda x: x["catalogue_order"]):
        flags = audit_scheme(sch)
        results[str(sch["scheme_id"])] = {"scheme_id": sch["scheme_id"],
                                          "scheme_name": sch["scheme_name"],
                                          "catalogue_order": sch["catalogue_order"],
                                          "source_method": sch["source_method"], "flags": flags}
        for f in flags:
            counts[f["check"]] += 1
            sev[f["severity"]] += 1
    (OUT / "specificity_audit_250.json").write_text(
        json.dumps({"schema_version": "scope250-specificity-v1", "counts": dict(counts),
                    "severity": dict(sev), "schemes": results}, indent=1, ensure_ascii=False),
        encoding="utf-8")

    L = ["# Attribute Specificity Audit — First 250 Schemes\n",
         "This audit tests whether each mapped attribute means exactly what the source requires. "
         "It targets broad-proxy substitutions and missing qualifiers (thresholds, durations, registration, scope). "
         "Flags are review items; high-confidence corrections are recorded in the scheme models.\n",
         f"High-severity flags: **{sev.get(HIGH, 0)}**; medium: **{sev.get(MED, 0)}**; low: **{sev.get(LOW, 0)}**.\n",
         "## Flags by check\n", "| Check | Flags |\n|---|---:|"]
    for k, n in counts.most_common():
        L.append(f"| {LABELS.get(k, k)} (`{k}`) | {n} |")
    high = [r for r in results.values() if any(f["severity"] == HIGH for f in r["flags"])]
    L.append(f"\n## Schemes with high-severity specificity flags ({len(high)})\n")
    L.append("| # | id | Scheme | Flags | Checks |\n|---:|---:|---|---:|---|")
    for r in high:
        hf = [f for f in r["flags"] if f["severity"] == HIGH]
        L.append(f"| {r['catalogue_order']} | {r['scheme_id']} | {r['scheme_name']} | {len(hf)} | "
                 f"{', '.join(sorted({f['check'] for f in hf}))[:130]} |")
    L.append("\n## Per-scheme findings\n")
    for sid, r in results.items():
        if not r["flags"]:
            continue
        L.append(f"### {r['catalogue_order']}. {r['scheme_name']} (scheme_id {sid})\n")
        L.append("| Severity | Check | Rule | Mapped attribute | Required specificity | Finding | Evidence |")
        L.append("|---|---|---|---|---|---|---|")
        for f in sorted(r["flags"], key=lambda x: {"high": 0, "medium": 1, "low": 2}[x["severity"]]):
            ev = (f.get("evidence") or "").replace("|", "\\|").replace("\n", " ")[:180]
            msg = f["message"].replace("|", "\\|")
            need = str(f["required_specificity"]).replace("|", "\\|")
            L.append(f"| {f['severity']} | `{f['check']}` | {f['rule_id']} | `{f['broad_attribute']}` | "
                     f"{need} | {msg} | {ev} |")
        L.append("")
    L.append("## Validation gate\n")
    L.append("A rule is not semantically accepted merely because its attribute exists in the registry. "
             "High-severity flags require a documented correction or an explicit review acceptance before the "
             "scheme's semantics are treated as verified. The traceability table remains the source of truth "
             "for source-to-rule comparison.")
    (OUT / "ATTRIBUTE_SPECIFICITY_AUDIT_250.md").write_text("\n".join(L), encoding="utf-8")
    print(f"specificity audit: {sev.get(HIGH,0)} high, {sev.get(MED,0)} medium, {sev.get(LOW,0)} low; "
          f"{len(high)} schemes with high flags")
    return dict(counts), dict(sev)


if __name__ == "__main__":
    main()
