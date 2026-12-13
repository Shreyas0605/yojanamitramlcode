"""Build ORIGINAL_GT_SUPPLEMENT.json: logic trees + new per-condition fields for the original
30-scheme / 169-condition benchmark. No original expected value is changed; disagreements are
recorded under "disputes".

Run:  ./venv/Scripts/python -I stress_test/overhaul/benchmark/build_original_supplement.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from gtlib import ALL, ANY, aw  # noqa: E402
from orig_loader import load_original  # noqa: E402

ATTRIBUTE_MAP = {
    "residence_type": {"vocab_id": "residence_area", "note": "same meaning (vocabulary alias)"},
    "land_holding_acres": {"vocab_id": "land_size_acres", "note": "same unit (acres)"},
    "is_govt_employee": {"vocab_id": "is_government_employee", "note": "same meaning"},
    "owns_house": {"vocab_id": None, "note": "no exact vocabulary id; has_pucca_house is narrower (pucca only) -> dynamic 'owns a residential house'"},
    "aadhaar_bank_linked": {"vocab_id": None, "note": "no exact vocabulary id; has_bank_account loses the Aadhaar-linkage qualifier -> dynamic"},
    "annual_income": {"vocab_id": "annual_income", "note": "already a vocabulary id (personal annual income, Rs/year)"},
    "annual_family_income": {"vocab_id": "annual_family_income", "note": "already a vocabulary id"},
    "occupation": {"vocab_id": "occupation", "note": "already a vocabulary id"},
    "employment_status": {"vocab_id": "employment_status", "note": "already a vocabulary id"},
}

VALUE_MAP = {
    "state": {"Karnataka": "karnataka", "Maharashtra": "maharashtra", "Tamil Nadu": "tamil_nadu"},
    "marital_status": {"single": "never_married"},
    "education_level (operator gte)": {"secondary": "secondary or higher by EDUCATION_RANK: secondary, higher_secondary, diploma, graduate, postgraduate, doctorate"},
}

LOGIC = {
    "ST14": ALL(1, 2, 3),
    "ST15": ALL(1, 2, ANY(3, 4), ANY(5, 6), 7),
    "ST16": ALL(ANY(1, 2), 3, 4),
    "ST17": ALL(1, 2, 3, 4),
}

# Per-condition supplements: dynamic meaning (m), subject (s), nature (n), qualifiers (q), applies_when (aw), notes
SUP = {
    "ST01-C01": {"q": ["permanent resident (domicile)"]},
    "ST01-C03": {"q": ["inclusive (not exceed)"]},
    "ST02-C03": {"q": ["strictly below"]},
    "ST03-C03": {"notes": "residence_type maps to residence_area."},
    "ST03-C04": {"q": ["BPL ration card"]},
    "ST04-C01": {"q": ["currently enrolled"], "notes": "Currently enrolled in PG implies education_status = pursuing; see disputes."},
    "ST04-C04": {"notes": "Original value 'single' corresponds to vocabulary option never_married (see value_map/disputes)."},
    "ST05-C03": {"m": "years of prior agricultural (farming) experience"},
    "ST05-C04": {"m": "holds a valid agricultural training certificate", "q": ["valid"]},
    "ST05-C05": {"m": "has hands-on experience operating agricultural machinery"},
    "ST06-C01": {"m": "has completed a certified skill development programme", "q": ["certified"]},
    "ST06-C02": {"m": "has completed a recognised apprenticeship of at least 6 months' duration", "q": ["recognised", "at least 6 months"]},
    "ST07-C01": {"m": "is a registered member of a recognised cooperative society", "notes": "Look-alike: cooperative membership, not FPO membership."},
    "ST07-C02": {"m": "number of milch cattle owned by the applicant"},
    "ST07-C03": {"m": "has supplied milk to the cooperative for at least 12 consecutive months", "q": ["12 consecutive months"]},
    "ST08-C01": {"m": "has participated in a government-sponsored entrepreneurship programme"},
    "ST08-C02": {"m": "holds a valid professional licence or trade registration", "q": ["valid"]},
    "ST08-C03": {"m": "the applicant's enterprise was registered within the last 24 months", "s": "other", "q": ["within the last 24 months"]},
    "ST09-C01": {"m": "holds a valid marine fishing licence issued by the Fisheries Department",
                 "q": ["marine, not inland", "issued by the Fisheries Department", "valid"]},
    "ST09-C02": {"m": "years of active marine (sea) fishing experience", "q": ["active", "sea fishing only"],
                 "notes": "Look-alike: not years of farming or inland fishing."},
    "ST09-C03": {"m": "length (metres) of the applicant's fishing boat"},
    "ST10-C01": {"m": "has a functional borewell or open well on the farm"},
    "ST10-C02": {"m": "already has a grid-connected agricultural electricity connection",
                 "notes": "Look-alike: agricultural electricity connection (not domestic, not LPG)."},
    "ST10-C03": {"m": "uses micro-irrigation (drip or sprinkler) on the irrigated plot"},
    "ST11-C01": {"m": "holds a valid income certificate issued within the last six months", "q": ["issued within the last 6 months", "valid"]},
    "ST11-C03": {"q": ["issued by a competent authority"]},
    "ST12-C02": {"q": ["UDID or disability certificate issued by a medical board", "valid"]},
    "ST12-C03": {"m": "has a bank account linked (seeded) with Aadhaar", "q": ["linked with Aadhaar", "for DBT"],
                 "notes": "aadhaar_bank_linked is not a vocabulary id (attribute_map -> dynamic)."},
    "ST13-C02": {"q": ["land ownership document: RTC / Pahani / Patta"]},
    "ST14-C02": {"m": "holds a valid GST registration certificate or Udyam registration", "notes": "Internal OR inside one condition."},
    "ST14-C03": {"m": "maintains an active current bank account", "q": ["current account", "active"]},
    "ST15-C04": {"q": ["personal annual earnings", "strictly less than"]},
    "ST15-C06": {"m": "holds a recognised skill certificate", "q": ["recognised"]},
    "ST15-C07": {"m": "years of relevant work experience", "q": ["relevant"]},
    "ST16-C01": {"notes": "Applicant branch of the 'applicant OR spouse is a registered farmer' rule."},
    "ST16-C02": {"m": "the applicant's spouse is a registered farmer", "s": "spouse"},
    "ST16-C03": {"s": "household", "q": ["total family landholding"], "notes": "land_holding_acres maps to land_size_acres (family scope)."},
    "ST16-C04": {"m": "the spouse's Aadhaar is linked to the farm record", "s": "spouse", "aw": aw("marital_status", "eq", "married"),
                 "q": ["spouse's Aadhaar linked to the farm record"]},
    "ST17-C01": {"q": ["full-time", "college student"]},
    "ST17-C02": {"aw": aw("social_category", "eq", "general")},
    "ST17-C03": {"aw": aw("social_category", "in", ["sc", "st", "obc", "obc_ii"]),
                 "notes": "Categories not named (ews/nt/vjnt/dnc) are not covered by either rule."},
    "ST17-C04": {"m": "percentage of marks in the previous qualifying examination", "notes": "exam_percentage now exists in the vocabulary (see disputes)."},
    "ST18-C01": {"q": ["widow, or divorced/separated single woman"]},
    "ST18-C02": {"s": "child", "q": ["dependent", "child aged below 18"]},
    "ST19-C01": {"m": "owns a residential house", "notes": "owns_house is not a vocabulary id (attribute_map)."},
    "ST19-C02": {"m": "has an active domestic electricity connection", "q": ["domestic", "active"],
                 "notes": "Look-alike: electricity connection, not LPG."},
    "ST19-C03": {"m": "has previously received the same solar rooftop subsidy"},
    "ST19-C04": {"notes": "is_govt_employee maps to is_government_employee."},
    "ST19-C05": {"m": "has received assistance under PM Surya Ghar Yojana"},
    "ST20-C02": {"m": "agricultural land owned (hectares)", "q": ["unit of the original value: hectares"],
                 "notes": "Original keeps hectares (lte 2); canonical form is land_size_acres lte 4.94 (see disputes). Test values are in hectares."},
    "ST20-C04": {"m": "is receiving any other State agricultural interest subsidy"},
    "ST21-C01": {"m": "works in the unorganised sector", "notes": "is_daily_wage_worker ('Daily wage / unorganised worker') captures this (see disputes)."},
    "ST21-C03": {"q": ["monthly Rs 15,000 converted to annual (x12)"]},
    "ST21-C04": {"m": "is covered under EPFO, ESIC or NPS"},
    "ST21-C05": {"s": "household"},
    "ST22-C03": {"m": "the household already has an LPG connection from any Oil Marketing Company", "s": "household",
                 "q": ["from any OMC"], "notes": "Look-alike: LPG connection, not electricity."},
    "ST22-C04": {"m": "owns a motorised four-wheeler vehicle"},
    "ST23-C01": {"notes": "'must be a graduate' should admit postgraduates too (see disputes)."},
    "ST23-C03": {"n": "subjective"}, "ST23-C04": {"n": "subjective"}, "ST23-C05": {"n": "subjective"},
    "ST24-C01": {"n": "subjective"}, "ST24-C02": {"n": "procedural"}, "ST24-C03": {"n": "procedural"},
    "ST25-C02": {"n": "subjective"}, "ST25-C03": {"n": "subjective"},
    "ST26-C01": {"m": "years of farming experience"},
    "ST26-C03": {"m": "agricultural landholding (hectares)", "q": ["unit of the original value: hectares"],
                 "notes": "Canonical form is land_size_acres lte 4.94 (see disputes). Test values are in hectares."},
    "ST26-C04": {"m": "attendance percentage in the training programme"},
    "ST27-C01": {"m": "days for which the applicant's skill certificate remains valid from the date of application",
                 "q": ["counted from the date of application"]},
    "ST27-C02": {"m": "completed the training within the previous 3 years", "q": ["within the previous 3 years"]},
    "ST27-C03": {"q": ["inclusive"]},
    "ST28-C01": {"q": ["stated in the description"]},
    "ST28-C02": {"notes": "residence_type maps to residence_area."},
    "ST28-C04": {"m": "has an active savings bank account linked with Aadhaar", "q": ["savings account", "active", "linked with Aadhaar"]},
    "ST28-C05": {"notes": "Footnote 2 relaxes the upper limit to 50 for SC/ST; the original has no condition for it (see disputes)."},
    "ST28-C07": {"notes": "Ordinal gte: secondary or higher."},
    "ST28-C08": {"m": "years of prior agricultural experience"},
    "ST28-C09": {"m": "holds a valid agricultural training certificate from a recognised KVK", "q": ["issued by a recognised KVK", "valid"]},
    "ST28-C10": {"m": "is a registered member of a Farmer Producer Organisation (FPO) or a cooperative society"},
    "ST28-C11": {"m": "possesses a valid soil health card for the plot", "q": ["valid", "for their plot"]},
    "ST28-C12": {"q": ["owned or leased"], "notes": "land_holding_acres maps to land_size_acres."},
    "ST28-C13": {"m": "has completed a certified business management workshop", "q": ["certified"]},
    "ST28-C14": {"m": "attendance percentage during the pre-sanction orientation", "n": "procedural",
                 "notes": "Future obligation during the orientation (see disputes - judgement)."},
    "ST28-C15": {"n": "procedural", "notes": "Commitment / undertaking."},
    "ST28-C16": {"m": "has access to an assured irrigation source (borewell, canal or farm pond)"},
    "ST28-C17": {"notes": "Non-mandatory preference; omitted from logic."},
    "ST28-C18": {"m": "the applicant's FPO membership has been active for at least 6 months before application", "q": ["at least 6 months prior to application"],
                 "notes": "Only meaningful for the FPO route of C10 (non-vocabulary trigger); the original encodes it unconditionally."},
    "ST28-C19": {"m": "has been convicted of any financial fraud"},
    "ST28-C20": {"notes": "is_govt_employee maps to is_government_employee; covers central, state and PSU."},
    "ST28-C23": {"m": "has availed capital subsidy under RKVY in the last 5 years", "q": ["look-back: last 5 years"]},
    "ST28-C24": {"q": ["valid"]},
    "ST29-C02": {"q": ["domicile", "stated in the description"]},
    "ST29-C03": {"notes": "Item 17 raises the upper limit to 35 for persons with benchmark disability (>= 40%); no condition in the original (see disputes)."},
    "ST29-C05": {"notes": "ITI is not a vocabulary education level (see disputes)."},
    "ST29-C06": {"m": "aggregate percentage of marks", "notes": "exam_percentage exists in the vocabulary (see disputes)."},
    "ST29-C07": {"q": ["full-time regular degree course"], "notes": "is_student is broader than 'full-time regular degree course' (see disputes)."},
    "ST29-C08": {"m": "has completed a foundational safety orientation module"},
    "ST29-C09": {"m": "is willing to relocate to an approved industrial cluster", "n": "procedural"},
    "ST29-C12": {"m": "has a personal bank account linked with Aadhaar", "q": ["personal account", "linked with Aadhaar"]},
    "ST29-C13": {"m": "is registered on the National Apprenticeship Portal"},
    "ST29-C14": {"m": "has earlier undergone an apprenticeship under the Apprentices Act"},
    "ST29-C15": {"m": "months of prior formal full-time work experience", "q": ["formal", "full-time"]},
    "ST29-C16": {"m": "has passed the medical fitness test prescribed by the host industry", "n": "procedural"},
    "ST29-C17": {"m": "monthly shop-floor attendance percentage", "n": "procedural", "notes": "Post-selection obligation."},
    "ST29-C18": {"m": "has a valid police verification certificate", "q": ["valid"]},
    "ST29-C19": {"m": "is a family member of a director in the host establishment"},
    "ST30-C05": {"m": "has been an active member of a registered SHG for at least 1 year", "q": ["active", "registered SHG", "at least 1 year"]},
    "ST30-C06": {"m": "has completed a recognised craft or enterprise training course", "q": ["recognised"]},
    "ST30-C07": {"m": "holds a valid Artisan Identity Card", "q": ["valid"]},
    "ST30-C08": {"q": ["valid"]},
    "ST30-C09": {"m": "holds a valid income certificate issued within the last 6 months", "q": ["issued within the last 6 months", "valid"]},
    "ST30-C10": {"m": "has an Aadhaar-linked savings bank account", "q": ["savings account", "linked with Aadhaar"]},
    "ST30-C11": {"n": "procedural"},
    "ST30-C12": {"s": "other", "notes": "Location of the enterprise, not the applicant's residence (see disputes)."},
    "ST30-C13": {"n": "procedural", "notes": "Commitment / undertaking."},
    "ST30-C16": {"m": "attends the 7-day financial literacy bootcamp", "n": "procedural", "notes": "Future obligation (see disputes - judgement)."},
    "ST30-C17": {"m": "holds a valid Udyam Registration", "q": ["valid"]},
    "ST30-C19": {"m": "has received a central craft toolkit grant in the last 3 years", "q": ["look-back: last 3 years"]},
    "ST30-C20": {"m": "has a recommendation from the local panchayat", "n": "procedural", "notes": "Should be a fallback/procedural condition (see disputes)."},
    "ST30-C21": {"m": "is an existing beneficiary of a Stand-Up India loan above Rs 10 lakh", "q": ["loan above Rs 10 lakh"]},
}

FAIL_ENUM = {"state": "Kerala", "gender": "male", "employment_status": "full_time", "occupation": "private_employee",
             "residence_type": "urban", "ration_card_type": "apl", "education_level": "secondary", "marital_status": "married",
             "social_category": "general"}

DISPUTES = [
    {"condition_id": "ST04-C04", "severity": "major", "original": {"expected_attribute": "marital_status", "expected_operator": "eq", "expected_value": "single"},
     "proposed": {"expected_attribute": "marital_status", "expected_operator": "eq", "expected_value": "never_married"},
     "why": "'single' is not a vocabulary option; 'must be unmarried' is the option never_married ('Single (unmarried)')."},
    {"condition_id": "ST17-C04", "severity": "major", "original": {"expected_attribute": None, "dynamic_attribute_required": True, "expected_operator": "gte", "expected_value": 60},
     "proposed": {"expected_attribute": "exam_percentage", "dynamic_attribute_required": False, "expected_operator": "gte", "expected_value": 60},
     "why": "The vocabulary has exam_percentage ('Marks in last qualifying exam'), which exactly captures 'marks in the previous qualifying examination'."},
    {"condition_id": "ST29-C06", "severity": "major", "original": {"expected_attribute": None, "dynamic_attribute_required": True, "expected_operator": "gte", "expected_value": 60},
     "proposed": {"expected_attribute": "exam_percentage", "dynamic_attribute_required": False, "expected_operator": "gte", "expected_value": 60},
     "why": "Aggregate marks in the qualifying (ITI/Diploma/degree) examination are exam_percentage."},
    {"condition_id": "ST20-C02", "severity": "major", "original": {"expected_attribute": None, "dynamic_attribute_required": True, "expected_operator": "lte", "expected_value": 2},
     "proposed": {"expected_attribute": "land_size_acres", "dynamic_attribute_required": False, "expected_operator": "lte", "expected_value": 4.94},
     "why": "Land size has a vocabulary id in acres; 2 hectares x 2.47105 = 4.94 acres. Keeping a hectare-valued dynamic fact duplicates land_size_acres."},
    {"condition_id": "ST26-C03", "severity": "major", "original": {"expected_attribute": None, "dynamic_attribute_required": True, "expected_operator": "lte", "expected_value": 2},
     "proposed": {"expected_attribute": "land_size_acres", "dynamic_attribute_required": False, "expected_operator": "lte", "expected_value": 4.94},
     "why": "Same as ST20-C02 (2 ha = 4.94 acres)."},
    {"condition_id": "ST21-C01", "severity": "major", "original": {"expected_attribute": None, "dynamic_attribute_required": True, "category": "A"},
     "proposed": {"expected_attribute": "is_daily_wage_worker", "dynamic_attribute_required": False, "expected_operator": "is_true", "expected_value": True},
     "why": "The vocabulary attribute is_daily_wage_worker is labelled 'Daily wage / unorganised worker'; the original is also internally inconsistent (category A but dynamic)."},
    {"condition_id": "ST18-C01", "severity": "major", "original": {"expected_value": ["widowed", "divorced"]},
     "proposed": {"expected_value": ["widowed", "divorced", "separated"]},
     "why": "The text says 'a widow OR a divorced/separated single woman'; 'separated' is a distinct vocabulary option and is omitted."},
    {"condition_id": "ST23-C01", "severity": "minor", "original": {"expected_operator": "eq", "expected_value": "graduate"},
     "proposed": {"expected_operator": "in", "expected_value": ["graduate", "postgraduate", "doctorate"]},
     "why": "'Must be a graduate' is satisfied by postgraduates/doctorates; eq graduate wrongly rejects them (the original itself uses gte for ST28-C07)."},
    {"condition_id": "ST28-C05", "severity": "major", "original": {"expected_value": [21, 45], "applies_when": None},
     "proposed": {"note": "C05 should apply only to non-SC/ST applicants (applies_when social_category not in [sc, st]) and a further condition 'age between 21 and 50, applies_when social_category in [sc, st]' is needed."},
     "why": "Footnote 2: 'For SC/ST applicants, the upper age limit is relaxed to 50 years' - an SC applicant aged 48 is eligible but fails the original encoding."},
    {"condition_id": "ST29-C03", "severity": "major", "original": {"expected_value": [18, 30], "applies_when": None},
     "proposed": {"note": "Add 'age between 18 and 35, applies_when disability_percentage gte 40' and make C03 apply otherwise."},
     "why": "Item 17: 'For persons with benchmark disability (>= 40%), upper age limit is 35 years' - no condition captures it."},
    {"condition_id": "ST30-C20", "severity": "major", "original": {"dynamic_attribute_required": True, "fallback_appropriate": False, "expected_operator": "is_true"},
     "proposed": {"dynamic_attribute_required": False, "fallback_appropriate": True, "expected_operator": None, "expected_value": None},
     "why": "A panchayat recommendation is a procedural/discretionary condition (like ST30-C11 BDO approval, which the original treats as F/fallback); it must not become a reusable profile fact."},
    {"condition_id": "ST18-C02", "severity": "minor", "original": {"expected_attribute": "num_children", "expected_operator": "gte", "expected_value": 1},
     "proposed": {"expected_attribute": None, "dynamic_attribute_required": True, "dynamic_meaning": "number of dependent children below 18 years", "expected_operator": "gte", "expected_value": 1},
     "why": "num_children counts all children; a mother whose only children are adults would wrongly pass."},
    {"condition_id": "ST30-C12", "severity": "minor", "original": {"expected_attribute": "residence_type", "expected_value": ["rural", "semi_urban"]},
     "proposed": {"expected_attribute": None, "dynamic_attribute_required": True, "dynamic_meaning": "the applicant's enterprise operates in a rural or semi-urban area", "expected_operator": "is_true"},
     "why": "The text is about where the enterprise operates, not where the applicant lives."},
    {"condition_id": "ST04-C01", "severity": "minor", "original": {"expected_attribute": "education_level", "expected_value": "postgraduate"},
     "proposed": {"note": "education_level eq postgraduate AND education_status eq pursuing (currently enrolled)"},
     "why": "'Currently enrolled in a Postgraduate course' is a current-enrolment fact; education_level alone cannot distinguish a PG student from a PG degree holder."},
    {"condition_id": "ST29-C07", "severity": "minor", "original": {"expected_attribute": "is_student", "expected_operator": "is_false"},
     "proposed": {"expected_attribute": None, "dynamic_attribute_required": True, "dynamic_meaning": "is currently enrolled in a full-time regular degree course", "expected_operator": "is_false"},
     "why": "is_student is broader: part-time, distance or non-degree students are wrongly excluded."},
    {"condition_id": "ST29-C05", "severity": "minor", "original": {"expected_value": ["diploma", "graduate"]},
     "proposed": {"note": "dynamic 'holds an ITI certificate, a Diploma or an Engineering degree', or add postgraduate to the list"},
     "why": "ITI holders have no vocabulary level and engineering postgraduates are excluded by the original list."},
    {"condition_id": "ST16-C01", "severity": "minor", "original": {"source_text": "applicant"},
     "proposed": {"source_text": "Either the applicant OR the applicant's spouse must be a registered farmer"},
     "why": "The one-word span cannot locate the clause; graders matching by source span will mis-align."},
    {"condition_id": "ST28-C14", "severity": "judgement", "original": {"fallback_appropriate": False},
     "proposed": {"fallback_appropriate": True}, "why": "Attendance during a future orientation is a post-application obligation, not a profile fact."},
    {"condition_id": "ST29-C16", "severity": "judgement", "original": {"fallback_appropriate": False},
     "proposed": {"fallback_appropriate": True}, "why": "Passing a test prescribed by the host industry is a selection-stage procedure."},
    {"condition_id": "ST29-C17", "severity": "judgement", "original": {"fallback_appropriate": False},
     "proposed": {"fallback_appropriate": True}, "why": "Maintaining 85% attendance is a post-selection obligation."},
    {"condition_id": "ST30-C16", "severity": "judgement", "original": {"fallback_appropriate": False},
     "proposed": {"fallback_appropriate": True}, "why": "Attending a bootcamp is a future obligation (procedural)."},
]


def _test_values(c):
    op, v, attr = c["expected_operator"], c["expected_value"], c["expected_attribute"]
    if c["fallback_appropriate"] or op is None:
        return {"pass": True, "fail": False}
    if op == "is_true":
        return {"pass": True, "fail": False}
    if op == "is_false":
        return {"pass": False, "fail": True}
    if op == "eq":
        fail = FAIL_ENUM.get(attr, "other")
        if fail == v:
            fail = "Maharashtra" if attr == "state" else "other"
        return {"pass": v, "fail": fail}
    if op == "in":
        fail = FAIL_ENUM.get(attr, "other")
        if fail in v:
            fail = "other"
        return {"pass": v[0], "fail": fail}
    if op == "between":
        lo, hi = v
        step = 1 if isinstance(hi, int) else 0.5
        return {"pass": hi, "fail": hi + step}
    if op == "gte" and isinstance(v, str):
        return {"pass": "higher_secondary", "fail": "upper_primary"}
    step = 1
    if op == "gte":
        return {"pass": v, "fail": v - step}
    if op == "gt":
        return {"pass": v + step, "fail": v}
    if op == "lte":
        return {"pass": v, "fail": v + step}
    if op == "lt":
        return {"pass": v - step, "fail": v}
    raise ValueError(f"unhandled operator {op} for {c['condition_id']}")


def build():
    orig, src = load_original()
    out = {}
    for s in orig["schemes"]:
        code = s["scheme_code"]
        conds = s["ground_truth"]
        ids = [c["condition_id"] for c in conds]
        mandatory = [c["condition_id"] for c in conds if c["mandatory"]]
        if code in LOGIC:
            def resolve(node):
                if isinstance(node, int):
                    return f"{code}-C{node:02d}"
                return {"op": node["op"], "items": [resolve(i) for i in node["items"]]}
            logic = resolve(LOGIC[code])
        else:
            logic = {"op": "all", "items": mandatory}
        sc = {"logic": logic, "logic_omitted": [i for i in ids if i not in mandatory], "conditions": {}}
        for c in conds:
            cid = c["condition_id"]
            sup = SUP.get(cid, {})
            dynamic_like = c["dynamic_attribute_required"] or (c["expected_attribute"] in ATTRIBUTE_MAP
                                                                and ATTRIBUTE_MAP[c["expected_attribute"]]["vocab_id"] is None)
            if dynamic_like and "m" not in sup:
                raise ValueError(f"dynamic meaning missing for {cid}")
            nature = sup.get("n") or ("subjective" if c["fallback_appropriate"] else "objective")
            sc["conditions"][cid] = {
                "nature": nature,
                "subject": sup.get("s", "applicant"),
                "dynamic_meaning": sup.get("m") if dynamic_like else None,
                "qualifiers": sup.get("q", []),
                "applies_when": sup.get("aw"),
                "test_values": _test_values(c),
                "notes": sup.get("notes", ""),
            }
        out[code] = sc
    return {
        "meta": {
            "description": "Supplement to the original 30-scheme / 169-condition benchmark. No original expected value is changed; see disputes.",
            "original_source": src.replace(str(os.path.dirname(os.path.dirname(os.path.dirname(HERE)))), "").lstrip("\\/"),
            "conventions": "Same conventions as EXTENDED_GROUND_TRUTH.json meta.conventions. test_values use the ORIGINAL attribute/value/unit (e.g. hectares for ST20-C02 and ST26-C03).",
        },
        "attribute_map": ATTRIBUTE_MAP,
        "value_map": VALUE_MAP,
        "schemes": out,
        "disputes": DISPUTES,
    }


if __name__ == "__main__":
    data = build()
    path = os.path.join(HERE, "ORIGINAL_GT_SUPPLEMENT.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    n = sum(len(s["conditions"]) for s in data["schemes"].values())
    print(f"wrote {path}: {len(data['schemes'])} schemes, {n} conditions, {len(data['disputes'])} disputes")
