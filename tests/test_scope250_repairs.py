"""Regression tests for the scope250 semantic repairs.

These assert *engine behaviour* (MET / NOT_MET / UNKNOWN), not merely the presence of an
attribute name in a JSON file. They cover every confirmed reference defect plus the
systemic classes repaired by scripts/scope250/repairs.py.
"""
from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ymcore import attributes as A  # noqa: E402
from ymcore import logic as L  # noqa: E402
from ymcore.pipeline import Entry, evaluate_entry  # noqa: E402
from ymcore.store import Fact, Snapshot  # noqa: E402

OUT = ROOT / "data" / "scope250"

try:
    RULES = json.loads((OUT / "rules_250.json").read_text(encoding="utf-8"))["schemes"]
except FileNotFoundError:  # pragma: no cover
    pytest.skip("scope250 artifacts not generated", allow_module_level=True)

SCHEMES = {s["scheme_id"]: s for s in RULES}

# Load dynamic attribute definitions so the engine resolves every referenced attribute.
_con = sqlite3.connect(f"file:{ROOT / 'instance' / 'yojanamitra.db'}?mode=ro", uri=True)
_cols = [d[1] for d in _con.execute("PRAGMA table_info(ym_attribute_definition)")]
_DYN_ROWS = [dict(zip(_cols, r)) for r in _con.execute("select * from ym_attribute_definition")]
_con.close()
A.REGISTRY.load_dynamic(_DYN_ROWS)


@pytest.fixture(autouse=True)
def _reload_dynamic_registry():
    """Other test modules reset the process-wide registry; reload it for every test here."""
    A.REGISTRY.load_dynamic(_DYN_ROWS)
    yield


def req(sid, rid):
    return SCHEMES[sid]["requirements"][rid]


def _lookup(facts):
    return lambda aid: (facts.get(aid), aid in facts)


def req_status(sid, rid, facts):
    return L.evaluate_requirement(req(sid, rid), _lookup(facts)).status


def tree_status(sid, facts):
    statuses = {rid: L.evaluate_requirement(rq, _lookup(facts)).status
                for rid, rq in SCHEMES[sid]["requirements"].items()}
    return L.evaluate_tree(SCHEMES[sid]["logic"], statuses)


def _match_engine_status_271(gender, age):
    scheme = SCHEMES[271]
    facts = {
        "age": age,
        "is_industrial_worker": True,
        "state": "gujarat",
        "x_lwf_paid_regularly_last_year": True,
    }
    if gender is not None:
        facts["gender"] = gender
    snap = Snapshot(9001, {aid: Fact(aid, value, "explicit") for aid, value in facts.items()}, [], 0)
    effective = {"complete": True, "reviewed": True, "requirements": scheme["requirements"],
                 "logic": scheme["logic"], "structured_logic": None, "documents": []}
    entry = Entry(271, scheme["scheme_name"], "", "", "", "", set(),
                  {"requirements": scheme["requirements"], "logic": scheme["logic"]},
                  "scope250-test", None, effective)
    return evaluate_entry(entry, snap)


# --------------------------------------------------------------------------- #
# A. Confirmed attribute-mapping defects
# --------------------------------------------------------------------------- #
def test_pmkvy_prior_certification_not_tagore():
    r5 = req(11, "R5")
    assert r5["attribute"] == "x_previously_completed_pmkvy_same_job_role"
    assert r5["attribute"] != "x_has_previously_received_tagore_fellowship"
    assert req_status(11, "R5", {"x_previously_completed_pmkvy_same_job_role": True}) == L.NOT_MET
    assert req_status(11, "R5", {"x_previously_completed_pmkvy_same_job_role": False}) == L.MET


def test_pmkvy_skill_india_digital_not_madhukranti():
    r6 = req(11, "R6")
    assert r6["attribute"] == "x_registered_on_skill_india_digital"
    assert r6["attribute"] != "x_registered_on_madhukranti_portal"
    assert req_status(11, "R6", {"x_registered_on_skill_india_digital": True}) == L.MET
    assert req_status(11, "R6", {"x_registered_on_skill_india_digital": False}) == L.NOT_MET


def test_nmms_qualification_not_nikshay():
    r5 = req(18, "R5")
    assert r5["attribute"] == "x_qualified_nmms_state_exam"
    assert r5["attribute"] != "x_registered_on_nikshay_portal"
    assert req_status(18, "R5", {"x_qualified_nmms_state_exam": True}) == L.MET
    assert req_status(18, "R5", {}) == L.UNKNOWN


def test_nmms_residential_school_exclusion():
    r8 = req(18, "R8")
    assert r8["attribute"] == "x_studies_in_qualifying_free_residential_school"
    assert r8["negate"] is True
    assert req_status(18, "R8", {"x_studies_in_qualifying_free_residential_school": True}) == L.NOT_MET
    assert req_status(18, "R8", {"x_studies_in_qualifying_free_residential_school": False}) == L.MET


def test_nmms_kv_jnv_exclusion_does_not_reject_all_government_schools():
    r7 = req(18, "R7")
    assert r7["attribute"] == "x_enrolled_in_kendriya_or_navodaya_vidyalaya"
    # a government-school student who is not in KV/JNV must pass the exclusion
    assert req_status(18, "R7", {"institution_type": "government",
                                 "x_enrolled_in_kendriya_or_navodaya_vidyalaya": False}) == L.MET
    assert req_status(18, "R7", {"x_enrolled_in_kendriya_or_navodaya_vidyalaya": True}) == L.NOT_MET


# --------------------------------------------------------------------------- #
# B. Age-relaxation pathways
# --------------------------------------------------------------------------- #
def _icmr_facts(**kw):
    f = {"is_citizen": True, "education_level": "doctorate", "x_years_since_phd_awarded": 2,
         "x_proposed_research_continues_phd_work": True, "x_application_sponsored_by_institution": True,
         "x_pdf_guide_scientist_c_or_above": True,
         "x_age_relaxation_5y_applicable": False, "x_deserving_age_relaxation_candidate": False}
    f.update(kw)
    return f


@pytest.mark.parametrize("age,extra,expected", [
    (32, {}, L.MET),                                  # base limit
    (33, {}, L.NOT_MET),                              # above base, no relaxation
    (36, {"x_age_relaxation_5y_applicable": True}, L.MET),   # 5-year relaxation
    (38, {"x_age_relaxation_5y_applicable": True}, L.NOT_MET),  # exceeds relaxed limit
    (34, {"x_deserving_age_relaxation_candidate": True}, L.MET),  # 3-year relaxation
    (36, {"x_deserving_age_relaxation_candidate": True}, L.NOT_MET),  # exceeds 3-year limit
])
def test_icmr_age_relaxation(age, extra, expected):
    assert tree_status(185, _icmr_facts(age=age, **extra)) == expected


def test_icmr_relaxations_are_not_additive():
    # 5-year and 3-year relaxations do not combine to 8 years
    facts = _icmr_facts(age=38, x_age_relaxation_5y_applicable=True,
                        x_deserving_age_relaxation_candidate=True)
    assert tree_status(185, facts) == L.NOT_MET


def _kerala_facts(**kw):
    f = {"is_citizen": True, "x_is_working_abroad": True,
         "x_holds_phd_md_or_equivalent_degree": True, "x_years_postdoc_experience_abroad": 4,
         "x_has_proven_research_track_record": True, "x_institution_in_kerala": True,
         "x_age_relaxation_5y_scstph": False, "social_category": "general"}
    f.update(kw)
    return f


@pytest.mark.parametrize("age,extra,expected", [
    (44, {}, L.MET),
    (45, {}, L.NOT_MET),                                  # strictly below 45
    (46, {"social_category": "obc"}, L.MET),              # OBC +3
    (48, {"social_category": "obc"}, L.NOT_MET),
    (49, {"x_age_relaxation_5y_scstph": True, "social_category": "sc"}, L.MET),  # SC +5
    (50, {"x_age_relaxation_5y_scstph": True, "social_category": "sc"}, L.NOT_MET),
    (46, {}, L.NOT_MET),                                  # general candidate, no relaxation
])
def test_kerala_age_relaxation(age, extra, expected):
    assert tree_status(200, _kerala_facts(age=age, **extra)) == expected


def test_nmms_sc_st_marks_relaxation():
    base = {"x_studying_in_class_i_to_viii": True, "institution_type": "government",
            "annual_family_income": 200000, "x_qualified_nmms_state_exam": True,
            "x_enrolled_in_kendriya_or_navodaya_vidyalaya": False,
            "x_studies_in_qualifying_free_residential_school": False}
    assert tree_status(18, {**base, "exam_percentage": 52, "social_category": "sc"}) == L.MET
    assert tree_status(18, {**base, "exam_percentage": 52, "social_category": "general"}) == L.NOT_MET
    assert tree_status(18, {**base, "exam_percentage": 56, "social_category": "general"}) == L.MET


# --------------------------------------------------------------------------- #
# C. Threshold and evidence association defects
# --------------------------------------------------------------------------- #
def test_pratyasha_uses_monthly_total_pay():
    for rid, val in (("R2", 18000), ("R3", 15000), ("R4", 8840)):
        rq = req(92, rid)
        assert rq["attribute"] == "x_monthly_total_pay"
        assert rq["operator"] == "gte"
        assert float(rq["value"]) == val
    assert req_status(92, "R3", {"x_monthly_total_pay": 15000}) == L.MET
    assert req_status(92, "R3", {"x_monthly_total_pay": 14999}) == L.NOT_MET


def test_pratyasha_evidence_matches_category_threshold():
    assert "15,000" in req(92, "R3")["evidence"]
    assert "8,840" in req(92, "R4")["evidence"]


def test_goa_category_threshold_evidence_and_condition():
    r3 = req(199, "R3")
    assert float(r3["value"]) == 450000
    assert "4,50,000" in r3["evidence"] and "1,80,000" not in r3["evidence"]
    assert r3["applies_when"]["attribute"] == "social_category"
    assert req_status(199, "R3", {"annual_family_income": 400000, "social_category": "sc"}) == L.MET


def test_agriculture_sc_st_threshold_evidence():
    r4 = req(231, "R4")
    assert float(r4["value"]) == 45
    assert "45%" in r4["evidence"]
    assert req_status(231, "R4", {"exam_percentage": 46, "social_category": "sc"}) == L.MET
    assert req_status(231, "R4", {"exam_percentage": 44, "social_category": "sc"}) == L.NOT_MET
    # category-conditioned: general applicants are not judged by the SC/ST 45% branch
    assert req_status(231, "R4", {"exam_percentage": 46, "social_category": "general"}) == L.NA


def test_kosambi_postgraduate_operator_is_inclusive():
    r1 = req(193, "R1")
    assert r1["operator"] == "gte"
    # a PhD holder must satisfy the post-graduation condition
    assert req_status(193, "R1", {"education_level": "doctorate"}) == L.MET
    assert req_status(193, "R1", {"education_level": "postgraduate"}) == L.MET
    assert req_status(193, "R1", {"education_level": "graduate"}) == L.NOT_MET


# --------------------------------------------------------------------------- #
# D. Polarities, evidence moves and alternative pathways
# --------------------------------------------------------------------------- #
def test_biocare_polarity_and_qualification_pathway():
    assert req(97, "R3")["kind"] == "exclusion" and req(97, "R3")["negate"] is True
    assert req(97, "R4")["kind"] == "inclusion"
    assert req(97, "R8")["kind"] == "inclusion"
    assert req_status(97, "R3", {"x_is_in_regular_or_permanent_employment": True}) == L.NOT_MET
    assert req_status(97, "R8", {"x_completed_mtech_biotechnology_or_mpharma_equivalent": True}) == L.MET


def test_biocare_area_list_is_single_any_of_fact():
    assert "V_AREAS" in SCHEMES[97]["requirements"]
    assert "V1" not in SCHEMES[97]["requirements"]
    assert "U1" not in SCHEMES[97]["requirements"]
    assert req_status(97, "V_AREAS", {"x_research_area_within_eligible_areas": True}) == L.MET


def test_nfsm_allocation_earmarks_not_eligibility():
    s = SCHEMES[192]
    assert set(s["requirements"]) == {"R1", "R2"}
    assert {"R3", "R4", "R5"} <= set(s["post_enrolment_or_procedural"])
    assert L.tree_requirement_ids(s["logic"]) == ["R1", "R2"]


def test_kanyashree_income_relaxation_and_age_pathways():
    base = {"state": "west_bengal", "x_enrolled_and_regularly_attending_an_educational_institution": True,
            "marital_status": "never_married", "has_bank_account": True,
            "x_institution_registered_in_west_bengal_and_government_recognized": True,
            "x_studying_in_eligible_institution_type": True,
            "x_sports_institute_student_eligible_only_for_one_time_grant": True}
    # income above limit but relaxation applies -> MET
    f = {**base, "annual_family_income": 200000, "age": 15,
         "x_kanyashree_income_relaxation_eligible": True}
    assert tree_status(130, f) == L.MET
    # income above limit, no relaxation -> NOT_MET
    f2 = {**base, "annual_family_income": 200000, "age": 15,
          "x_kanyashree_income_relaxation_eligible": False}
    assert tree_status(130, f2) == L.NOT_MET
    # K1 (13-18) and K2 (18-19) are alternatives, not simultaneous requirements
    f3 = {**base, "annual_family_income": 100000, "age": 15,
          "x_kanyashree_income_relaxation_eligible": False}
    assert tree_status(130, f3) == L.MET


def test_kosambi_category_and_fellowship_attributes():
    assert req(193, "R6")["attribute"] == "x_holds_other_department_fellowship_within_10y"
    assert req(193, "R5")["attribute"] == "x_received_same_category_fellowship_before"
    assert req_status(193, "R6", {"x_holds_other_department_fellowship_within_10y": True}) == L.NOT_MET


def test_pmkvy_non_mandatory_removed_and_logic_train_fair():
    # every mandatory requirement is referenced by the tree
    for sid in (11, 18, 92, 97, 122, 130, 150, 185, 193, 199, 200, 217, 222, 231, 249, 261):
        ids = set(L.tree_requirement_ids(SCHEMES[sid]["logic"]))
        for rid, rq in SCHEMES[sid]["requirements"].items():
            if rq["mandatory"]:
                assert rid in ids, (sid, rid, "mandatory requirement missing from tree")


def test_icmr_age_relaxations_are_in_tree_and_conditional():
    ids = set(L.tree_requirement_ids(SCHEMES[185]["logic"]))
    assert {"R4", "R5", "R6"} <= ids
    assert req(185, "R5")["applies_when"]["attribute"] == "x_age_relaxation_5y_applicable"
    assert req(185, "R6")["applies_when"]["attribute"] == "x_deserving_age_relaxation_candidate"


def test_kerala_relaxations_in_tree_and_conditional():
    ids = set(L.tree_requirement_ids(SCHEMES[200]["logic"]))
    assert {"R3", "R4", "R5"} <= ids
    assert req(200, "R4")["applies_when"]["attribute"] == "social_category"
    assert req(200, "R5")["applies_when"]["attribute"] == "x_age_relaxation_5y_scstph"


def test_icmr_degree_recency_three_years():
    r3 = req(185, "R3")
    assert r3["attribute"] == "x_years_since_phd_awarded"
    assert float(r3["value"]) == 3
    assert req_status(185, "R3", {"x_years_since_phd_awarded": 3}) == L.MET
    assert req_status(185, "R3", {"x_years_since_phd_awarded": 4}) == L.NOT_MET


def test_apy_nri_and_madilu_commercial_exclusions_present():
    assert req(4, "R_NRI")["attribute"] == "x_is_non_resident_indian"
    assert req(4, "R_NRI")["negate"] is True
    assert req_status(4, "R_NRI", {"x_is_non_resident_indian": True}) == L.NOT_MET
    assert req(101, "R_COMMERCIAL")["attribute"] == "x_is_large_scale_commercial_enterprise"
    assert req_status(101, "R_COMMERCIAL", {"x_is_large_scale_commercial_enterprise": True}) == L.NOT_MET


def test_goa_state_income_alternative():
    base = {"x_born_in_goa_or_domiciled_in_goa_for_at_least_15_years": True,
            "x_receiving_other_scholarship": False,
            "x_undergoing_training_at_nda_khadakwasla_pune": True}
    # SC household with 4 lakh income qualifies via R3
    assert tree_status(199, {**base, "annual_family_income": 400000,
                             "social_category": "sc"}) == L.MET
    # general household with 4 lakh income does not
    assert tree_status(199, {**base, "annual_family_income": 400000,
                             "social_category": "general"}) == L.NOT_MET
    # general household within the 1.8 lakh limit qualifies
    assert tree_status(199, {**base, "annual_family_income": 150000,
                             "social_category": "general"}) == L.MET


def test_cbocwwb_six_month_membership():
    r2 = req(261, "R2")
    assert r2["attribute"] == "x_months_since_bocw_membership"
    assert req_status(261, "R2", {"x_months_since_bocw_membership": 6}) == L.MET
    assert req_status(261, "R2", {"x_months_since_bocw_membership": 5}) == L.NOT_MET


def test_kosambi_postdoctoral_evidence_points_to_phd_sentence():
    r4 = req(193, "R4")
    assert "completed a PhD" in r4["evidence"]
    assert "post-doctoral category" in r4["evidence"]
    assert "junior category" not in r4["evidence"]
    # the traceability group that carries R4 must quote the PhD/post-doctoral sentence
    groups = [st for st in SCHEMES[193]["traceability"]["statements"]
              for r in st["rules"] if r["rule_id"] == "R4"]
    assert len(groups) == 1
    assert "PhD" in groups[0]["source_text"]
    assert "post-doctoral" in groups[0]["source_text"]
    assert "junior category" not in groups[0]["source_text"]
    # engine behaviour of the post-doctoral qualification
    assert req_status(193, "R4", {"education_level": "doctorate"}) == L.MET
    assert req_status(193, "R4", {"education_level": "postgraduate"}) == L.NOT_MET


def test_kosambi_senior_evidence_points_to_senior_sentence():
    assert "senior category" in req(193, "R3")["evidence"]


def test_kosambi_senior_and_postdoctoral_pathways():
    base = {"education_level": "postgraduate", "x_received_same_category_fellowship_before": False,
            "x_holds_other_department_fellowship_within_10y": False}
    assert tree_status(193, {**base, "age": 30}) == L.MET       # junior
    assert tree_status(193, {**base, "age": 40}) == L.MET       # senior
    assert tree_status(193, {**base, "age": 40,
                             "education_level": "doctorate"}) == L.MET  # post-doctoral


def test_engine_unknown_propagates_for_new_attributes():
    # missing answers are UNKNOWN, never silently passed
    assert req_status(11, "R5", {}) == L.UNKNOWN
    assert req_status(92, "R2", {}) == L.UNKNOWN
    assert req_status(185, "R5", {"age": 36}) == L.UNKNOWN


def test_new_attributes_registered_and_typed():
    expected = {
        "x_previously_completed_pmkvy_same_job_role": A.BOOL,
        "x_registered_on_skill_india_digital": A.BOOL,
        "x_qualified_nmms_state_exam": A.BOOL,
        "x_monthly_total_pay": A.INT,
        "x_years_since_phd_awarded": A.FLOAT,
        "x_years_postdoc_experience_abroad": A.FLOAT,
        "x_months_since_bocw_membership": A.INT,
    }
    for aid, dtype in expected.items():
        attr = A.REGISTRY.get(aid)
        assert attr is not None, aid
        assert attr.type == dtype, (aid, attr.type, dtype)


@pytest.mark.parametrize("gender,age,expected", [
    ("male", 40, "ineligible"),
    ("male", 45, "ineligible"),
    ("male", 46, "eligible"),
    ("female", 35, "ineligible"),
    ("female", 36, "eligible"),
    (None, 40, "possible"),
    (None, 50, "possible"),
])
def test_gender_conditioned_age_rules_use_full_matching_engine(gender, age, expected):
    scheme = SCHEMES[271]
    assert scheme["requirements"]["R1"]["applies_when"]["value"] == "male"
    assert scheme["requirements"]["R2"]["applies_when"]["value"] == "female"
    result = _match_engine_status_271(gender, age)
    assert result["status"] == expected
    if gender is None:
        assert result["reason_code"] == "information_needed"
        assert {item["attribute"] for item in result["unresolved"]} == {"gender"}
