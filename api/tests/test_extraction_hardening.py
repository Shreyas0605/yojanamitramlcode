"""Regression tests for the verification/relaxation accuracy fixes."""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ymcore import extraction as EX  # noqa: E402
from ymcore import segment as SEG  # noqa: E402
from ymcore import attributes as A  # noqa: E402
import pytest  # noqa: E402

_con = sqlite3.connect(f"file:{ROOT / 'instance' / 'yojanamitra.db'}?mode=ro", uri=True)
_cols = [d[1] for d in _con.execute("PRAGMA table_info(ym_attribute_definition)")]
_DYN_ROWS = [dict(zip(_cols, r)) for r in _con.execute("select * from ym_attribute_definition")]
_con.close()
A.REGISTRY.load_dynamic(_DYN_ROWS)


@pytest.fixture(autouse=True)
def _reload_registry():
    A.REGISTRY.load_dynamic(_DYN_ROWS)
    yield


def _cond(**kw):
    base = {"id": "C1", "field": "category", "operator": "eq", "value": '"SC"',
            "condition_type": "hard", "confidence": 0.9, "source_fragment": "title_inference",
            "source": "test", "is_ambiguous": False, "notes": None}
    base.update(kw)
    return SimpleNamespace(**base)


def _rv(verdict="incorrect", evidence="No social category condition appears in the scheme text."):
    return SimpleNamespace(verdict=verdict, evidence=evidence, condition_id="C1", note="")


def test_unsupported_title_inference_is_removed():
    corpus = EX.Corpus(["The applicant must be a resident of Gujarat."])
    accepted, why = EX._review_removes_condition(_rv(), _cond(), corpus)
    assert accepted is True and why == "unsupported_source"


def test_supported_condition_survives_unrelated_verifier_quote():
    text = "The applicant should belong to the Scheduled Caste of Gujarat."
    corpus = EX.Corpus([text])
    cond = _cond(source_fragment="Scheduled Caste of Gujarat")
    accepted, why = EX._review_removes_condition(_rv(evidence="No such condition exists."), cond, corpus)
    assert accepted is False and why == "rejected"


def test_verifier_quote_requires_condition_section():
    rec = SimpleNamespace(
        id=1, name="X", target_audience="", description="",
        eligibility="The applicant must be 18 years of age or above.",
        exclusions="", benefits="Vehicles will be pre-fitted with GPS devices.",
        documents_required="", application_process="")
    sections = EX.scheme_sections(rec)
    units = SEG.segment(sections)
    by_id = {u.id: u for u in units}
    assert EX.quote_in_condition_sections("The applicant must be 18 years of age or above.",
                                          units, by_id) is True
    assert EX.quote_in_condition_sections("Vehicles will be pre-fitted with GPS devices.",
                                          units, by_id) is False


def test_relaxation_is_attached_as_alternative_pathway():
    reqs = {
        "R4": {"id": "R4", "attribute": "age", "operator": "gte", "value": 60.0,
               "mandatory": True, "kind": "inclusion", "condition_text": "at least 60 years",
               "evidence": "The artisan should not be less than 60 years of age."},
        "R5": {"id": "R5", "attribute": "__condition__", "operator": "is_true", "value": None,
               "mandatory": False, "kind": "inclusion",
               "condition_text": "Age may be relaxed for artisans with disabilities with a certificate.",
               "evidence": "Age may be relaxed in the case of artisans with disabilities."},
    }
    logic = {"op": "all", "items": ["R4"]}
    notes = {"complete": False, "incomplete_reasons": [
        "an exception clause is not attached to the condition it modifies",
        "verification disputes the logic: Logic is ALL ... exception/relaxation to the age condition"]}
    out, attached = EX._attach_exceptions(reqs, logic, notes)
    assert attached and attached[0]["target"] == "R4"
    assert reqs["R5"]["mandatory"] is True
    assert out["op"] == "all" and any(
        isinstance(x, dict) and x.get("op") == "any" and set(x["items"]) == {"R4", "R5"}
        for x in out["items"])
    # the source gives no relaxed numeric limit, so it stays review-required
    assert notes["complete"] is False
    assert any("relaxation limit is not specified" in r for r in notes["incomplete_reasons"])


def test_relaxation_not_attached_when_base_rule_is_scoped():
    reqs = {
        "R4": {"id": "R4", "attribute": "age", "operator": "gte", "value": 60.0,
               "mandatory": True, "kind": "inclusion",
               "condition_text": "female artisans at least 60 years",
               "evidence": "female artisans at least 60 years",
               "applies_when": {"attribute": "gender", "operator": "eq", "value": "female"}},
        "R5": {"id": "R5", "attribute": "__condition__", "operator": "is_true", "value": None,
               "mandatory": False, "kind": "inclusion",
               "condition_text": "Age may be relaxed for disabled artisans.",
               "evidence": "Age may be relaxed for disabled artisans."},
    }
    logic = {"op": "all", "items": ["R4"]}
    notes = {"complete": True, "incomplete_reasons": []}
    out, attached = EX._attach_exceptions(reqs, logic, notes)
    assert attached == [] and out == logic and reqs["R5"]["mandatory"] is False
    assert notes["complete"] is False


def test_plain_age_bound_is_recovered_from_verbatim():
    reqs = {
        "R3": {"id": "R3", "attribute": "__condition__", "operator": "is_true", "value": None,
               "mandatory": True, "condition_text": "Applicant must be at least 19 years old",
               "description": "at least 19 years", "evidence": "above 18 years"},
        "R4": {"id": "R4", "attribute": "__condition__", "operator": "is_true", "value": None,
               "mandatory": True, "condition_text": "Applicant must be at most 57 years old",
               "description": "at most 57 years", "evidence": "below 58 years"},
    }
    notes = {"complete": True, "incomplete_reasons": []}
    assert EX._recover_age_from_verbatim(reqs, notes) == 2
    assert reqs["R3"]["attribute"] == "age" and reqs["R3"]["operator"] == "gte" and reqs["R3"]["value"] == 19
    assert reqs["R4"]["attribute"] == "age" and reqs["R4"]["operator"] == "lte" and reqs["R4"]["value"] == 57


def test_distinct_age_bounds_are_not_copied_from_shared_evidence():
    shared = "Individuals above 18 years and below 58 years of age are eligible."
    reqs = {
        "R2": {"id": "R2", "attribute": "__condition__", "operator": "is_true", "value": None,
               "mandatory": True, "condition_text": shared,
               "description": "Individual applicant must be above 18 years of age",
               "evidence": shared},
        "R3": {"id": "R3", "attribute": "__condition__", "operator": "is_true", "value": None,
               "mandatory": True, "condition_text": shared,
               "description": "Individual applicant must be below 58 years of age",
               "evidence": shared},
    }
    notes = {"complete": True, "incomplete_reasons": []}
    assert EX._recover_age_from_verbatim(reqs, notes) == 2
    assert (reqs["R2"]["operator"], reqs["R2"]["value"]) == ("gt", 18)
    assert (reqs["R3"]["operator"], reqs["R3"]["value"]) == ("lt", 58)


def test_contrary_district_scope_is_corrected():
    rq = {"id": "R4", "attribute": "annual_income", "operator": "lte", "value": 180000,
          "mandatory": True, "kind": "inclusion",
          "condition_text": "If the applicant is in a district other than Chennai, income <= 15000 per month",
          "evidence": "If the applicant is in a district other than Chennai, the income should not exceed 15000",
          "applies_when": {"attribute": "district", "operator": "eq", "value": "Chennai"}}
    notes = {"complete": True, "incomplete_reasons": []}
    assert EX._fix_contrary_scopes({"R4": rq}, notes) == 1
    assert rq["applies_when"]["operator"] == "neq"


def test_monthly_income_conversion_requires_and_records_metadata():
    reqs = {
        "R3": {"id": "R3", "attribute": "annual_income", "operator": "lte", "value": 300000,
               "mandatory": True, "kind": "inclusion",
               "evidence": "income should not exceed ₹25000/- per month"},
        "R4": {"id": "R4", "attribute": "annual_income", "operator": "lte", "value": 180000,
               "mandatory": True, "kind": "inclusion",
               "evidence": "income should not exceed ₹15000/- per month"},
    }
    notes = {"complete": True, "incomplete_reasons": []}
    assert EX._attach_unit_conversions(reqs, notes) == 2
    assert reqs["R3"]["conversion"]["factor"] == 12
    assert reqs["R3"]["conversion"]["target_value"] == 300000
    assert reqs["R4"]["conversion"]["target_value"] == 180000


def test_benefit_stay_duration_is_not_eligibility():
    reqs = {"R5": {"id": "R5", "attribute": "x_hostel_stay_duration_years", "operator": "lte",
                   "value": 3, "mandatory": True, "kind": "inclusion",
                   "condition_text": "The women can stay 3 years in the hostel.",
                   "evidence": "The women can stay 3 years in the hostel."}}
    notes = {"complete": True, "incomplete_reasons": []}
    assert EX._demote_benefit_limits(reqs, notes) == 1
    assert reqs["R5"]["mandatory"] is False and reqs["R5"]["nature"] == "procedural"


def test_target_audience_metadata_is_not_an_eligibility_question():
    reqs = {"R1": {"id": "R1", "attribute": "x_is_individual", "operator": "is_true", "value": None,
                   "mandatory": True, "kind": "inclusion",
                   "condition_text": "Individual", "evidence": '[{"value": "individual", "label": "Individual"}]'}}
    notes = {"complete": True, "incomplete_reasons": []}
    assert EX._demote_target_audience_requirements(reqs, notes) == 1
    assert reqs["R1"]["mandatory"] is False


def test_native_state_duplicate_keeps_domicile_only():
    ev = "The applicant should be a native of Rajasthan State."
    reqs = {
        "R1": {"id": "R1", "attribute": "state", "operator": "eq", "value": "rajasthan",
               "mandatory": True, "kind": "inclusion", "evidence": ev, "condition_text": ev, "source": "ai"},
        "R2": {"id": "R2", "attribute": "is_domicile_of_state", "operator": "is_true", "value": None,
               "mandatory": True, "kind": "inclusion", "evidence": ev, "condition_text": ev, "source": "ai"},
    }
    notes = {"complete": True, "incomplete_reasons": []}
    assert EX._dedupe_native_state_requirements(reqs, notes) == 1
    assert reqs["R1"]["mandatory"] is False and reqs["R2"]["mandatory"] is True


def test_unsupported_disability_scope_is_removed_from_base_age():
    reqs = {
        "R4": {"id": "R4", "attribute": "age", "operator": "gte", "value": 60,
               "mandatory": True, "kind": "inclusion",
               "condition_text": "The artisan should not be less than 60 years of age",
               "evidence": "The artisan should not be less than 60 years of age",
               "applies_when": {"attribute": "is_disabled", "operator": "is_true", "value": None}},
        "R7": {"id": "R7", "attribute": "x_is_association", "operator": "is_true", "value": None,
               "mandatory": True, "kind": "inclusion",
               "condition_text": "Any association of farmers is eligible",
               "evidence": "Any association of farmers is eligible",
               "applies_when": {"attribute": "applies_as_organisation", "operator": "is_true", "value": None}},
    }
    notes = {"complete": True, "incomplete_reasons": []}
    assert EX._prune_unsupported_scopes(reqs, notes) == 1
    assert reqs["R4"]["applies_when"] is None
    assert reqs["R7"]["applies_when"]["operator"] == "is_true"


def test_applicant_type_branches_get_non_contradictory_scopes():
    reqs = {
        "R1": {"id": "R1", "attribute": "state", "operator": "eq", "value": "meghalaya",
               "condition_text": "Individual applicant must be a resident", "description": "Individual applicant must be a resident",
               "evidence": "Individual applicant must be a resident", "mandatory": True, "kind": "inclusion"},
        "R2": {"id": "R2", "attribute": "age", "operator": "gt", "value": 18,
               "condition_text": "Individual applicant above 18 and not a defaulter at a financial institution",
               "description": "Individual applicant above 18",
               "evidence": "Individual applicant above 18 and not a defaulter at a financial institution",
               "mandatory": True, "kind": "inclusion"},
        "R7": {"id": "R7", "attribute": "x_is_association", "operator": "is_true", "value": None,
               "condition_text": "Any association of farmers is eligible", "description": "Association",
               "evidence": "Any association of farmers is eligible", "mandatory": True, "kind": "inclusion"},
    }
    logic = {"op": "any", "items": [{"op": "all", "items": ["R1", "R2"]}, {"op": "all", "items": ["R7"]}]}
    notes = {"complete": True, "incomplete_reasons": []}
    assert EX._reconcile_applicant_type_scopes(reqs, logic, notes) == 3
    assert reqs["R1"]["applies_when"]["operator"] == "is_false"
    assert reqs["R2"]["applies_when"]["operator"] == "is_false"
    assert reqs["R7"]["applies_when"]["operator"] == "is_true"


def test_scope_aware_any_is_safe_only_with_disjoint_gender_scopes():
    reqs = {
        "R4": {"id": "R4", "attribute": "age", "operator": "gt", "value": 55,
               "condition_text": "female applicant's age more than 55",
               "description": "female age", "evidence": "female applicant's age more than 55"},
        "R5": {"id": "R5", "attribute": "age", "operator": "gt", "value": 58,
               "condition_text": "male applicant's age more than 58",
               "description": "male age", "evidence": "male applicant's age more than 58"},
    }
    safe = {"op": "any", "items": ["R4", "R5"]}
    assert EX._any_groups_scope_safe(reqs, safe) is True
    unscoped = dict(reqs)
    unscoped["R4"] = {**unscoped["R4"], "condition_text": "age more than 55",
                      "description": "age more than 55", "evidence": "age more than 55"}
    assert EX._any_groups_scope_safe(unscoped, safe) is False


def test_scoped_any_verifier_false_positive_is_cleared():
    reqs = {
        "R4": {"id": "R4", "attribute": "age", "operator": "gt", "value": 55,
               "condition_text": "female applicant's age more than 55",
               "description": "female age", "evidence": "female applicant's age more than 55"},
        "R5": {"id": "R5", "attribute": "age", "operator": "gt", "value": 58,
               "condition_text": "male applicant's age more than 58",
               "description": "male age", "evidence": "male applicant's age more than 58"},
    }
    logic = {"op": "any", "items": ["R4", "R5"]}
    notes = {"complete": False, "incomplete_reasons": [
        "verification disputes the logic: Logic uses ANY of [R4, R5] but text requires both gender-specific conditions"],
        "verification": [{"logic_problem": "ANY of R4/R5 ignores gender scope"}]}
    assert EX._clear_scoped_any_false_positive(notes, reqs, logic) == 1
    assert notes["incomplete_reasons"] == []
    assert notes["complete"] is True


def test_disability_relaxation_maps_to_dedicated_attribute():
    reqs = {"R5": {"id": "R5", "attribute": "__condition__", "operator": "is_true", "value": None,
                   "mandatory": True, "kind": "inclusion",
                   "condition_text": "Age relaxation for disabled artisans with a disability certificate",
                   "evidence": "Age may be relaxed for artisans with disabilities subject to a certificate"}}
    notes = {"complete": True, "incomplete_reasons": []}
    assert EX._map_relaxation_facts(reqs, notes) == 1
    assert reqs["R5"]["attribute"] == "has_disability_certificate"
    assert reqs["R5"]["applies_when"]["attribute"] == "is_disabled"


def test_association_certificate_moves_into_association_branch():
    reqs = {
        "R4": {"id": "R4", "attribute": "age", "operator": "gt", "value": 18,
               "condition_text": "Individual applicants above 18", "description": "Individual above 18",
               "evidence": "Individual applicants above 18", "mandatory": True, "kind": "inclusion"},
        "R9": {"id": "R9", "attribute": "x_is_association", "operator": "is_true", "value": None,
               "condition_text": "Any association of farmers is eligible", "description": "association",
               "evidence": "Any association of farmers is eligible", "mandatory": True, "kind": "inclusion"},
        "U1": {"id": "U1", "attribute": "__condition__", "operator": "is_true", "value": None,
               "mandatory": True, "kind": "inclusion",
               "condition_text": "The association of farmers must provide an incorporation certificate",
               "evidence": "The association of farmers must provide an incorporation certificate"},
    }
    assoc_branch = {"op": "all", "items": ["R9"]}
    logic = {"op": "all", "items": [{"op": "any", "items": [{"op": "all", "items": ["R4"]}, assoc_branch]}, "U1"]}
    notes = {"complete": True, "incomplete_reasons": []}
    assert EX._place_branch_requirements(reqs, logic, notes) == 1
    assert "U1" in assoc_branch["items"]
    assert "U1" not in logic["items"]


def test_compound_age_sentence_is_split_into_two_bounds():
    reqs = {"R3": {"id": "R3", "attribute": "__condition__", "operator": "is_true", "value": None,
                   "mandatory": True, "kind": "inclusion",
                   "condition_text": "Individuals above 18 years and below 58 years of age are eligible",
                   "description": "Applicant age must be above 18 years and below 58 years",
                   "evidence": "Individuals above 18 years and below 58 years of age are eligible"}}
    logic = {"op": "all", "items": ["R3"]}
    notes = {"complete": True, "incomplete_reasons": []}
    new_logic, changed = EX._split_compound_age_verbatim(reqs, logic, notes)
    assert changed == 1
    assert (reqs["R3"]["operator"], reqs["R3"]["value"]) == ("gt", 18)
    assert (reqs["R3_UPPER"]["operator"], reqs["R3_UPPER"]["value"]) == ("lt", 58)
    assert "R3_UPPER" in str(new_logic)


def test_boolean_age_range_is_split_into_two_numeric_bounds():
    reqs = {"R1": {"id": "R1", "attribute": "x_age_above_18_and_below_58_years",
                   "operator": "is_true", "value": None, "mandatory": True, "kind": "inclusion",
                   "condition_text": "above 18 years and below 58 years of age",
                   "description": "Applicant must be above 18 and below 58",
                   "evidence": "above 18 years and below 58 years of age"}}
    logic = {"op": "any", "items": [{"op": "all", "items": ["R1"]}]}
    notes = {"complete": True, "incomplete_reasons": []}
    new_logic, changed = EX._split_compound_age_verbatim(reqs, logic, notes)
    assert changed == 1
    assert (reqs["R1"]["attribute"], reqs["R1"]["operator"], reqs["R1"]["value"]) == ("age", "gt", 18)
    assert (reqs["R1_UPPER"]["attribute"], reqs["R1_UPPER"]["operator"], reqs["R1_UPPER"]["value"]) == ("age", "lt", 58)
    assert "R1_UPPER" in str(new_logic)


def test_scheme_description_is_not_eligibility():
    reqs = {"R4": {"id": "R4", "attribute": "__condition__", "operator": "is_true", "value": None,
                   "mandatory": True, "kind": "inclusion", "section": "description",
                   "condition_text": "Scheme is implemented by the Government of Tamil Nadu",
                   "evidence": "Govt. of Tamil Nadu"}}
    notes = {"complete": True, "incomplete_reasons": []}
    assert EX._demote_scheme_description_requirements(reqs, notes) == 1
    assert reqs["R4"]["mandatory"] is False


def test_exclusive_district_scopes_become_any_group():
    reqs = {
        "R2": {"id": "R2", "attribute": "annual_income", "operator": "lte", "value": 300000,
               "mandatory": True, "condition_text": "Chennai", "evidence": "Chennai",
               "applies_when": {"attribute": "district", "operator": "eq", "value": "Chennai"}},
        "R3": {"id": "R3", "attribute": "annual_income", "operator": "lte", "value": 180000,
               "mandatory": True, "condition_text": "outside Chennai", "evidence": "outside Chennai",
               "applies_when": {"attribute": "district", "operator": "neq", "value": "Chennai"}},
    }
    logic = {"op": "all", "items": ["R2", "R3"]}
    notes = {"complete": True, "incomplete_reasons": []}
    assert EX._normalize_exclusive_scope_alternatives(reqs, logic, notes) == 1
    assert logic["items"][0]["op"] == "any" and set(logic["items"][0]["items"]) == {"R2", "R3"}


def test_unspecified_relaxation_branch_is_review_required():
    reqs = {
        "R4": {"id": "R4", "attribute": "age", "operator": "gte", "value": 60,
               "mandatory": True, "condition_text": "at least 60 years", "evidence": "at least 60 years"},
        "R5": {"id": "R5", "attribute": "has_disability_certificate", "operator": "is_true", "value": None,
               "mandatory": True, "condition_text": "At least 60 years or disabled artisans with a certificate",
               "evidence": "At least 60 years or disabled artisans with a certificate",
               "applies_when": {"attribute": "is_disabled", "operator": "is_true", "value": None}},
    }
    logic = {"op": "any", "items": ["R4", "R5"]}
    notes = {"complete": True, "incomplete_reasons": []}
    assert EX._flag_unspecified_relaxation_branch(reqs, logic, notes) == 1
    assert notes["complete"] is False


def test_benefit_termination_is_not_eligibility():
    reqs = {"V1": {"id": "V1", "attribute": "__condition__", "operator": "is_true", "value": None,
                   "mandatory": True, "kind": "inclusion",
                   "condition_text": "If the farmer has more land, the pension will be stopped.",
                   "evidence": "If the farmer has more land, the pension will be stopped."}}
    notes = {"complete": True, "incomplete_reasons": []}
    assert EX._demote_termination_conditions(reqs, notes) == 1
    assert reqs["V1"]["mandatory"] is False and reqs["V1"]["nature"] == "procedural"


def test_unspecified_relaxation_stays_review_required():
    reqs = {"R5": {"id": "R5", "attribute": "x_has_disability_certificate_for_age_relaxation",
                   "operator": "is_true", "value": None, "mandatory": True, "kind": "inclusion",
                   "condition_text": "Age relaxation for artisans with disabilities with certificate",
                   "evidence": "Age may be relaxed in the case of artisans with disabilities",
                   "applies_when": {"attribute": "is_disabled", "operator": "is_true", "value": None}}}
    notes = {"complete": True, "incomplete_reasons": []}
    assert EX._flag_ambiguous_relaxations(reqs, notes) == 1
    assert notes["complete"] is False
    assert any("relaxation limit is not specified" in r for r in notes["incomplete_reasons"])


def test_heading_fragments_are_not_eligibility_questions():
    reqs = {
        "V1": {"id": "V1", "attribute": "__condition__", "operator": "is_true", "value": None,
               "mandatory": True, "kind": "inclusion",
               "condition_text": "Individual applicants:", "description": "Individual applicants:"},
        "V2": {"id": "V2", "attribute": "__condition__", "operator": "is_true", "value": None,
               "mandatory": True, "kind": "inclusion",
               "condition_text": "Any registered farmer’s association:",
               "description": "Any registered farmer’s association:"},
    }
    notes = {"complete": True, "incomplete_reasons": []}
    assert EX._demote_heading_fragments(reqs, notes) == 2
    assert all(not r["mandatory"] for r in reqs.values())


def test_unresolved_target_audience_categories_are_review_required():
    scheme = SimpleNamespace(
        eligibility="Individuals who are permanent residents are eligible.",
        exclusions="", description="",
        target_audience='[{"value":"individual","label":"Individual"},'
                        '{"value":"jlg","label":"Joint Liability Groups (JLGS)"},'
                        '{"value":"shg","label":"Self Help Groups (SHGS)"}]')
    notes = {"complete": True, "incomplete_reasons": []}
    assert EX._flag_unresolved_target_audience(scheme, notes) >= 1
    assert notes["complete"] is False
    scheme2 = SimpleNamespace(eligibility="Working woman", exclusions="", description="",
                              target_audience='[{"value":"individual","label":"Individual"}]')
    notes2 = {"complete": True, "incomplete_reasons": []}
    assert EX._flag_unresolved_target_audience(scheme2, notes2) == 0


def test_two_branch_any_with_association_uses_individual_fallback():
    reqs = {
        "R2": {"id": "R2", "attribute": "age", "operator": "gt", "value": 18,
               "condition_text": "permanent resident above 18", "description": "resident above 18",
               "evidence": "permanent resident above 18", "mandatory": True, "kind": "inclusion"},
        "R9": {"id": "R9", "attribute": "x_is_association", "operator": "is_true", "value": None,
               "condition_text": "Any association of farmers is eligible", "description": "association",
               "evidence": "Any association of farmers is eligible", "mandatory": True, "kind": "inclusion"},
    }
    logic = {"op": "any", "items": [{"op": "all", "items": ["R2"]}, {"op": "all", "items": ["R9"]}]}
    notes = {"complete": True, "incomplete_reasons": []}
    assert EX._reconcile_applicant_type_scopes(reqs, logic, notes) == 2
    assert reqs["R2"]["applies_when"]["operator"] == "is_false"
    assert reqs["R9"]["applies_when"]["operator"] == "is_true"


def test_relaxation_is_not_attached_to_a_different_family():
    reqs = {
        "R4": {"id": "R4", "attribute": "age", "operator": "gte", "value": 60.0,
               "mandatory": True, "kind": "inclusion", "condition_text": "at least 60 years",
               "evidence": "at least 60 years"},
        "R5": {"id": "R5", "attribute": "__condition__", "operator": "is_true", "value": None,
               "mandatory": False, "kind": "inclusion",
               "condition_text": "Income may be relaxed for SC/ST candidates.",
               "evidence": "Income may be relaxed for SC/ST candidates."},
    }
    logic = {"op": "all", "items": ["R4"]}
    out, attached = EX._attach_exceptions(reqs, logic, {"complete": True, "incomplete_reasons": []})
    assert attached == []
    assert reqs["R5"]["mandatory"] is False
