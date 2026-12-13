"""Systemic regression tests for the general source-to-engine pipeline hardening.

These exercise the reusable mechanisms (classifier, evidence association, semantic resolver,
confidence, exception dispositioning) with adversarial inputs, not scheme-specific patches.
"""
from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "scope250"))

from ymcore import attributes as A  # noqa: E402
import pipeline_hardening as PH  # noqa: E402
import build_validation as BV  # noqa: E402

OUT = ROOT / "data" / "scope250"

_con = sqlite3.connect(f"file:{ROOT / 'instance' / 'yojanamitra.db'}?mode=ro", uri=True)
_cols = [d[1] for d in _con.execute("PRAGMA table_info(ym_attribute_definition)")]
_DYN_ROWS = [dict(zip(_cols, r)) for r in _con.execute("select * from ym_attribute_definition")]
_con.close()
A.REGISTRY.load_dynamic(_DYN_ROWS)


@pytest.fixture(autouse=True)
def _reload_registry():
    A.REGISTRY.load_dynamic(_DYN_ROWS)
    yield


# --------------------------------------------------------------------------- #
# Statement classification (one test per non-eligibility category + compound)
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("text,expected", [
    ("At least 33% allocation of the fund is to be made for small and marginal farmers.",
     "allocation_rule"),
    ("The committee should meet at least once a year to review the activities of the scheme.",
     "administrative_rule"),
    ("Approach the bank: the applicant must visit the nearest branch with the form.",
     "application_procedure"),
    ("Guaranteed Minimum Pension: subscribers receive a fixed pension ranging from Rs 1,000 to "
     "Rs 5,000 per month.", "benefit_description"),
    ("Death occurring during the waiting period is excluded, except death due to accident.",
     "benefit_restriction"),
    ("Applicants who fail to complete the construction within the stipulated time frame.",
     "eligibility_exclusion"),
    ("There is no income ceiling to avail this allowance.", "advisory_information"),
    ("Financial assistance is provided to the mentally retarded children who are unable to attend "
     "formal education.", "benefit_description"),
])
def test_classify_statement_categories(text, expected):
    cat, reason, cues = PH.classify_statement(text)
    assert cat == expected, (cat, reason, cues)


def test_compound_relaxation_not_flattened():
    text = "Applicants must be below 35 years of age, except SC/ST applicants who may be up to 40 years."
    cat, _, _ = PH.classify_statement(text)
    assert cat in ("relaxation", "conditional_eligibility")
    flags = PH.detect_compound(text)
    assert "exception_or_relaxation" in flags and "numeric" in flags


def test_eligibility_predicate_beats_incidental_words():
    # "application" / "benefit" must not reclassify a genuine eligibility predicate
    cat, _, _ = PH.classify_statement(
        "The applicant must be a resident of the State where the application is being made.")
    assert cat == "eligibility"
    cat2, _, _ = PH.classify_statement(
        "Financial assistance will only be provided to BPL girl students who are enrolled in school.")
    assert cat2 in ("eligibility", "benefit_description")  # either way, not "procedure"


# --------------------------------------------------------------------------- #
# Evidence association
# --------------------------------------------------------------------------- #
_REC = {"eligibility": (
    "Any individual who has completed post-graduation and is upto 35 years of age shall be eligible "
    "to undertake research in the junior category. 1. Any individual who has completed post-graduation "
    "and is above the age of 35 shall be eligible to undertake research in the senior category. "
    "1. Any individual who has completed a PhD shall be eligible to undertake research in the "
    "post-doctoral category.")}


def test_evidence_prefers_exact_phd_sentence():
    ev = "Any individual who has completed a PhD shall be eligible to undertake research in the post-doctoral category"
    assoc = PH.associate_evidence(_REC, ev)
    assert assoc["method"] == "exact"
    assert "PhD" in assoc["statement"] and "post-doctoral" in assoc["statement"]
    assert "junior category" not in assoc["statement"]


def test_evidence_fragment_ambiguity_detected():
    assoc = PH.associate_evidence(_REC, "Any individual who has completed post-graduation")
    assert assoc["method"] == "exact"
    assert assoc["ambiguous"] is True   # fragment occurs in junior and senior statements


def test_evidence_missing_is_not_silently_assigned():
    rec = {"eligibility": "Applicants must be Indian citizens."}
    assoc = PH.associate_evidence(rec, "Something entirely unrelated about lunar orbits and rockets")
    assert assoc["method"] in ("none", "section")
    assert assoc["ambiguous"] is True


# --------------------------------------------------------------------------- #
# Semantic attribute resolution
# --------------------------------------------------------------------------- #
def _req(**kw):
    base = {"description": "", "condition_text": "", "evidence": "", "attribute": "age",
            "operator": "gte", "value": 18, "negate": False, "kind": "inclusion", "subject": "applicant"}
    base.update(kw)
    return base


def test_entity_identity_mismatch_detected():
    rq = _req(attribute="x_has_previously_received_tagore_fellowship", operator="is_true", value=None,
              description="Must not have previously completed PMKVY certification",
              evidence="Individuals who have previously completed PMKVY certification for the same job role are excluded")
    out = PH.check_semantics(rq)
    assert out["status"] == "incompatible"
    assert "entity_identity_mismatch" in {f["code"] for f in out["findings"]}


def test_threshold_in_boolean_name_detected():
    out = PH.check_semantics(_req(attribute="x_has_at_least_five_years_outstanding_contributions",
                                  operator="is_true", value=None,
                                  description="At least five years of contributions",
                                  evidence="should have at least 5 years of service"))
    assert "threshold_in_boolean_name" in {f["code"] for f in out["findings"]}


def test_monthly_annual_mismatch_and_documented_conversion():
    rq = _req(attribute="annual_family_income", operator="lte", value=12000,
              description="Annual family income must be at most 12,000",
              evidence="The beneficiary family income must not exceed ₹ 1,000/- per month.")
    codes = {f["code"] for f in PH.check_semantics(rq)["findings"]}
    assert "monthly_annual_unit_mismatch" in codes
    rq["conversion"] = {"source_value": 1000, "source_unit": "per month", "target_value": 12000,
                        "target_unit": "per year", "factor": 12}
    codes2 = {f["code"] for f in PH.check_semantics(rq)["findings"]}
    assert "monthly_annual_unit_mismatch" not in codes2
    assert "threshold_not_in_evidence" not in codes2


def test_percentage_attribute_with_percent_evidence_is_compatible():
    out = PH.check_semantics(_req(attribute="exam_percentage", operator="gte", value=45,
                                  description="At least 45% in the qualifying examination",
                                  evidence="must have secured a minimum of 45% in the degree"))
    assert "entity_identity_mismatch" not in {f["code"] for f in out["findings"]}


def test_scope_mismatch_only_for_description_level_household_income():
    bad = PH.check_semantics(_req(attribute="annual_income", operator="lte", value=200000,
                                  description="Parent's annual income must be below 2 lakh",
                                  evidence="Parent's annual income should be below 2 lakh"))
    assert "scope_mismatch" in {f["code"] for f in bad["findings"]}
    good = PH.check_semantics(_req(attribute="annual_family_income", operator="lte", value=200000,
                                   description="Parent's annual income must be below 2 lakh",
                                   evidence="Parent's annual income should be below 2 lakh"))
    assert "scope_mismatch" not in {f["code"] for f in good["findings"]}


def test_type_operator_incompatibility_detected():
    out = PH.check_semantics(_req(attribute="age", operator="is_true", value=None,
                                  description="Age must be at least 18", evidence="must be 18 years or above"))
    assert "type_operator_incompatible" in {f["code"] for f in out["findings"]}


def test_gender_scoped_age_without_applicability_is_a_semantic_failure():
    rq = _req(description="Applicant must be a male worker above 45 years old",
              condition_text="male workers above 45 years of age",
              evidence="Male workers above 45 years of age are eligible")
    out = PH.check_semantics(rq)
    assert out["status"] == "incompatible"
    assert "gender_condition_scope_missing" in {f["code"] for f in out["findings"]}


def test_combined_gender_age_predicate_cannot_pass_as_a_single_rule():
    rq = _req(description="Male workers above 45 and female workers above 35 are eligible",
              condition_text="Male workers above 45 and female workers above 35",
              evidence="Male workers above 45 and female workers above 35 are eligible")
    out = PH.check_semantics(rq)
    assert out["status"] == "incompatible"
    assert "gender_condition_scope_ambiguous" in {f["code"] for f in out["findings"]}


@pytest.mark.parametrize("text,expected", [
    ("male workers above 45 years", {"attribute": "gender", "operator": "eq", "value": "male"}),
    ("female workers above 35 years", {"attribute": "gender", "operator": "eq", "value": "female"}),
    ("age relaxation for women and SC/ST candidates", None),
    ("male workers above 45 and female workers above 35", None),
])
def test_gender_age_scope_inference_is_limited_to_atomic_clauses(text, expected):
    assert BV.infer_gender_applicability({"condition_text": text}, "age") == expected


# --------------------------------------------------------------------------- #
# Exception dispositions and confidence
# --------------------------------------------------------------------------- #
def test_exception_resolution_preserves_all_original_entries():
    res = json.loads((OUT / "EXCEPTION_RESOLUTION_250.json").read_text(encoding="utf-8"))
    assert res["original_exception_count"] >= 87
    assert res["original_87_preserved"] is True
    entries = res["entries"]
    assert len(entries) >= 87
    required = {"scheme_id", "check", "root_cause_stage", "resolution", "validation_status",
                "final_disposition", "source_evidence"}
    assert all(required <= set(e) for e in entries)
    assert any(e.get("final_disposition") == "review_required" and
               e.get("proposed_disposition") == "non_eligibility_candidate" for e in entries)
    assert all(e["final_disposition"] in {"resolved_by_repair", "resolved_represented",
                                          "resolved_as_non_eligibility", "resolved_derived_threshold",
                                          "review_required", "documented_lifecycle", "blocked"}
               for e in entries)
    # no silent drops: original keys remain unique and complete
    keys = {(str(e["scheme_id"]), e.get("rule_id"), e["check"], (e.get("source_evidence") or "")[:80])
            for e in entries}
    assert len(keys) >= 87


def test_pipeline_validation_layers_and_confidence():
    pv = json.loads((OUT / "pipeline_validation_250.json").read_text(encoding="utf-8"))
    assert len(pv["schemes"]) == 250
    layers = ("source_integrity", "requirement_integrity", "attribute_integrity", "logic_integrity",
              "evidence_integrity", "questionnaire_integrity", "engine_integrity", "artifact_integrity")
    for s in pv["schemes"].values():
        assert set(s["layers"]) == set(layers)
        conf = s["confidence"]
        assert conf["label"] in ("high", "medium", "low", "blocked")
        has_fail = any(l["status"] == "fail" for l in s["layers"].values())
        assert conf["structural_pass"] == (not has_fail)
        assert conf["semantic_verified"] == (conf["label"] == "high" and not s["review_queue"] and not has_fail)
        assert conf["publishable"] == conf["semantic_verified"]
        assert conf["publication_status"] in ("blocked", "review_required", "ready_for_publication")
        if conf["label"] == "blocked":
            assert has_fail
    assert pv["global"]["review_reference_integrity"]["valid"] is True
    assert pv["global"]["review_reference_integrity"]["invalid_count"] == 0


def test_statement_review_items_reference_exact_inventory_rows():
    pv = json.loads((OUT / "pipeline_validation_250.json").read_text(encoding="utf-8"))
    statement_count = 0
    for sid, scheme in pv["schemes"].items():
        inventory = {s["statement_id"]: s for s in scheme["statements"]}
        for finding in scheme["review_queue"]:
            if finding.get("finding_level") == "statement":
                statement_count += 1
                ref = inventory.get(finding.get("source_statement_id"))
                assert ref is not None, (sid, finding)
                assert finding.get("source_statement") == ref["text"]
                assert finding.get("source_location") == {"section": ref["section"], "index": ref["index"]}
            if finding.get("source_statement_id"):
                assert finding["source_statement_id"] in inventory, (sid, finding)
            assert not isinstance(finding.get("source_statement"), (int, float)), (sid, finding)
    assert statement_count > 0


def test_review_reference_validator_rejects_missing_or_mismatched_source():
    statements = [{"statement_id": "S001-ELIG-000", "text": "Applicant must be over 18.",
                   "section": "eligibility", "index": 0}]
    assert PH.validate_review_queue_references(statements, [{
        "finding_level": "statement", "source_statement_id": "S001-ELIG-000",
        "source_statement": "Applicant must be over 18.",
        "source_location": {"section": "eligibility", "index": 0}}]) == []
    bad = PH.validate_review_queue_references(statements, [{
        "finding_level": "statement", "source_statement_id": "1", "source_statement": 1}])
    assert {x["error"] for x in bad} == {"statement_id_not_in_inventory", "statement_text_missing"}


def test_final_artifact_contains_pipeline_and_exceptions():
    art = json.loads((OUT / "FINAL_LOGIC_REVIEW_250.json").read_text(encoding="utf-8"))
    assert art["integrity"]["all_passed"] is True
    assert len(art["schemes"]) == 250
    assert all("pipeline_validation" in s for s in art["schemes"])
    assert all("confidence" in s["pipeline_validation"] for s in art["schemes"])
    assert art["summary"]["pipeline_review_queue"] >= 0
    assert art["integrity"]["review_queue_statement_references_valid"] is True
    assert art["integrity"]["no_publishable_with_review_items"] is True


# --------------------------------------------------------------------------- #
# Newly discovered defects found by the hardening layer
# --------------------------------------------------------------------------- #
def test_lwf_payment_is_not_registration():
    rules = {s["scheme_id"]: s for s in
             json.loads((OUT / "rules_250.json").read_text(encoding="utf-8"))["schemes"]}
    r5 = rules[271]["requirements"]["R5"]
    assert r5["attribute"] == "x_lwf_paid_regularly_last_year"
    assert "Labour Welfare Fund" in r5["evidence"]


def test_monthly_annual_conversion_is_recorded():
    rules = {s["scheme_id"]: s for s in
             json.loads((OUT / "rules_250.json").read_text(encoding="utf-8"))["schemes"]}
    r5 = rules[264]["requirements"]["R5"]
    assert r5["attribute"] == "annual_family_income"
    assert r5["conversion"]["factor"] == 12
    assert r5["conversion"]["source_value"] == 1000
