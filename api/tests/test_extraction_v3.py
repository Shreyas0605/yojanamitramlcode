"""
Regression tests for the extraction overhaul (ym-req-v3). Every confirmed stress-test failure has a
test that reproduces the bad model output and asserts the safe final state:

  ST20-C02  double negative / inverted numeric limit .... test_inverted_limit_is_never_stored
  ST24      mandatory user_answerable=false -> NA ....... test_unanswerable_mandatory_condition_is_never_na
  ST29      truncation of long texts .................... test_long_text_is_chunked_not_truncated
            requirement cap ............................. test_no_requirement_cap
  combine() incomplete marked complete .................. test_incomplete_set_is_never_decisive (+ test_ymcore)
  ST09/ST22 look-alike attribute reuse .................. test_lookalike_attribute_is_not_reused
  ST15      dropped OR alternative ...................... test_missing_alternative_found_by_verifier_keeps_or_open
  ST01/ST28 lost state .................................. test_state_named_in_condition_is_enforced
  ST11/12/14/30 document qualifiers ..................... test_document_qualifier_is_not_lost
  ST23-30   subjective conditions ....................... test_subjective_condition_is_asked_verbatim
            exclusion wording ........................... test_exclusion_condition_question_polarity
            verifier disagreement ....................... test_verifier_rejection_converts_to_verbatim_question
            unit accounting / verification / logic ...... test_unaccounted_unit_*, test_verification_unavailable_*,
                                                          test_disputed_logic_*
            provider chain .............................. test_provider_chain_*
"""
import json
import re

import pytest

from test_ymcore import ai_set, define_dynamic, detail, make_scheme, make_user, with_units
from ymcore import extraction, llm, pipeline, store
from ymcore.attributes import REGISTRY
from ymcore.models import M


def _units(prompt):
    """{unit id: text} from a prompt's SCHEME UNITS section."""
    body = prompt.split("SCHEME UNITS", 1)[-1]
    return {m.group(1): m.group(2).strip() for m in re.finditer(r"\[(S\d+)\]\*? (.*)", body)}


def _req(rid, evidence, attribute, operator="is_true", value=None, **kw):
    r = {"id": rid, "description": kw.pop("description", evidence[:60]), "evidence": evidence,
         "condition_text": kw.pop("condition_text", evidence), "attribute": attribute, "operator": operator,
         "value": value}
    r.update(kw)
    return r


def _payload(reqs, logic=None):
    return {"summary": "Test scheme.", "beneficiary_type": "individual", "requirements": reqs,
            "logic": logic or {"op": "all", "items": [r["id"] for r in reqs]}, "documents": [],
            "administrative_notes": []}


def _verifier(rounds):
    """Verification handler returning the given verdict dicts in turn (the last one repeats)."""
    seen = []

    def h(prompt):
        seen.append(prompt)
        return rounds[min(len(seen) - 1, len(rounds) - 1)]
    h.seen = seen
    return h


def _run(s):
    row = extraction.run_extraction(s, M.Condition.query.filter_by(scheme_id=s.id).all())
    pipeline.INDEX.invalidate()
    return row


def _set_exclusions(s, text):
    s.exclusions = text
    M.db.session.commit()
    pipeline.INDEX.invalidate()


# --------------------------------------------------------------------------- ST20
def test_inverted_limit_is_never_stored(ctx, fake_llm):
    s = make_scheme("Small Farmer Credit V1", eligibility="Applicant must be a farmer.")
    _set_exclusions(s, "Applicant must not own agricultural land exceeding 2 hectares.")
    seen = []

    def ext(prompt):
        seen.append(prompt)
        land = ("must_not", "lte") if len(seen) == 1 else ("must", "gt")      # double negative, then inverted
        return _payload([_req("R1", "Applicant must be a farmer.", "is_farmer"),
                         _req("R2", "Applicant must not own agricultural land exceeding 2 hectares.", "land_size_acres",
                              land[1], 4.94, rule=land[0], kind="exclusion")])
    fake_llm.handlers["requirement_extraction"] = with_units(ext)
    fake_llm.handlers["requirement_correction"] = with_units(lambda p: ext(p))   # the model insists
    row = _run(s)
    assert "cannot be combined with the comparison" in seen[1]                   # double negative rejected
    corr = [p for pur, p in fake_llm.calls if pur == "requirement_correction"]
    assert corr and "direction is inverted" in corr[0]                             # inversion detected from words
    r2 = json.loads(row.requirements_json)["R2"]
    assert r2["attribute"] == extraction.CONDITION_ATTR                            # never stored inverted
    assert "exceeding 2 hectares" in r2["condition_text"]
    u = make_user()
    store.set_attributes(u, {"is_farmer": True, "land_size_acres": 2.0}, source="profile")
    d = detail(u, s)
    assert d["status"] == "possible"                                               # small farmer not rejected
    q = d["questionnaire"]["questions"][0]
    assert "exceeding 2 hectares" in q["text"]
    store.set_attributes(u, {q["attribute"]: True}, source="questionnaire")
    assert detail(u, s)["status"] == "eligible"


def test_corrected_limit_decides_correctly(ctx, fake_llm):
    s = make_scheme("Small Farmer Credit V2", eligibility="Applicant must be a farmer.")
    _set_exclusions(s, "Applicant must not own agricultural land exceeding 2 hectares.")
    first = {"n": 0}

    def ext(prompt):
        first["n"] += 1
        op = "gt" if first["n"] == 1 else "lte"
        return _payload([_req("R1", "Applicant must be a farmer.", "is_farmer"),
                         _req("R2", "Applicant must not own agricultural land exceeding 2 hectares.",
                              "land_size_acres", op, 4.94, kind="exclusion")])
    fake_llm.handlers["requirement_extraction"] = with_units(ext)
    fake_llm.handlers["requirement_correction"] = with_units(ext)
    row = _run(s)
    r2 = json.loads(row.requirements_json)["R2"]
    assert (r2["attribute"], r2["operator"], r2["negate"]) == ("land_size_acres", "lte", False)
    u = make_user()
    store.set_attributes(u, {"is_farmer": True, "land_size_acres": 4.0}, source="profile")
    assert detail(u, s)["status"] == "eligible"
    store.set_attributes(u, {"land_size_acres": 6.0}, source="profile")
    assert detail(u, s)["status"] == "ineligible"


# --------------------------------------------------------------------------- ST24
def test_unanswerable_mandatory_condition_is_never_na(ctx):
    s = make_scheme("Agri Venture V3")
    ai_set(s, [{"id": "R1", "description": "Farmer", "attribute": "is_farmer", "operator": "is_true"},
               {"id": "R2", "description": "Project proposal approved by the district committee",
                "attribute": "x_project_proposal_approved_v3", "operator": "is_true", "user_answerable": False}],
           {"op": "all", "items": ["R1", "R2"]})
    u = make_user()
    store.set_attributes(u, {"is_farmer": True}, source="profile")
    d = detail(u, s)
    assert d["status"] == "possible"                          # NOT eligible on R1 alone (the ST24 bypass)
    q = d["questionnaire"]["questions"]
    assert len(q) == 1 and q[0]["attribute"].startswith("x_cond_")
    store.set_attributes(u, {q[0]["attribute"]: False}, source="questionnaire")
    assert detail(u, s)["status"] == "ineligible"
    store.set_attributes(u, {q[0]["attribute"]: True}, source="questionnaire")
    assert detail(u, s)["status"] == "eligible"


def test_subjective_condition_is_asked_verbatim(ctx, fake_llm):
    text = "Applicant should demonstrate a genuine commitment to rural development."
    s = make_scheme("Rural Fellowship V4", eligibility="Applicant must be a graduate. " + text)
    fake_llm.handlers["requirement_extraction"] = with_units(lambda p: _payload([
        _req("R1", "Applicant must be a graduate.", "education_level", "gte", "graduate"),
        _req("R2", text, "x_committed_to_rural_development_v4",
             new_attribute={"label": "Committed to rural development", "data_type": "bool",
                            "question": "Are you committed to rural development?"})]))
    row = _run(s)
    r2 = json.loads(row.requirements_json)["R2"]
    assert r2["attribute"] == extraction.CONDITION_ATTR
    assert REGISTRY.get("x_committed_to_rural_development_v4") is None            # no orphan definition
    assert M.AttributeDefinition.query.get("x_committed_to_rural_development_v4") is None
    u = make_user()
    store.set_attributes(u, {"education_level": "graduate"}, source="profile")
    q = detail(u, s)["questionnaire"]["questions"][0]
    assert "genuine commitment to rural development" in q["text"]


# --------------------------------------------------------------------------- ST29 / caps
_FILLER = ("The scheme was launched to strengthen the national skilling ecosystem and to promote "
           "industry-relevant apprenticeship training across all sectors of the economy. ")


def test_long_text_is_chunked_not_truncated(ctx, fake_llm, monkeypatch):
    preamble = _FILLER * 190                                              # ~26,000 characters of preamble
    tail = ("The applicant must be aged between 18 and 30 years. "
            "The applicant must hold a valid police verification certificate.")
    s = make_scheme("Deep Tech Apprenticeship V5", eligibility=preamble + tail)
    s.application_process = "Applicants must be registered on the National Apprenticeship Portal before applying."
    M.db.session.commit()

    def ext(prompt):
        units = _units(prompt)
        reqs = []
        for uid, text in units.items():
            if "aged between 18 and 30" in text:
                reqs.append(_req(f"R{len(reqs) + 1}", "aged between 18 and 30 years", "age", "between", [18, 30]))
            if "police verification" in text:
                reqs.append(_req(f"R{len(reqs) + 1}", "hold a valid police verification certificate",
                                 "x_has_police_verification_certificate_v5",
                                 new_attribute={"label": "Holds a valid police verification certificate",
                                                "data_type": "bool",
                                                "question": "Do you hold a valid police verification certificate?"}))
            if "National Apprenticeship Portal" in text:
                reqs.append(_req(f"R{len(reqs) + 1}", "registered on the National Apprenticeship Portal",
                                 "x_registered_on_national_apprenticeship_portal_v5",
                                 new_attribute={"label": "Registered on the National Apprenticeship Portal",
                                                "data_type": "bool",
                                                "question": "Are you registered on the National Apprenticeship Portal?"}))
        return _payload(reqs)
    fake_llm.handlers["requirement_extraction"] = with_units(ext)
    prompts = []
    orig = fake_llm.handlers["requirement_extraction"]
    fake_llm.handlers["requirement_extraction"] = lambda p: (prompts.append(p), orig(p))[1]
    row = _run(s)
    notes = json.loads(row.notes_json)
    reqs = json.loads(row.requirements_json)
    assert notes["chunks"] >= 2 and notes["truncated"] is False
    assert notes["source_chars"] >= len(preamble) + len(tail)
    assert row.status == "ok" and len(reqs) == 3                     # conditions at the very end are all found
    joined = "\n".join(prompts)
    assert "police verification" in joined and "National Apprenticeship Portal" in joined
    assert "at most 15 requirements" not in joined and "NO limit on the number of requirements" in joined


def test_no_requirement_cap(ctx, fake_llm):
    lines = [f"The applicant must hold certificate number {i} issued by the board." for i in range(1, 26)]
    s = make_scheme("Many Conditions V6", eligibility=" ".join(lines))
    fake_llm.handlers["requirement_extraction"] = with_units(lambda p: _payload([
        _req(f"R{i}", lines[i - 1], f"x_holds_board_certificate_number_{i}_v6",
             new_attribute={"label": f"Holds board certificate number {i}", "data_type": "bool",
                            "question": f"Do you hold board certificate number {i}?"}) for i in range(1, 26)]))
    row = _run(s)
    assert row.status == "ok" and len(json.loads(row.requirements_json)) == 25


def test_incomplete_set_is_never_decisive(ctx):
    s = make_scheme("Incomplete V7")
    ai_set(s, [{"id": "R1", "description": "Woman", "attribute": "gender", "operator": "eq", "value": "female"}],
           {"op": "all", "items": ["R1"]}, notes={"complete": False, "incomplete_reasons": ["x"]})
    u = make_user()
    store.set_attributes(u, {"gender": "Female"}, source="profile")
    d = detail(u, s)
    assert d["status"] == "possible" and d["reason_code"] == "review_required" and d["reviewed"] is False


# --------------------------------------------------------------------------- ST09 / ST22
def test_lookalike_attribute_is_not_reused(ctx, fake_llm):
    define_dynamic("x_years_agricultural_experience_v8", "Years of prior agricultural experience",
                   "How many years of prior agricultural experience do you have?", "float")
    text = "Applicant must have at least 3 years of active sea-fishing experience."
    s = make_scheme("Boat Retrofit V8", eligibility=text)
    fake_llm.handlers["requirement_extraction"] = with_units(lambda p: _payload([
        _req("R1", text, "x_years_agricultural_experience_v8", "gte", 3)]))
    row = _run(s)
    corr = [p for pur, p in fake_llm.calls if pur == "requirement_correction"]
    assert corr and "Do not reuse it" in corr[0]
    r1 = json.loads(row.requirements_json)["R1"]
    assert r1["attribute"] != "x_years_agricultural_experience_v8"      # never asks about farming
    u = make_user()
    store.set_attributes(u, {"x_years_agricultural_experience_v8": 10}, source="questionnaire")
    assert detail(u, s)["status"] == "possible"                         # farming years cannot satisfy it


def test_lookalike_reuse_fixed_by_new_attribute(ctx, fake_llm):
    define_dynamic("x_has_active_domestic_electricity_connection_v9", "Has an active domestic electricity connection",
                   "Do you have an active domestic electricity connection?")
    text = "Household must NOT already have an LPG connection."
    s = make_scheme("Clean Fuel V9", eligibility="Applicant must be a woman.")
    _set_exclusions(s, text)
    calls = {"n": 0}

    def ext(prompt):
        calls["n"] += 1
        if calls["n"] == 1:
            r2 = _req("R2", text, "x_has_active_domestic_electricity_connection_v9", rule="must_not")
        else:
            r2 = _req("R2", text, "x_household_has_lpg_connection_v9", rule="must_not",
                      new_attribute={"label": "Household has an LPG connection", "data_type": "bool",
                                     "question": "Does your household already have an LPG connection?"})
        return _payload([_req("R1", "Applicant must be a woman.", "gender", "eq", "female"), r2])
    fake_llm.handlers["requirement_extraction"] = with_units(ext)
    fake_llm.handlers["requirement_correction"] = with_units(ext)
    row = _run(s)
    r2 = json.loads(row.requirements_json)["R2"]
    assert r2["attribute"] == "x_household_has_lpg_connection_v9" and r2["negate"] is True


# --------------------------------------------------------------------------- ST15
def test_missing_alternative_found_by_verifier_keeps_or_open(ctx, fake_llm):
    text = "Applicant must either be unemployed or earn less than Rs. 1,50,000 annually."
    s = make_scheme("Youth Placement V10", eligibility=text)
    fake_llm.handlers["requirement_extraction"] = with_units(lambda p: _payload([
        _req("R1", "earn less than Rs. 1,50,000 annually", "annual_income", "lt", 150000)]))
    fake_llm.handlers["requirement_verification"] = _verifier([
        {"findings": [{"id": "R1", "verdict": "ok"}],
         "missing": [{"quote": "either be unemployed", "relation": "or", "with_id": "R1"}], "logic_ok": True}])
    row = _run(s)
    reqs = json.loads(row.requirements_json)
    added = [r for r in reqs.values() if r.get("source") == "verifier"]
    assert len(added) == 1 and added[0]["condition_text"] == "either be unemployed"
    u = make_user()
    store.set_attributes(u, {"annual_income": 300000}, source="profile")
    d = detail(u, s)
    assert d["status"] == "possible"                                   # the unemployed branch is still open
    q = d["questionnaire"]["questions"][0]
    store.set_attributes(u, {q["attribute"]: True}, source="questionnaire")
    assert detail(u, s)["status"] == "eligible"


# --------------------------------------------------------------------------- ST01 / ST28
def test_state_named_in_condition_is_enforced(ctx, fake_llm):
    text = "The applicant must be a permanent resident (domicile) of Karnataka."
    s = make_scheme("Yuva Stipend V11", eligibility=text)
    fake_llm.handlers["requirement_extraction"] = with_units(lambda p: _payload([
        _req("R1", text, "is_domicile_of_state")]))
    row = _run(s)
    reqs = json.loads(row.requirements_json)
    states = [r for r in reqs.values() if r["attribute"] == "state"]
    assert states and states[0]["value"] == ["karnataka"] and states[0]["source"] == "geo_guard"
    u = make_user()
    store.set_attributes(u, {"state": "Kerala", "is_domicile_of_state": True}, source="profile")
    assert detail(u, s)["status"] == "ineligible"
    store.set_attributes(u, {"state": "Karnataka"}, source="profile")
    assert detail(u, s)["status"] == "eligible"


def test_state_exception_is_not_auto_enforced(ctx, fake_llm):
    text = "Residents of any state other than Kerala may apply."
    s = make_scheme("Except Kerala V12", eligibility=text)
    fake_llm.handlers["requirement_extraction"] = with_units(lambda p: _payload([
        _req("R1", text, "state", "neq", "kerala")]))
    row = _run(s)
    reqs = json.loads(row.requirements_json)
    assert not any(r.get("source") == "geo_guard" for r in reqs.values())


# --------------------------------------------------------------------------- ST11/12/14/30
def test_document_qualifier_is_not_lost(ctx, fake_llm):
    text = "Applicant must have a valid income certificate issued within the last six months."
    s = make_scheme("Janani Aid V13", eligibility=text)
    fake_llm.handlers["requirement_extraction"] = with_units(lambda p: _payload([
        _req("R1", text, "has_income_certificate")]))
    row = _run(s)
    r1 = json.loads(row.requirements_json)["R1"]
    assert r1["attribute"] == extraction.CONDITION_ATTR                # never reduced to "has an income certificate"
    u = make_user()
    store.set_attributes(u, {"has_income_certificate": True}, source="profile")
    d = detail(u, s)
    assert d["status"] == "possible" and "six months" in d["questionnaire"]["questions"][0]["text"]


def test_aadhaar_linkage_uses_specific_attribute(ctx, fake_llm):
    text = "Applicant must have a bank account linked to Aadhaar."
    s = make_scheme("Device Grant V14", eligibility=text)
    calls = {"n": 0}

    def ext(prompt):
        calls["n"] += 1
        return _payload([_req("R1", text, "has_bank_account" if calls["n"] == 1 else "aadhaar_bank_linked")])
    fake_llm.handlers["requirement_extraction"] = with_units(ext)
    fake_llm.handlers["requirement_correction"] = with_units(ext)
    row = _run(s)
    corr = [p for pur, p in fake_llm.calls if pur == "requirement_correction"]
    assert corr and "aadhaar_bank_linked" in corr[0]
    assert json.loads(row.requirements_json)["R1"]["attribute"] == "aadhaar_bank_linked"
    u = make_user()
    store.set_attributes(u, {"has_bank_account": True}, source="profile")
    assert detail(u, s)["status"] == "possible"                        # an unlinked account is not enough
    store.set_attributes(u, {"aadhaar_bank_linked": True}, source="questionnaire")
    assert detail(u, s)["status"] == "eligible"


# --------------------------------------------------------------------------- verbatim questions
def test_exclusion_condition_question_polarity(ctx):
    s = make_scheme("Exclusion V15")
    ai_set(s, [{"id": "R1", "description": "Government employees are excluded", "attribute": "__condition__",
                "operator": "is_true", "condition": True, "exclusion_form": True,
                "condition_text": "Government employees (central, state or PSU) are strictly excluded"}],
           {"op": "all", "items": ["R1"]})
    u = make_user()
    q = detail(u, s)["questionnaire"]["questions"][0]
    assert q["text"].startswith("Does this apply to you?")
    store.set_attributes(u, {q["attribute"]: True}, source="questionnaire")
    assert detail(u, s)["status"] == "ineligible"                      # Yes = the exclusion applies
    store.set_attributes(u, {q["attribute"]: False}, source="questionnaire")
    assert detail(u, s)["status"] == "eligible"


def test_verifier_rejection_converts_to_verbatim_question(ctx, fake_llm):
    text = "Annual family income must not exceed Rs. 3,00,000."
    s = make_scheme("Disputed V16", eligibility=text)
    fake_llm.handlers["requirement_extraction"] = with_units(lambda p: _payload([
        _req("R1", text, "annual_income", "lte", 300000)]))
    fake_llm.handlers["requirement_verification"] = _verifier([
        {"findings": [{"id": "R1", "verdict": "wrong", "problem": "family income, not personal income"}],
         "missing": [], "logic_ok": True}])
    row = _run(s)
    r1 = json.loads(row.requirements_json)["R1"]
    assert r1["attribute"] == extraction.CONDITION_ATTR and "family income" in r1["conversion_reason"]
    assert row.status == "ok"


# --------------------------------------------------------------------------- completeness accounting
def test_unaccounted_unit_makes_set_incomplete(ctx, fake_llm):
    s = make_scheme("Accounting V17", eligibility="Applicant must be a woman. Applicant must be a widow.")

    def ext(prompt):
        out = _payload([_req("R1", "Applicant must be a woman.", "gender", "eq", "female")])
        out["unit_status"] = {uid: "requirement" for uid in re.findall(r"\[(S\d+)\]\*", prompt)}
        return out
    fake_llm.handlers["requirement_extraction"] = ext
    # the independent verification finds the condition the extractor skipped: it is added verbatim
    fake_llm.handlers["requirement_verification"] = _verifier([
        {"findings": [], "missing": [{"quote": "Applicant must be a widow.", "relation": "and"}], "logic_ok": True}])
    row = _run(s)
    reqs = json.loads(row.requirements_json)
    assert any(r.get("source") == "verifier" and "widow" in r["condition_text"] for r in reqs.values())
    # without a verification, an uncited condition unit keeps the set incomplete
    s2 = make_scheme("Accounting V17b", eligibility="Applicant must be a woman. Applicant must be a widow.")
    fake_llm.handlers.pop("requirement_verification")
    fake_llm.fail.add("requirement_verification")
    row2 = _run(s2)
    assert row2.status == "incomplete" and json.loads(row2.notes_json)["unaccounted_units"]


def test_missing_unit_status_is_rejected_and_retried(ctx, fake_llm):
    s = make_scheme("Status V18", eligibility="Applicant must be a woman.")
    seen = []

    def ext(prompt):
        seen.append(prompt)
        out = _payload([_req("R1", "Applicant must be a woman.", "gender", "eq", "female")])
        if len(seen) == 1:
            out["unit_status"] = {}
        else:
            out["unit_status"] = {uid: "background" for uid in re.findall(r"\[(S\d+)\]\*", prompt)}
        return out
    fake_llm.handlers["requirement_extraction"] = ext
    row = _run(s)
    assert "unit_status is missing" in seen[1] and row.status == "ok"


def test_verification_unavailable_makes_set_incomplete(ctx, fake_llm):
    s = make_scheme("Unverified V19", eligibility="Applicant must be a woman.")
    fake_llm.handlers["requirement_extraction"] = with_units(lambda p: _payload([
        _req("R1", "Applicant must be a woman.", "gender", "eq", "female")]))
    fake_llm.fail.add("requirement_verification")
    row = _run(s)
    assert row.status == "incomplete"
    u = make_user()
    store.set_attributes(u, {"gender": "Female"}, source="profile")
    assert detail(u, s)["status"] == "possible"


def test_disputed_logic_makes_set_incomplete(ctx, fake_llm):
    s = make_scheme("Logic V20", eligibility="Applicant must be a woman or a widow.")
    fake_llm.handlers["requirement_extraction"] = with_units(lambda p: _payload([
        _req("R1", "Applicant must be a woman", "gender", "eq", "female"),
        _req("R2", "a widow", "marital_status", "eq", "widowed")], {"op": "all", "items": ["R1", "R2"]}))
    fake_llm.handlers["requirement_verification"] = _verifier([
        {"findings": [], "missing": [], "logic_ok": False, "logic_problem": "text says OR, logic says AND"}])
    row = _run(s)
    assert row.status == "incomplete"
    assert any("logic" in r for r in json.loads(row.notes_json)["incomplete_reasons"])


def test_every_requirement_is_traceable(ctx, fake_llm):
    s = make_scheme("Trace V21", eligibility="Applicant must be a woman. Annual family income must be below Rs. 2,50,000.")
    fake_llm.handlers["requirement_extraction"] = with_units(lambda p: _payload([
        _req("R1", "Applicant must be a woman.", "gender", "eq", "female"),
        _req("R2", "Annual family income must be below Rs. 2,50,000.", "annual_family_income", "lt", 250000)]))
    row = _run(s)
    notes = json.loads(row.notes_json)
    for r in json.loads(row.requirements_json).values():
        assert r["units"] and r["section"] == "eligibility" and r["evidence"]
    assert all(notes["unit_status"].get(u) for u in notes["unit_status"])
    assert notes["provenance"] and all(c["stage"] for c in notes["provenance"])


# --------------------------------------------------------------------------- provider chain
class _StubProvider(llm.Provider):
    def __init__(self, name, script, configured=True):
        super().__init__()
        self.name = name
        self._script = list(script)
        self._configured = configured
        self.tokens = []

    @property
    def model(self):
        return self.name + "-model"

    def configured(self):
        return self._configured

    def complete(self, system, prompt, *, temperature, max_tokens, timeout, images=None):
        self.tokens.append(max_tokens)
        step = self._script.pop(0) if self._script else '{"ok": true}'
        if isinstance(step, Exception):
            raise step
        return step


@pytest.fixture()
def real_chain(monkeypatch):
    monkeypatch.setattr(llm, "_test_responder", None)
    monkeypatch.setattr(llm.time, "sleep", lambda s: None)
    monkeypatch.delenv("YM_LLM_ORDER", raising=False)
    return monkeypatch


def test_provider_chain_order_and_fallthrough(real_chain):
    from pydantic import BaseModel

    class Out(BaseModel):
        ok: bool
    nv = _StubProvider("nvidia", [llm._TransientError("503", "server_error")] * 5)
    ge = _StubProvider("gemini", [llm._AuthError("API key not valid")])
    an = _StubProvider("anthropic", [], configured=False)
    alt = _StubProvider("nvidia_alt", ['{"ok": true}'])
    real_chain.setattr(llm, "_PROVIDERS", {"nvidia": nv, "gemini": ge, "anthropic": an, "nvidia_alt": alt})
    assert llm.DEFAULT_ORDER.split(",") == ["nvidia", "gemini", "anthropic", "nvidia_alt"]
    res = llm.generate_json(system="s", prompt="p", schema=Out, purpose="t")
    assert res.provider == "nvidia_alt" and res.data.ok is True
    assert any("server_error" in e for e in res.errors) and any("auth_error" in e for e in res.errors)
    assert an.tokens == []                                         # Claude tier skipped without credentials
    assert ge.circuit.is_open()                                    # bad key: provider paused


def test_provider_chain_truncation_raises_budget(real_chain):
    from pydantic import BaseModel

    class Out(BaseModel):
        ok: bool
    nv = _StubProvider("nvidia", [llm._Truncated("length"), '{"ok": true}'])
    real_chain.setattr(llm, "_PROVIDERS", {"nvidia": nv})
    real_chain.setenv("YM_LLM_ORDER", "nvidia")
    res = llm.generate_json(system="s", prompt="p", schema=Out, purpose="t", max_tokens=8000)
    assert res.provider == "nvidia" and nv.tokens[1] > nv.tokens[0]
    assert any("truncated" in e for e in res.errors)


def test_provider_chain_invalid_output_is_a_failure_not_a_deferral(real_chain):
    from pydantic import BaseModel

    class Out(BaseModel):
        ok: bool
    nv = _StubProvider("nvidia", ["not json", "still not json", "nope"])
    real_chain.setattr(llm, "_PROVIDERS", {"nvidia": nv})
    real_chain.setenv("YM_LLM_ORDER", "nvidia")
    with pytest.raises(llm.LLMUnavailable) as e:
        llm.generate_json(system="s", prompt="p", schema=Out, purpose="t")
    assert "invalid output" in str(e.value)


def test_claude_provider_requires_credentials(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)
    p = llm.AnthropicProvider()
    assert p.configured() is False and p.model == "claude-opus-5-5"
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-not-a-real-key")
    assert p.configured() is True


# --------------------------------------------------------------------------- iteration-1 findings
def test_course_level_is_not_reduced_to_studying(ctx, fake_llm):
    text = "Applicant must be currently enrolled in a Postgraduate course."
    s = make_scheme("PG Scholarship V22", eligibility=text)
    fake_llm.handlers["requirement_extraction"] = with_units(lambda p: _payload([
        _req("R1", text, "education_status", "eq", "pursuing")]))
    row = _run(s)
    corr = [p for pur, p in fake_llm.calls if pur == "requirement_correction"]
    assert corr and "cannot express it" in corr[0]
    r1 = json.loads(row.requirements_json)["R1"]
    assert r1["attribute"] == extraction.CONDITION_ATTR          # never "any student" for a PG-only scheme
    u = make_user()
    store.set_attributes(u, {"education_status": "pursuing"}, source="profile")
    assert detail(u, s)["status"] == "possible"


def test_uncited_condition_unit_is_asked_verbatim(ctx, fake_llm):
    s = make_scheme("Panchayat V23", eligibility="Applicant must be a woman. Applicant must submit a local "
                                                  "panchayat recommendation.")

    def ext(prompt):
        out = _payload([_req("R1", "Applicant must be a woman.", "gender", "eq", "female")])
        out["unit_status"] = {uid: "requirement" for uid in re.findall(r"\[(S\d+)\]\*", prompt)}
        return out
    fake_llm.handlers["requirement_extraction"] = ext
    row = _run(s)
    reqs = json.loads(row.requirements_json)
    added = [r for r in reqs.values() if r.get("source") == "unit_coverage"]
    assert row.status == "ok" and added and "panchayat recommendation" in added[0]["condition_text"]
    u = make_user()
    store.set_attributes(u, {"gender": "Female"}, source="profile")
    assert detail(u, s)["status"] == "possible"                   # the recommendation is still asked


def test_uncited_alternative_unit_keeps_set_incomplete(ctx, fake_llm):
    s = make_scheme("Alternative V24", eligibility="Applicant must be a farmer. Alternatively, a fisher may apply.")

    def ext(prompt):
        out = _payload([_req("R1", "Applicant must be a farmer.", "is_farmer")])
        out["unit_status"] = {uid: "requirement" for uid in re.findall(r"\[(S\d+)\]\*", prompt)}
        return out
    fake_llm.handlers["requirement_extraction"] = ext
    row = _run(s)
    assert row.status == "incomplete"                              # never AND-ed in, never dropped


def test_hectare_limit_is_converted_exactly(ctx, fake_llm):
    text = "Applicant must not own agricultural land exceeding 2 hectares."
    s = make_scheme("Exact Hectare V25", eligibility="Applicant must be a farmer. " + text)
    fake_llm.handlers["requirement_extraction"] = with_units(lambda p: _payload([
        _req("R1", "Applicant must be a farmer.", "is_farmer"),
        _req("R2", text, "land_size_acres", "lte", 4.94)]))
    row = _run(s)
    r2 = json.loads(row.requirements_json)["R2"]
    assert abs(r2["value"] - 2 * 2.47105) < 1e-6
    u = make_user()
    store.set_attributes(u, {"is_farmer": True, "land_size_acres": 2 * 2.47105}, source="profile")
    assert detail(u, s)["status"] == "eligible"                    # exactly 2 hectares is allowed


# --------------------------------------------------------------------------- iteration-2 findings (extended benchmark)
_XT24 = ("The annual family income must not exceed Rs. 3,00,000. "
         "This ceiling shall not apply where the father died in service as a battle casualty.")


def _battle_payload(variant):
    inc = _req("R1", "The annual family income must not exceed Rs. 3,00,000.", "annual_family_income", "lte", 300000)
    if variant == "bad":
        # the stress-test failure: the exception written as a negated alternative (false ELIGIBLE for everyone)
        r2 = _req("R2", "This ceiling shall not apply where the father died in service as a battle casualty.",
                  "x_father_died_in_service_as_battle_casualty_v26", rule="must_not",
                  new_attribute={"label": "Father died in service as a battle casualty", "data_type": "bool",
                                 "question": "Did your father die in service as a battle casualty?"})
    else:
        r2 = _req("R2", "This ceiling shall not apply where the father died in service as a battle casualty.",
                  "x_father_died_in_service_as_battle_casualty_v26",
                  new_attribute={"label": "Father died in service as a battle casualty", "data_type": "bool",
                                 "question": "Did your father die in service as a battle casualty?"})
    return _payload([inc, r2], {"op": "any", "items": ["R1", "R2"]})


def test_negated_exception_never_produces_eligibility(ctx, fake_llm):
    s = make_scheme("Battle Casualty V26", eligibility=_XT24)
    fake_llm.handlers["requirement_extraction"] = with_units(lambda p: _battle_payload("bad"))
    fake_llm.handlers["requirement_correction"] = with_units(lambda p: _battle_payload("bad"))   # the model insists
    row = _run(s)
    corr = [p for pur, p in fake_llm.calls if pur == "requirement_correction"]
    assert corr and "is an EXCEPTION" in corr[0]
    assert row.status == "incomplete"                               # unresolved, never decisive
    u = make_user()
    store.set_attributes(u, {"annual_family_income": 900000}, source="profile")
    store.set_attributes(u, {"x_father_died_in_service_as_battle_casualty_v26": False}, source="questionnaire")
    assert detail(u, s)["status"] != "eligible"                     # the stress-test false ELIGIBLE is impossible


def test_corrected_exception_decides_correctly(ctx, fake_llm):
    s = make_scheme("Battle Casualty V27", eligibility=_XT24)
    calls = {"n": 0}

    def ext(p):
        calls["n"] += 1
        return _battle_payload("bad" if calls["n"] == 1 else "good")
    fake_llm.handlers["requirement_extraction"] = with_units(ext)
    fake_llm.handlers["requirement_correction"] = with_units(ext)
    row = _run(s)
    assert row.status == "ok"
    u = make_user()
    store.set_attributes(u, {"annual_family_income": 900000}, source="profile")
    store.set_attributes(u, {"x_father_died_in_service_as_battle_casualty_v26": False}, source="questionnaire")
    assert detail(u, s)["status"] == "ineligible"
    store.set_attributes(u, {"x_father_died_in_service_as_battle_casualty_v26": True}, source="questionnaire")
    assert detail(u, s)["status"] == "eligible"                     # the exception removes the ceiling


def test_fathers_domicile_is_not_the_applicants_residence(ctx, fake_llm):
    text = "The applicant's father must have been a domicile of Punjab at the time of his enrolment in the Armed Forces."
    s = make_scheme("Ex-servicemen Wards V28", eligibility=text)
    fake_llm.handlers["requirement_extraction"] = with_units(lambda p: _payload([
        _req("R1", text, "x_father_was_punjab_domicile_at_enrolment_v28", subject="parent",
             new_attribute={"label": "Father was a domicile of Punjab at enrolment", "data_type": "bool",
                            "question": "Was your father a domicile of Punjab when he enrolled in the Armed Forces?"})]))
    row = _run(s)
    assert not any(r["attribute"] == "state" for r in json.loads(row.requirements_json).values())


def test_hard_rule_breach_is_salvaged_not_failed(ctx, fake_llm):
    s = make_scheme("Salvage V29", eligibility="Applicant must be a woman. Applicant must hold a fishing permit.")
    bad = _payload([_req("R1", "Applicant must be a woman.", "gender", "eq", "female"),
                    _req("R2", "Applicant must hold a fishing permit.", "x_undefined_permit_attribute_v29")])
    fake_llm.handlers["requirement_extraction"] = with_units(lambda p: bad)       # unknown attribute, every time
    fake_llm.handlers["requirement_extraction_salvage"] = with_units(lambda p: bad)
    row = _run(s)
    reqs = json.loads(row.requirements_json)
    assert row.status == "ok" and reqs["R2"]["attribute"] == extraction.CONDITION_ATTR
    assert reqs["R1"]["attribute"] == "gender"


def test_document_unit_in_eligibility_is_asked_verbatim(ctx, fake_llm):
    s = make_scheme("Docs V30", eligibility="Applicant must be a woman. Applicant must submit a local panchayat "
                                             "recommendation.")

    def ext(prompt):
        out = _payload([_req("R1", "Applicant must be a woman.", "gender", "eq", "female")])
        units = re.findall(r"\[(S\d+)\]\* (.*)", prompt)
        out["unit_status"] = {uid: ("document" if "panchayat" in t else "requirement") for uid, t in units}
        return out
    fake_llm.handlers["requirement_extraction"] = ext
    row = _run(s)
    assert any("panchayat" in r["condition_text"] for r in json.loads(row.requirements_json).values())


def test_preferences_are_not_in_the_logic_tree(ctx, fake_llm):
    s = make_scheme("Preference V31", eligibility="Applicant must be a farmer. Preference will be given to women.")
    fake_llm.handlers["requirement_extraction"] = with_units(lambda p: _payload([
        _req("R1", "Applicant must be a farmer.", "is_farmer"),
        _req("R2", "Preference will be given to women.", "gender", "eq", "female", mandatory=False)]))
    row = _run(s)
    assert "R2" not in json.dumps(json.loads(row.logic_json))
    u = make_user()
    store.set_attributes(u, {"is_farmer": True, "gender": "Male"}, source="profile")
    assert detail(u, s)["status"] == "eligible"


def test_required_document_gates_eligibility_but_conditional_one_does_not(ctx, fake_llm):
    s = make_scheme("PAN Scheme V32", eligibility="Applicant must be a farmer.")
    s.documents_required = "Valid PAN card, Caste certificate (if SC/ST)"
    M.db.session.commit()

    def ext(prompt):
        out = _payload([_req("R1", "Applicant must be a farmer.", "is_farmer")])
        out["documents"] = [{"name": "Valid PAN card", "mandatory": True},
                            {"name": "Caste certificate (if SC/ST)", "mandatory": True}]
        return out
    fake_llm.handlers["requirement_extraction"] = with_units(ext)
    row = _run(s)
    reqs = json.loads(row.requirements_json)
    assert reqs["DOC_has_pan_card"]["acquirable"] is True
    assert not any(r["attribute"] == "has_caste_certificate" for r in reqs.values())
    u = make_user()
    store.set_attributes(u, {"is_farmer": True}, source="profile")
    d = detail(u, s)
    assert d["status"] == "possible" and d["questionnaire"]["questions"][0]["attribute"] == "has_pan_card"
    store.set_attributes(u, {"has_pan_card": False}, source="questionnaire")
    d = detail(u, s)
    assert d["status"] == "ineligible" and d["blocking"][0]["acquirable"] is True    # obtainable: shown as such
    store.set_attributes(u, {"has_pan_card": True}, source="questionnaire")
    assert detail(u, s)["status"] == "eligible"


def test_applies_when_definition_is_not_a_condition_for_everyone(ctx, fake_llm):
    text = ("The FPO must have a minimum of 300 shareholder members. In the case of FPOs operating in hilly areas, "
            "the minimum is 100 shareholder members.")
    s = make_scheme("FPO Grant V33", eligibility=text)
    hilly = {"label": "FPO operates in hilly areas", "data_type": "bool",
             "question": "Does your FPO operate in hilly areas?"}
    members = {"label": "Number of FPO shareholder members", "data_type": "int",
               "question": "How many shareholder members does your FPO have?"}

    def ext(prompt):
        return _payload([
            _req("R1", "The FPO must have a minimum of 300 shareholder members.", "x_fpo_members_v33", "gte", 300,
                 new_attribute=members, applies_when={"attribute": "x_fpo_hilly_v33", "operator": "is_false"}),
            _req("R2", "In the case of FPOs operating in hilly areas, the minimum is 100 shareholder members.",
                 "x_fpo_members_v33", "gte", 100, applies_when={"attribute": "x_fpo_hilly_v33", "operator": "is_true"}),
            # the helper requirement that only DEFINES the hilly fact; deliberately outside the logic tree
            _req("R3", "FPOs operating in hilly areas", "x_fpo_hilly_v33", new_attribute=hilly)],
            {"op": "any", "items": ["R1", "R2"]})
    fake_llm.handlers["requirement_extraction"] = with_units(ext)
    row = _run(s)
    reqs = json.loads(row.requirements_json)
    assert "R3" not in reqs and "R3" not in json.dumps(json.loads(row.logic_json))
    u = make_user()
    store.set_attributes(u, {"x_fpo_hilly_v33": False, "x_fpo_members_v33": 350}, source="questionnaire")
    assert detail(u, s)["status"] == "eligible"          # plains FPO with 350 members: not required to be hilly
    store.set_attributes(u, {"x_fpo_members_v33": 150}, source="questionnaire")
    assert detail(u, s)["status"] == "ineligible"
    store.set_attributes(u, {"x_fpo_hilly_v33": True}, source="questionnaire")
    assert detail(u, s)["status"] == "eligible"          # hilly FPO: 100 is enough


def test_organisation_qualifier_is_not_reduced_to_being_an_organisation(ctx, fake_llm):
    text = "The applicant should be a registered NGO engaged in the welfare of Scheduled Tribes."
    s = make_scheme("NGO Grant V34", eligibility=text)
    fake_llm.handlers["requirement_extraction"] = with_units(lambda p: _payload([
        _req("R1", text, "applies_as_organisation")]))
    row = _run(s)
    corr = [p for pur, p in fake_llm.calls if pur == "requirement_correction"]
    assert corr and "only means applying for an organisation" in corr[0]
    r1 = json.loads(row.requirements_json)["R1"]
    assert r1["attribute"] == extraction.CONDITION_ATTR             # any NGO would otherwise pass


def test_condition_wording_in_process_unit_is_sent_back(ctx, fake_llm):
    s = make_scheme("Family ID V35", eligibility="Applicant must be a construction worker.")
    s.application_process = "If you have a family ID, then only you can move to the next step for registration."
    M.db.session.commit()

    def ext(prompt):
        out = _payload([_req("R1", "Applicant must be a construction worker.", "is_construction_worker")])
        units = re.findall(r"\[(S\d+)\]\* (.*)", prompt)
        out["unit_status"] = {uid: ("process" if "family ID" in t else "requirement") for uid, t in units}
        return out
    fake_llm.handlers["requirement_extraction"] = ext
    _run(s)
    corr = [p for pur, p in fake_llm.calls if pur == "requirement_correction"]
    assert corr and "reads like a condition" in corr[0]


def test_extraction_deciding_organisation_gets_no_extra_org_question(ctx):
    s = make_scheme("Individuals Only V36")
    ai_set(s, [{"id": "R1", "description": "Applicant must be an individual", "attribute": "applies_as_organisation",
                "operator": "is_false"}], {"op": "all", "items": ["R1"]},
           notes={"complete": True, "beneficiary_type": "organisation", "admin": []})
    u = make_user()
    store.set_attributes(u, {"applies_as_organisation": False}, source="questionnaire")
    assert detail(u, s)["status"] == "eligible"                     # no contradictory "must be an organisation"


def test_non_governmental_is_not_a_negated_label():
    from ymcore import guards as G
    assert G.negative_label_problem("Registered non-governmental organisation", "Is it a registered NGO?") is None
    assert G.negative_label_problem("Implements projects without passing grants", "Does it?") is None
    assert G.negative_label_problem("Not convicted of fraud", "Have you not been convicted?") is not None


def test_document_with_alternatives_is_not_a_single_gate(ctx, fake_llm):
    s = make_scheme("Docs Alt V37", eligibility="Applicant must be a woman.")
    s.documents_required = "Caste certificate or BPL card"
    M.db.session.commit()

    def ext(prompt):
        out = _payload([_req("R1", "Applicant must be a woman.", "gender", "eq", "female")])
        out["documents"] = [{"name": "Caste certificate or BPL card", "mandatory": True}]
        return out
    fake_llm.handlers["requirement_extraction"] = with_units(ext)
    row = _run(s)
    assert not any(r["attribute"] == "has_caste_certificate" for r in json.loads(row.requirements_json).values())
