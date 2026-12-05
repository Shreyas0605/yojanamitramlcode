"""Final exception register for unresolved high/medium semantic, specificity and lifecycle issues."""
from __future__ import annotations

import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
OUT = ROOT / "data" / "scope250"

CLASS = {
    "or_and_mismatch": ("source_ambiguity", "Confirm the OR grouping; convert to an any-node or keep AND with rationale."),
    "any_without_or_cue": ("false_positive", "Confirm the any-group is structurally supported; otherwise merge."),
    "conditional_not_modeled": ("missing_qualifier", "Add applies_when / a category-specific variant or explicit rule."),
    "exclusion_polarity": ("incorrect_mapping", "Set kind=exclusion and negate=true."),
    "exclusion_not_in_tree": ("incorrect_mapping", "Attach the exclusion to the eligibility tree."),
    "threshold_not_in_evidence": ("missing_qualifier", "Confirm the threshold; add a numeric rule or correct the evidence."),
    "ownership_control_incomplete": ("missing_attribute", "Add both an ownership threshold and an independent control rule."),
    "benefit_in_eligibility": ("incorrect_mapping", "Move the benefit/amount statement to benefit_pathways."),
    "possible_subject_mismatch": ("incorrect_mapping", "Rescope to a child/student/household attribute."),
    "document_in_eligibility": ("incorrect_mapping", "Move the certificate/proof statement to documents/procedural."),
    "unrepresented_exclusion": ("genuine_issue", "Extract the missing exclusion, with the source sentence as evidence."),
    "unrepresented_eligibility": ("genuine_issue", "Extract the missing condition or document why it is not a condition."),
    "claim_exclusion_not_modelled": ("missing_qualifier", "Model as a claim/benefit exclusion, not eligibility."),
    "gender_for_woman_entrepreneur": ("incorrect_mapping", "Use is_woman_entrepreneur."),
    "generic_farmer_for_tenant": ("false_positive", "Broad farmer inclusion; no change unless tenant-only wording exists."),
    "generic_farmer_for_landless": ("missing_attribute", "Use is_landless."),
    "disability_flag_for_percentage": ("missing_qualifier", "Use disability_percentage or a benchmark-disability attribute."),
    "income_for_bpl": ("incorrect_mapping", "Use is_bpl / BPL-proof; keep income threshold separate if stated."),
    "income_for_ews": ("incorrect_mapping", "Use is_ews; keep income threshold separate if stated."),
    "income_for_certificate": ("incorrect_mapping", "Separate the income threshold from income-certificate possession."),
    "land_flag_for_threshold": ("missing_qualifier", "Use a numeric landholding attribute."),
    "threshold_in_boolean_name": ("missing_qualifier", "Replace with a numeric threshold or document the yes/no design."),
    "caste_value_mismatch": ("incorrect_mapping", "Correct the category value(s)."),
    "age_bracket_incomplete": ("missing_qualifier", "Add the missing lower/upper age bound."),
    "registration_status_generic": ("missing_attribute", "Use a registration-specific attribute."),
    "duration_qualifier_missing": ("missing_qualifier", "Use a duration/validity attribute."),
    "scope_mismatch_income": ("incorrect_mapping", "Use annual_family_income for household income."),
    "documentary_evidence_on_self_declared": ("missing_attribute", "Add the documentary attribute or document requirement."),
    "self_declaration_on_documentary": ("incorrect_mapping", "Use an applicant-reported attribute."),
    "scheme_not_active": ("lifecycle", "Do not surface as an open application; verify effective dates."),
    "lifecycle_conflict": ("source_ambiguity", "Reconcile official status against the catalogue."),
    "application_link_missing": ("lifecycle", "Record the application route or mark offline."),
    "custom_attribute_error": ("missing_attribute", "Fix the definition/type and re-validate the engine."),
}

OVERRIDES = {
    (84, "R4", "threshold_in_boolean_name"): ("incorrect_mapping", "Administrative committee duty, not an applicant threshold; move out of eligibility."),
    (85, "R10", "threshold_in_boolean_name"): ("false_positive", "Composite 'at least one parent' fact; a boolean is appropriate."),
    (97, "R27", "threshold_in_boolean_name"): ("incorrect_mapping", "Post-enrolment time commitment; not initial eligibility."),
    (199, "R1", "threshold_in_boolean_name"): ("false_positive", "Composite birth/domicile alternative; boolean captures the fact."),
    (202, "R7", "threshold_in_boolean_name"): ("missing_qualifier", "Conditional contribution percentage (10% general / 5% special); model conditionally."),
    (202, "R8", "threshold_in_boolean_name"): ("missing_qualifier", "Conditional contribution percentage (10% general / 5% special); model conditionally."),
    (222, "R2", "threshold_in_boolean_name"): ("incorrect_mapping", "Evidence says 'three consecutive times', not three years of registration."),
    (261, "R2", "threshold_in_boolean_name"): ("incorrect_mapping", "Evidence says six months after registration, not three years."),
    (249, "R3", "threshold_in_boolean_name"): ("incorrect_mapping", "Evidence is about societal impact, not five years of contributions."),
    (16, "R1", "generic_farmer_for_tenant"): ("false_positive", "The scheme explicitly includes all farmers, owner cultivators and tenant farmers."),
    (15, "R4", "self_declaration_on_documentary"): ("false_positive", "The fact itself includes a sowing declaration alongside land records; the attribute is correctly documentary."),
    (95, "R4", "duration_qualifier_missing"): ("false_positive", "Five years is the subsidy/benefit term, not an eligibility duration; the attribute itself (loan in the current FY) is correct."),
    (8, "R6", "benefit_in_eligibility"): ("false_positive", "This is an exclusion of institutionalised persons; 'fully subsidized' describes the institutions, not a benefit the applicant receives."),
    (238, "R9", "benefit_in_eligibility"): ("false_positive", "This is a prior-subsidy exclusion, not a benefit description inside eligibility."),
    (97, "R27", "threshold_in_boolean_name"): ("false_positive", "Spending 100% of research time is a genuine applicant commitment; a boolean is appropriate."),
    (222, "R2", "threshold_in_boolean_name"): ("incorrect_mapping", "Replaced with numeric consecutive-years membership (>= 3)."),
    (217, "R1", "duration_qualifier_missing"): ("false_positive", "No duration qualifier is stated; 'enrolled/pursuing' is the condition."),
    (238, "R7", "duration_qualifier_missing"): ("false_positive", "The qualifier is land size (1.5 acres), already captured; land records are documentary proof."),
    (260, "R7", "self_declaration_on_documentary"): ("false_positive", "A death certificate is documentary; no self-declaration is involved."),
    (87, "R5", "threshold_in_boolean_name"): ("missing_qualifier", "One calf per year is a threshold; model as a numeric claim limit if the engine needs it."),
    (98, "R5", "threshold_in_boolean_name"): ("missing_qualifier", "Minimum age 18 is numeric; use an age/scoped age attribute."),
    (99, "R3", "threshold_in_boolean_name"): ("missing_qualifier", "15 litres/day is numeric; use a numeric milk-yield attribute."),
    (106, "R5", "threshold_in_boolean_name"): ("missing_qualifier", "Five hospitalised days is numeric; use a numeric duration attribute."),
    (118, "R10", "threshold_in_boolean_name"): ("missing_qualifier", "48-hour imprisonment threshold is numeric; model as a negated numeric rule."),
    (118, "R14", "threshold_in_boolean_name"): ("missing_qualifier", "48-hour imprisonment threshold is numeric; model as a negated numeric rule."),
    (118, "R5", "threshold_in_boolean_name"): ("missing_qualifier", "One-year registration duration is numeric; use a registration-duration attribute."),
    (232, "R2", "duration_qualifier_missing"): ("missing_qualifier", "Three years of registration is a duration; use a registration-duration attribute."),
    (237, "R4", "threshold_in_boolean_name"): ("missing_qualifier", "40% orthopaedic disability is numeric; use a disability-percentage attribute with the orthopaedic scope."),
    (269, "R5", "threshold_in_boolean_name"): ("missing_qualifier", "Top-one-percent rank is a percentile threshold; use a percentile/rank attribute."),
    (265, "R4", "ownership_control_incomplete"): ("false_positive", "This is a disqualification of promoter-shareholders, not an ownership-threshold rule."),
    (199, "R3", "threshold_not_in_evidence"): ("incorrect_mapping", "The rule is the 4.5 lakh SC/ST/OBC limit but the evidence quote is the 1.8 lakh general limit; replace the evidence with the category-specific sentence."),
    (231, "R4", "threshold_not_in_evidence"): ("incorrect_mapping", "The rule is the 45% SC/ST threshold but the evidence quote is the 55% general threshold; replace the evidence with the category-specific sentence."),
    (122, "R1", "or_and_mismatch"): ("false_positive", "The 'university or affiliated college' wording describes one enrolment fact; it is not an OR between two requirements."),
    (85, "R9", "or_and_mismatch"): ("false_positive", "R9 is a single composite boolean that already encodes 'resident of Haryana OR Haryana domicile'; R10 is the separate co-residence requirement."),
    (88, "R6", "or_and_mismatch"): ("false_positive", "The OR is inside one condition ('criminal or financial matters'); R6 and R7 are joined by 'and' and are both required."),
    (97, "R3", "or_and_mismatch"): ("false_positive", "Part (a) 'not in regular/permanent employment' and part (b) 'will leave a temporary position' are concurrent conditions, not alternatives."),
    (97, "R4", "exclusion_polarity"): ("false_positive", "Part (b) is a positive commitment (leave the temporary post if approved), not an exclusion."),
    (97, "R8", "exclusion_polarity"): ("false_positive", "R8 is the Category-II qualification pathway; the 'not eligible' note belongs to R9 and is now attached there only."),
    (158, "R1", "or_and_mismatch"): ("false_positive", "R1 is a single boolean covering the list of eligible course categories; it is not an OR between separate requirements."),
    (190, "R4", "or_and_mismatch"): ("false_positive", "The 'employed OR own business' alternative is captured by R5's single boolean; R4 (tailoring work) is a concurrent condition."),
    (200, "R1", "conditional_not_modeled"): ("false_positive", "The nationality clause is unconditional; the age relaxation applies only to the age requirement."),
    (200, "R2", "conditional_not_modeled"): ("false_positive", "The overseas-employment clause is unconditional; the age relaxation applies only to the age requirement."),
    (18, "R4_RELAX", "threshold_not_in_evidence"): ("false_positive", "Derived threshold 50 = 55 - 5; the relaxation is recorded in the rule's relaxation metadata."),
    (150, "R2_RELAX", "threshold_not_in_evidence"): ("false_positive", "Derived threshold 50 = 55 - 5; relaxation recorded in metadata."),
    (150, "R7", "threshold_not_in_evidence"): ("false_positive", "Derived threshold 35 = 30 + 5; relaxation recorded in metadata."),
    (150, "R8", "threshold_not_in_evidence"): ("false_positive", "Derived threshold 33 = 30 + 3; relaxation recorded in metadata."),
    (185, "R5", "threshold_not_in_evidence"): ("false_positive", "Derived threshold 37 = 32 + 5; relaxation recorded in metadata."),
    (185, "R6", "threshold_not_in_evidence"): ("false_positive", "Derived threshold 35 = 32 + 3; relaxation recorded in metadata."),
    (200, "R4", "threshold_not_in_evidence"): ("false_positive", "Derived limit: below 48 = below 45 + 3; relaxation recorded in metadata."),
    (200, "R5", "threshold_not_in_evidence"): ("false_positive", "Derived limit: below 50 = below 45 + 5; relaxation recorded in metadata."),
}


def load(name):
    p = OUT / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def main():
    rules = json.loads((OUT / "rules_250.json").read_text(encoding="utf-8"))["schemes"]
    names = {s["scheme_id"]: s["scheme_name"] for s in rules}
    sem = load("semantic_audit_250.json") or {"schemes": {}}
    spec = load("specificity_audit_250.json") or {"schemes": {}}
    life = load("lifecycle_audit_250.json") or {"flags": []}
    cust = load("custom_attributes_250.json") or {"validation": {"errors": []}}

    entries = []

    def add(severity, sid, rid, check, evidence, reason):
        ov = OVERRIDES.get((int(sid), rid, check)) if sid else None
        cls, action = ov if ov else CLASS.get(check, ("genuine_issue", "Manual review."))
        status = "closed_false_positive" if cls == "false_positive" else "unresolved"
        entries.append({"severity": severity, "scheme_id": sid, "scheme_name": names.get(int(sid)) if sid else None,
                        "rule_id": rid, "check": check, "classification": cls, "status": status,
                        "evidence": (evidence or "")[:600], "reason": reason,
                        "recommended_action": action})

    for sid, r in sem.get("schemes", {}).items():
        for f in r.get("flags", []):
            if f.get("severity") in ("high", "medium"):
                add(f["severity"], sid, f.get("rule_id"), f["check"], f.get("evidence"), f.get("message", ""))
    for sid, r in spec.get("schemes", {}).items():
        for f in r.get("flags", []):
            if f.get("severity") in ("high", "medium"):
                add(f["severity"], sid, f.get("rule_id"), f["check"], f.get("evidence"),
                    f"{f.get('message','')} (mapped `{f.get('broad_attribute')}`; needs {f.get('required_specificity')})")
    for f in life.get("flags", []):
        add("medium", f.get("scheme_id"), None, f["check"], "; ".join(f.get("notes") or []),
            f"lifecycle status {f.get('status')} (effective end {f.get('effective_end') or f.get('expires_at') or 'unknown'})")
    for e in cust.get("validation", {}).get("errors", []):
        add("high", e.get("scheme_id"), e.get("rule_id"), "custom_attribute_error", e.get("attribute"),
            e.get("error", ""))

    # resolved corrections recorded in the models
    resolved = []
    for s in rules:
        for c in s.get("corrections", []):
            resolved.append({"scheme_id": s["scheme_id"], "scheme_name": s["scheme_name"],
                             "action": c.get("action"), "detail": c.get("reason"), "evidence": c.get("evidence")})
        for c in s.get("conflicts", []):
            if c.get("status") in ("corrected", "verified"):
                resolved.append({"scheme_id": s["scheme_id"], "scheme_name": s["scheme_name"],
                                 "action": c.get("field"), "detail": c.get("note"), "evidence": None})

    by_class = Counter(e["classification"] for e in entries)
    by_sev = Counter(e["severity"] for e in entries)
    material = [e for e in entries if e["status"] != "closed_false_positive"]
    summary = {"high": by_sev.get("high", 0), "medium": by_sev.get("medium", 0),
               "material_unresolved": len(material), "by_class": dict(by_class),
               "resolved_corrections": len(resolved)}
    (OUT / "exception_register_250.json").write_text(
        json.dumps({"schema_version": "scope250-exceptions-v1",
                    "generated_at": datetime.now(timezone.utc).isoformat(),
                    "summary": summary, "entries": entries, "resolved": resolved},
                   indent=1, ensure_ascii=False), encoding="utf-8")

    L = ["# Final Exception Register — First 250 Schemes\n",
         f"Generated: {datetime.now(timezone.utc).isoformat()}  \n",
         "Every unresolved high/medium semantic, specificity or lifecycle issue, with its source statement, "
         "affected scheme/rule, classification, reason and recommended action. False positives are recorded but "
         "closed; they are excluded from the material-unresolved count.\n",
         "## Summary\n", "| Metric | Count |\n|---|---:|",
         f"| High severity | {summary['high']} |",
         f"| Medium severity | {summary['medium']} |",
         f"| Material unresolved (high+medium, excluding false positives) | {summary['material_unresolved']} |",
         f"| Resolved corrections recorded in models | {summary['resolved_corrections']} |"]
    L.append("\n## By classification\n| Classification | Count |\n|---|---:|")
    for k, n in by_class.most_common():
        L.append(f"| {k} | {n} |")
    L.append("\n## Register\n")
    L.append("| Severity | Scheme | Rule | Check | Classification | Source statement / evidence | Reason | Recommended action |")
    L.append("|---|---|---|---|---|---|---|---|")
    for e in sorted(entries, key=lambda x: ({"high": 0, "medium": 1}[x["severity"]],
                                            int(x["scheme_id"]) if x["scheme_id"] else 0,
                                            str(x.get("rule_id") or ""))):
        ev = (e["evidence"] or "").replace("|", "\\|").replace("\n", " ")[:240]
        reason = (e["reason"] or "").replace("|", "\\|")[:200]
        L.append(f"| {e['severity']} | {e['scheme_id'] or '—'} {e['scheme_name'] or ''} | {e['rule_id'] or '—'} | "
                 f"`{e['check']}` | {e['classification']} | {ev} | {reason} | {e['recommended_action']} |")
    L.append("\n## Resolved in this run\n")
    L.append(f"{len(resolved)} corrections are recorded in the scheme models (attribute specificity, exclusion "
             "polarity, threshold recovery, evidence completion, logic repair). See each scheme's `corrections` "
             "and `conflicts` blocks.")
    (OUT / "EXCEPTION_REGISTER_250.md").write_text("\n".join(L), encoding="utf-8")
    print(f"exception register: {summary}")
    return summary


if __name__ == "__main__":
    main()
