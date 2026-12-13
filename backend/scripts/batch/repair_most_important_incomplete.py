#!/usr/bin/env python3
"""Evidence-led, offline repairs for the 13 incomplete priority-scheme outputs.

Writes a review copy and a change log. It does not call a model, modify the catalogue,
database, production rule registry, or the original extraction files.
"""
from __future__ import annotations

import argparse
import copy
import json
import shutil
from pathlib import Path

IDS = [17, 479, 485, 861, 888, 1030, 1354, 1388, 1897, 2604, 3796, 3899, 4328]


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def dump(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def note_fix(doc, summary, evidence):
    doc.setdefault("notes", {}).setdefault("manual_repairs", []).append(
        {"summary": summary, "evidence": evidence, "provider_calls": 0}
    )


def remove_reasons(doc, prefixes):
    n = doc.setdefault("notes", {})
    old = n.get("incomplete_reasons") or []
    n["incomplete_reasons"] = [r for r in old if not any(r.startswith(p) for p in prefixes)]


def set_complete_if_clear(doc):
    doc["notes"]["complete"] = not bool(doc["notes"].get("incomplete_reasons"))
    doc["status"] = "ok" if doc["notes"]["complete"] else "incomplete"


def add_units(req, *units):
    req["units"] = list(dict.fromkeys((req.get("units") or []) + list(units)))


def replace_tree_refs(node, replacements):
    if isinstance(node, str):
        return replacements.get(node, node)
    if isinstance(node, dict):
        out = dict(node)
        if isinstance(out.get("items"), list):
            out["items"] = [replace_tree_refs(x, replacements) for x in out["items"]]
        return out
    return node


def drop_tree_refs(node, ids):
    if isinstance(node, str):
        return None if node in ids else node
    if isinstance(node, dict):
        items = [drop_tree_refs(x, ids) for x in node.get("items", [])]
        items = [x for x in items if x is not None]
        return {"op": node.get("op", "all"), "items": items}
    return node


def repair(sid: int, d: dict, custom_attrs: dict) -> None:
    n = d.setdefault("notes", {})
    reqs = d.setdefault("requirements", {})

    if sid == 17:
        remove_reasons(d, ["relaxation relaxation limit is not specified"])
        note_fix(d, "Cleared false relaxation warning.",
                 "S7 explicitly says a prior valid card is an exclusion unless ownership/cultivation rights officially changed; R6 is negated and R7 is its exception in an OR branch.")

    elif sid == 479:
        remove_reasons(d, ["target audience category "])
        note_fix(d, "Resolved audience labels to listed beneficiary types.",
                 "Eligibility explicitly lists entrepreneurs and private firms (R8), fisheries entities and government bodies; audience labels are taxonomy, not extra eligibility gates.")

    elif sid == 485:
        unit_status = n.setdefault("unit_status", {})
        classifications = {
            "S50": "process", "S51": "process", "S52": "process", "S53": "process",
            "S54": "not_a_condition", "S69": "not_a_condition", "S93": "not_a_condition",
            "S100": "benefit", "S106": "process", "S107": "not_a_condition",
            "S121": "background", "S125": "background", "S130": "process",
        }
        unit_status.update(classifications)
        n["unaccounted_units"] = []
        remove_reasons(d, ["some text units were not accounted for"])
        note_fix(d, "Classified remaining source units instead of treating all as missing eligibility.",
                 "S50-S53 are SHG federation data-collection steps; S54/S69/S93/S107 are headings; S100 is loan-benefit handling; S106/S130 are implementation support; S121/S125 describe related programmes. Eligibility conditions remain represented in R1-R45.")

    elif sid == 861:
        remove_reasons(d, ["target audience category "])
        note_fix(d, "Resolved broad audience warning.",
                 "The source eligibility text says ‘Anyone can apply for the scheme’ (R1), which includes the catalogue’s registered-society audience label; that label is not an additional gate.")

    elif sid == 888:
        remove_reasons(d, ["age relaxation branch has no numeric relaxed limit",
                           "relaxation relaxation limit is not specified",
                           "age relaxation limit is not specified"])
        note_fix(d, "Resolved age-relaxation warning from explicit source limit.",
                 "S8 explicitly sets the special-group upper age limit to 45; R3 applies age <=35 outside the special group and R5 applies age <=45 within it.")

    elif sid == 1030:
        # JLG is explicitly in the source. The audience warning was literal-token matching.
        remove_reasons(d, ["target audience category ", "a conditional rule could not be represented safely"])
        # Two continuation bullets were being emitted as unconditional verbatim requirements,
        # despite R4 already listing these same legal forms.
        add_units(reqs["R4"], "S26", "S28")
        reqs.pop("U2", None)
        reqs.pop("U3", None)
        d["logic"] = drop_tree_refs(d["logic"], {"U2", "U3"})
        # R9 is a valid conditional Tarun Plus rule. The selector is explicitly defined and
        # asks whether the borrower is applying for Tarun Plus; keep it out of the base gate.
        reqs["R10"]["mandatory"] = False
        reqs["R9"]["applies_when"] = {
            "attribute": "x_applying_for_tarun_plus_loan", "operator": "is_true", "value": None
        }
        note_fix(d, "Restored Tarun Plus path and removed duplicate legal-form blockers.",
                 "S36 limits successful repayment of a prior Tarun loan to Tarun Plus applicants. R10’s registered boolean question supplies that scope. R4 already includes proprietary, partnership, private/public company, JLG and other legal forms; S26/S28 are repeated list items.")

    elif sid == 1354:
        remove_reasons(d, ["target audience category "])
        note_fix(d, "Resolved family-audience warning.",
                 "S6 explicitly identifies ‘All landholding farmers’ families’; R1 and R2 encode family landholding and farmer-family membership.")

    elif sid == 1388:
        remove_reasons(d, ["relaxation relaxation limit is not specified"])
        note_fix(d, "Resolved exception warning from explicit exception text.",
                 "S19 explicitly excludes government/PSE/local-body employees except MTS/Class IV/Group D; R12 is the negated exclusion and R16 is the stated exception. R14’s verbatim condition is explicitly marked exclusion_form.")

    elif sid == 1897:
        remove_reasons(d, ["relaxation relaxation limit is not specified"])
        note_fix(d, "Resolved exception warning from explicit branch.",
                 "S12 says subsequent failures are not condoned except for Group A courses; R8 is the negated failure rule and R9 is the Group A exception in the same OR branch.")

    elif sid == 2604:
        # The source has separate Fellowship (Part A) and Scholarship (Part B) tracks.
        # Make the path explicit, scope every part-only criterion, and remove duplicated
        # narrative/process units from the applicant eligibility gate.
        r0 = reqs["P1_R0"]
        r0["mandatory"] = True
        r0["condition_text"] = "Select the applicable track: Part-A Fellowship or Part-B Scholarship."
        r0["description"] = "Applicant must select Part-A Fellowship or Part-B Scholarship."
        reqs["P1_R0_NOT"] = copy.deepcopy(r0)
        reqs["P1_R0_NOT"].update({
            "id": "P1_R0_NOT", "description": r0["description"],
            "condition_text": r0["condition_text"], "operator": "is_false", "negate": False,
            "evidence": "The source presents separate Fellowship and Scholarship eligibility sections.",
            "units": ["S4"],
        })
        reqs["P1_R5"].update({"attribute": "age", "operator": "lte", "value": 36,
                              "new_attribute": None, "nature": "objective"})
        for rid in ("P1_R3", "P1_R4", "P1_R5", "P1_R6", "P1_R7", "P1_R8", "P1_R9", "P1_R10", "P1_R11"):
            reqs[rid]["applies_when"] = {"attribute": "x_applying_for_fellowship_part_a", "operator": "is_true", "value": None}
        for rid in ("P1_R16", "P1_R17", "P1_R18", "P1_R19", "P1_R20", "P1_R21", "P1_R22"):
            reqs[rid]["applies_when"] = {"attribute": "x_applying_for_fellowship_part_a", "operator": "is_false", "value": None}
        # State prohibited facts positively so the exclusion_form polarity is unambiguous.
        reqs["P1_R11"]["condition_text"] = "Applicant is availing another Union/State fellowship or scholarship for the same study."
        reqs["P1_R20"]["condition_text"] = "Applicant is availing another Centre/State scholarship for the same study."
        reqs["P1_R22"]["condition_text"] = "Applicant is applying for the Ministry's Post-Matric Scholarship for the same study."
        for rid in ("P1_R11", "P1_R20", "P1_R22"):
            reqs[rid]["exclusion_form"] = True
            reqs[rid]["condition"] = True
        # The same study-at-notified-institute, deadline, and verification items appear in both
        # sections; point the duplicate units to the common/Part-B requirements.
        for source, target in (("P2_R1", "P1_R16"), ("P2_R2", "P1_R31"), ("P2_R3", "P1_R15"),
                               ("P1_U4", "P1_R5"), ("P1_U5", "P1_R10"), ("P1_U6", "P1_R28"),
                               ("P1_U13", "P1_R14"), ("P1_U14", "P1_R13")):
            if source in reqs and target in reqs:
                add_units(reqs[target], *(reqs[source].get("units") or []))
                reqs[source]["mandatory"] = False
                reqs[source]["askable"] = False
                reqs[source]["nature"] = "background" if source in ("P1_U4", "P1_U5") else "procedural"
        # Administration/documentation and post-award details are retained in the record but
        # must not be asked as independent initial eligibility conditions.
        for rid in ("P1_R25", "P1_R26", "P1_R27", "P1_R28", "P1_U1", "P1_U2", "P1_U3",
                    "P1_U4", "P1_U5", "P1_U6", "P1_U7", "P1_U8", "P1_U9", "P1_U10",
                    "P1_U11", "P1_U12", "P1_U13", "P1_U14", "P2_R1", "P2_R2", "P2_R3"):
            if rid in reqs:
                reqs[rid]["mandatory"] = False
                reqs[rid]["askable"] = False
        for rid in ("P1_U1", "P1_U2", "P1_U3", "P1_U4", "P1_U5", "P1_U6", "P1_U7", "P1_U8",
                    "P1_U9", "P1_U10", "P1_U11", "P1_U12", "P1_U13", "P1_U14", "P2_R1", "P2_R2", "P2_R3"):
            if rid in reqs:
                reqs[rid]["nature"] = "background" if rid in ("P1_U1", "P1_U2", "P1_U3", "P1_U11", "P1_U12") else "procedural"
        # Merge all traceability units from these duplicates; the requirement rows remain for audit.
        d["logic"] = {
            "op": "all",
            "items": [
                "P1_R1", "P1_R2", "P1_R12", "P1_R13", "P1_R14", "P1_R15", "P1_R31", "P1_R32",
                "P1_R23", "P1_R24",
                {"op": "any", "items": [
                    {"op": "all", "items": ["P1_R0", "P1_R3", "P1_R4", "P1_R5",
                                                {"op": "any", "items": ["P1_R6", "P1_R7", "P1_R8", "P1_R9"]},
                                                "P1_R10", "P1_R11"]},
                    {"op": "all", "items": ["P1_R0_NOT", "P1_R16", "P1_R17",
                                                {"op": "any", "items": ["P1_R18", "P1_R19"]},
                                                "P1_R20", "P1_R21", "P1_R22"]},
                ]},
            ],
        }
        n.setdefault("admin", []).extend([
            "Part A/Part B use separate eligibility paths; the applicant must select the track before path-specific rules are evaluated.",
            "Income certificate timing and accepted evidence (Form-16 or designated authority certificate) are application-document steps, not independent eligibility gates.",
            "PVTG/women/IIT-AIIMS-IIM-IISER reservations are allocation priorities, not universal eligibility requirements.",
            "Satisfactory performance is a continuation condition after award, not an initial application gate.",
        ])
        remove_reasons(d, ["a conditional rule could not be represented safely"])
        note_fix(d, "Separated the Fellowship and Scholarship eligibility paths and removed duplicate/background blockers.",
                 "Source units S4-S84 define Part A; S38-S62 define Part B. Part A requires PG, 55%, age <=36, eligible institute, regular full-time M.Phil/Ph.D. and no other Union/State award. Part B requires notified admission, graduate/postgraduate course, family income <=₹6 lakh unless orphan, and its own exclusions. Shared ST and application requirements remain common.")

    elif sid == 3796:
        remove_reasons(d, ["target audience category "])
        note_fix(d, "Resolved audience taxonomy warning without broadening eligibility.",
                 "The official criterion remains the narrower artisan/craftsperson working with hands and tools (R1), plus traditional trade and self-employment requirements; the ‘Artists’ catalog tag is not treated as an applicant rule.")

    elif sid == 3899:
        # The second-child clause is an annual slot-allocation contingency, not a permanent
        # individual disqualification. The two-children cap remains separately represented by R14.
        reqs["R19"]["mandatory"] = False
        reqs["R19"]["askable"] = False
        reqs["R19"]["nature"] = "procedural"
        d["logic"] = drop_tree_refs(d["logic"], {"R19"})
        add_units(reqs["R11"], "S17")
        # J-1 is required only for US institutions; record an explicit scope question.
        custom_attrs["x_nos_university_is_in_usa"] = {
            "id": "x_nos_university_is_in_usa", "label": "University is in the United States",
            "data_type": "bool", "question": "Is the university or institute you applied to located in the United States?",
            "category": "education", "options": [], "unit": None, "ttl_days": 365,
        }
        reqs["R17"]["applies_when"] = {"attribute": "x_nos_university_is_in_usa", "operator": "is_true", "value": None}
        if "U1" in reqs:
            add_units(reqs["R17"], *(reqs["U1"].get("units") or []))
            reqs.pop("U1")
            d["logic"] = drop_tree_refs(d["logic"], {"U1"})
        n.setdefault("admin", []).append(
            "The second child of the same parents/guardians is considered only if slots remain in the final application cycle; this is an administrator allocation check, not automatic ineligibility."
        )
        remove_reasons(d, ["verification disputes the logic: R19"])
        note_fix(d, "Removed the false permanent second-child bar and scoped the US visa condition.",
                 "The source says no more than two children may receive awards, with the second considered if slots remain in the last cycle. R14 keeps the two-child cap; R19 is retained as an administrative contingency. S67/S103 limit J-1 to applicants to US universities.")

    elif sid == 4328:
        remove_reasons(d, ["target audience category "])
        # Separate the individual and non-individual routes. The male SC/ST rule must not
        # accidentally be applied to a business entity's representative.
        reqs["R3"]["applies_when"] = {"attribute": "applies_as_organisation", "operator": "is_false", "value": None}
        reqs["R5"]["applies_when"] = {"attribute": "applies_as_organisation", "operator": "is_true", "value": None}
        reqs["R10"]["applies_when"] = {"attribute": "applies_as_organisation", "operator": "is_false", "value": None}
        d["logic"] = {
            "op": "all", "items": ["R7", "R8", "R9", {"op": "any", "items": [
                {"op": "all", "items": ["R3", "R4", "R6"]},
                {"op": "all", "items": ["R5", "R6"]},
            ]}],
        }
        reqs["R10"]["mandatory"] = False
        reqs["R10"]["askable"] = False
        reqs["R10"]["nature"] = "background"
        note_fix(d, "Resolved entity audience and separated person/entity requirements.",
                 "The source description explicitly covers non-individual enterprises and requires a 51% SC/ST/woman shareholding and controlling stake. R3/R4 apply to individual applicants; R5 applies to business entities. The per-bank-branch target in R10 is a portfolio allocation target, not a borrower-level condition.")

    # Reconciled metadata and conditional rules no longer carry warnings. Retain any other
    # independently generated incomplete reason as incomplete.
    set_complete_if_clear(d)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", type=Path, default=Path("data/most_important_schemes_run_20261204"))
    ap.add_argument("--output", type=Path, default=Path("data/most_important_schemes_run_20261204/manual_repair_review"))
    args = ap.parse_args()
    src, out = args.source.resolve(), args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    defs_path = src / "_new_attribute_definitions.json"
    custom_attrs = load(defs_path) if defs_path.exists() else {}
    changes = []
    for sid in IDS:
        original = load(src / f"{sid}.json")
        repaired = copy.deepcopy(original)
        repair(sid, repaired, custom_attrs)
        dump(out / f"{sid}.json", repaired)
        changes.append({"scheme_id": sid, "scheme_name": repaired.get("scheme_name"),
                        "old_status": original.get("status"), "new_status": repaired.get("status"),
                        "remaining_reasons": repaired.get("notes", {}).get("incomplete_reasons", [])})
    dump(out / "_new_attribute_definitions.json", custom_attrs)
    dump(out / "repair_summary.json", {"source": str(src), "output": str(out), "provider_calls": 0,
                                       "schemes": changes})
    print(json.dumps({"output": str(out), "status_counts": {
        k: sum(1 for c in changes if c["new_status"] == k) for k in sorted({c["new_status"] for c in changes})},
        "schemes": changes}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
