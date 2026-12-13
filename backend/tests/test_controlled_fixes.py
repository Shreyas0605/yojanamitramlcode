"""Engine regression tests for the corrected controlled schemes 277/282/287/289."""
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

BASE = ROOT / "data" / "controlled_fix4" / "251_265"
RULES_PATH = BASE / "rules_250.json"
if not RULES_PATH.exists():
    pytest.skip("corrected controlled rules not generated", allow_module_level=True)

SCHEMES = {s["scheme_id"]: s for s in json.loads(RULES_PATH.read_text(encoding="utf-8"))["schemes"]}

_con = sqlite3.connect(f"file:{ROOT / 'instance' / 'yojanamitra.db'}?mode=ro", uri=True)
_cols = [d[1] for d in _con.execute("PRAGMA table_info(ym_attribute_definition)")]
_DYN = [dict(zip(_cols, r)) for r in _con.execute("select * from ym_attribute_definition")]
_con.close()
A.REGISTRY.load_dynamic(_DYN)
_defs = BASE / "llm_missing" / "_new_attribute_definitions.json"
if _defs.exists():
    for aid, d in json.loads(_defs.read_text(encoding="utf-8")).items():
        try:
            A.REGISTRY.add_dynamic(A.attr_from_definition({**d, "id": aid}))
        except Exception:
            pass


@pytest.fixture(autouse=True)
def _reload():
    A.REGISTRY.load_dynamic(_DYN)
    if _defs.exists():
        for aid, d in json.loads(_defs.read_text(encoding="utf-8")).items():
            try:
                A.REGISTRY.add_dynamic(A.attr_from_definition({**d, "id": aid}))
            except Exception:
                pass
    yield


def _lookup(facts):
    return lambda aid: (facts.get(aid), aid in facts)


def tree_status(sid, facts):
    statuses = {rid: L.evaluate_requirement(rq, _lookup(facts)).status
                for rid, rq in SCHEMES[sid]["requirements"].items()}
    return L.evaluate_tree(SCHEMES[sid]["logic"], statuses)


def test_289_gender_scoped_any_engine_semantics():
    base = {"is_domicile_of_state": True, "is_farmer": True, "has_aadhaar": True}
    assert tree_status(289, {**base, "gender": "female", "age": 55}) == L.NOT_MET
    assert tree_status(289, {**base, "gender": "female", "age": 56}) == L.MET
    assert tree_status(289, {**base, "gender": "male", "age": 58}) == L.NOT_MET
    assert tree_status(289, {**base, "gender": "male", "age": 59}) == L.MET
    assert tree_status(289, {**base, "age": 56}) == L.UNKNOWN
    assert any(n.get("op") == "any" for n in [SCHEMES[289]["logic"]]
               + (SCHEMES[289]["logic"].get("items") or []) if isinstance(n, dict))


def test_277_age_relaxation_engine_semantics():
    base = {"x_is_master_craftsperson_award_recipient": True,
            "x_has_similar_financial_assistance_from_other_source": False}
    ordinary = {**base, "age": 60, "is_disabled": False}
    assert tree_status(277, {**ordinary, "x_annual_income_preceding_financial_year": 100000}) == L.MET
    assert tree_status(277, {**ordinary, "x_annual_income_preceding_financial_year": 100001}) == L.NOT_MET
    assert tree_status(277, {**ordinary, "x_annual_income_preceding_financial_year": True}) == L.UNKNOWN
    assert tree_status(277, {**ordinary, "x_annual_income_preceding_financial_year": False}) == L.UNKNOWN
    disabled = {**base, "age": 55, "is_disabled": True, "has_disability_certificate": True}
    assert tree_status(277, {**disabled, "x_annual_income_preceding_financial_year": 100000}) == L.MET
    assert tree_status(277, {**base, "age": 55, "is_disabled": False,
                             "x_annual_income_preceding_financial_year": 100000}) == L.NOT_MET
    assert tree_status(277, {**base, "age": 55,
                             "x_annual_income_preceding_financial_year": 100000}) == L.UNKNOWN
    # base age carries no disability scope
    assert SCHEMES[277]["requirements"]["R4"].get("applies_when") is None


def test_287_district_scope_and_conversion():
    r2 = SCHEMES[287]["requirements"]["R2"]
    r3 = SCHEMES[287]["requirements"]["R3"]
    assert r2["applies_when"]["operator"] == "eq" and r2["applies_when"]["value"] == "Chennai"
    assert r3["applies_when"]["operator"] == "neq" and r3["applies_when"]["value"] == "Chennai"
    assert r2["conversion"]["factor"] == 12 and r2["conversion"]["target_value"] == 300000
    assert r3["conversion"]["target_value"] == 180000
    base = {"x_is_working_woman": True, "state": "tamil_nadu"}
    assert tree_status(287, {**base, "district": "Chennai", "annual_income": 200000}) == L.MET
    assert tree_status(287, {**base, "district": "Madurai", "annual_income": 200000}) == L.NOT_MET
    assert tree_status(287, {**base, "district": "Chennai", "annual_income": 350000}) == L.NOT_MET
    assert tree_status(287, {**base, "district": "Madurai", "annual_income": 150000}) == L.MET
    assert tree_status(287, {**base, "annual_income": 200000}) == L.UNKNOWN


def test_282_applicant_branches_do_not_cross_inherit():
    reqs = SCHEMES[282]["requirements"]
    ages = [r for r in reqs.values() if r["attribute"] == "age"]
    assert {(r["operator"], r["value"]) for r in ages} >= {("gt", 18), ("lt", 58)}
    individual = {"applies_as_organisation": False, "age": 30, "state": "meghalaya",
                  "is_domicile_of_state": True, "x_has_commercial_driving_license": True,
                  "x_has_valid_government_id_with_address": True, "loan_default_history": False}
    assert tree_status(282, individual) == L.MET
    association = {"applies_as_organisation": True,
                   "x_is_registered_farmers_association_in_meghalaya": True,
                   "x_is_farmers_association_defaulter": False}
    assert tree_status(282, association) == L.MET
    assert tree_status(282, {**individual, "x_has_commercial_driving_license": False}) == L.NOT_MET
