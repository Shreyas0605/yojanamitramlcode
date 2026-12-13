"""
End-to-end and unit tests for the ymcore eligibility engine.

Scenario map (requirement -> tests):
 1 profile creation/editing ............ test_profile_put_get_partial_and_persistent
 2 permanent storage of every field .... test_every_column_attribute_roundtrips, test_profile_put_get_partial_and_persistent
 3 conditional question handling ....... test_profile_dependency_invalidation, test_questionnaire_dependency_show_if
 4 inference from existing attributes .. test_derivations_avoid_redundant_questions
 5 scheme requirement extraction ....... test_extraction_validation_and_evidence, test_extraction_rejects_double_negative_and_subject_misuse
 6 deterministic evaluation ............ test_structured_conversion_and_operators, test_three_valued_logic
 7 contextual (LLM) evaluation ......... test_inference_requires_evidence_and_expires
 8 three-way classification ............ test_classification_rules
 9 questionnaire generation ............ test_questionnaire_only_relevant_unknowns
10 cross-scheme deduplication .......... test_cross_scheme_dedup_and_reuse
11 permanent storage of answers ........ test_cross_scheme_dedup_and_reuse
12 reuse in future schemes ............. test_answer_reused_for_new_scheme
13 dynamic readiness audit ............. test_matches_always_use_latest_data
14 reclassification after answers ...... test_cross_scheme_dedup_and_reuse
15 conflicting / outdated information .. test_conflicts_and_staleness
16 multi-user isolation ................ test_user_isolation
17 LLM failure & recovery .............. test_llm_failure_is_never_fail_open
18 Instant Strict Audit integration .... test_strict_audit_uses_profile_and_saves_answers
 + answer sheets (OMR) ................. test_sheet_generation_and_scan_mapping, test_sheet_security_and_code_checks
 + legacy endpoints safety ............. test_legacy_endpoints_are_safe
 + semantic consolidation .............. test_semantic_consolidation_merges_equivalent_attributes
"""
import json
import uuid
from datetime import datetime, timedelta
from pathlib import Path

import pytest
from werkzeug.security import generate_password_hash

from ymcore import attributes as A
from ymcore import extraction, logic, pipeline, questionnaire, sheets, store
from ymcore.attributes import REGISTRY, STATIC
from ymcore.models import M


# --------------------------------------------------------------------------- helpers
def make_user(name="Test User"):
    email = f"u{uuid.uuid4().hex[:10]}@example.com"
    u = M.User(name=name, email=email, password_hash=generate_password_hash("pw123456"))
    M.db.session.add(u)
    M.db.session.commit()
    u._pw = "pw123456"
    return u


def make_scheme(name, eligibility="", description="A welfare scheme.", conditions=(), **extra):
    s = M.Scheme(name=name, description=description, eligibility=eligibility, category=extra.get("category", "Test"),
                 is_active=True)
    M.db.session.add(s)
    M.db.session.flush()
    for i, (field, op, value, ctype, frag) in enumerate(conditions):
        M.db.session.add(M.Condition(id=str(uuid.uuid4()), scheme_id=s.id, field=field, operator=op,
                                     value=json.dumps(value) if not isinstance(value, str) or not value.startswith("RAW:") else value[4:],
                                     condition_type=ctype, confidence=1.0, source_fragment=frag, source="test"))
    M.db.session.commit()
    pipeline.INDEX.invalidate()
    return s


def creds(u):
    """Plain credentials that stay valid outside the app context (ORM objects detach)."""
    from types import SimpleNamespace
    return SimpleNamespace(id=u.id, email=u.email, _pw=u._pw)


def login(client, user):
    r = client.post("/api/login", json={"email": user.email, "password": user._pw})
    assert r.status_code == 200, r.get_json()
    return client


def ai_set(scheme, requirements, logic_tree, review=(), documents=(), summary="Scheme summary.", notes=None):
    """Persist a reviewed requirement set as the extractor would (used to test evaluation independently)."""
    conds = M.Condition.query.filter_by(scheme_id=scheme.id).all()
    reqs = {}
    for r in requirements:
        r = dict(r)
        r.setdefault("kind", "inclusion"); r.setdefault("negate", False); r.setdefault("mandatory", True)
        r.setdefault("source", "ai"); r.setdefault("structured_ids", []); r.setdefault("user_answerable", True)
        r.setdefault("askable", True); r.setdefault("evidence", "quote"); r.setdefault("category", "other")
        r.setdefault("applies_when", None); r.setdefault("value", None)
        reqs[r["id"]] = r
    row = M.SchemeRequirementSet(scheme_id=scheme.id, text_hash=extraction.text_hash(scheme, conds), status="ok",
                                 requirements_json=json.dumps(reqs), logic_json=json.dumps(logic_tree),
                                 documents_json=json.dumps(list(documents)), review_json=json.dumps(list(review)),
                                 notes_json=json.dumps(notes or {"complete": True, "admin": []}), summary=summary,
                                 provider="test", model="test")
    M.db.session.add(row)
    M.db.session.commit()
    pipeline.INDEX.invalidate()
    return row


def detail(user, scheme):
    return pipeline.scheme_detail(user, scheme.id, analyse=False)


def define_dynamic(attr_id, label, question, data_type="bool"):
    d = M.AttributeDefinition(id=attr_id, label=label, data_type=data_type, question=question, options_json="[]")
    M.db.session.add(d)
    M.db.session.commit()
    store.refresh_registry(force=True)


# --------------------------------------------------------------------------- 1, 2
def test_profile_put_get_partial_and_persistent(flask_app):
    with flask_app.app_context():
        u = creds(make_user())
    c = login(flask_app.test_client(), u)
    r = c.put("/api/v2/profile", json={"attributes": {
        "date_of_birth": "2003-08-20", "gender": "Female", "state": "Karnataka", "annual_family_income": "2,40,000",
        "social_category": "OBC-II", "documents_available": ["Aadhaar Card", "Ration Card"], "current_course": "  B.Com  ",
        "education_status": "Currently Studying", "is_citizen": "yes"}})
    assert r.status_code == 200, r.get_json()
    p = c.get("/api/v2/profile").get_json()["attributes"]
    assert p["annual_family_income"]["value"] == 240000
    assert p["social_category"]["value"] == "obc_ii"
    assert p["current_course"]["value"] == "B.Com"
    assert p["documents_available"]["value"] == ["aadhaar", "ration_card"]
    assert p["age"]["kind"] == "derived"
    # partial update must not touch other fields
    c.put("/api/v2/profile", json={"attributes": {"state": "Kerala"}})
    p2 = c.get("/api/v2/profile").get_json()["attributes"]
    assert p2["state"]["value"] == "kerala" and p2["annual_family_income"]["value"] == 240000
    # explicit null clears; invalid input is rejected atomically
    bad = c.put("/api/v2/profile", json={"attributes": {"gender": "Male", "annual_family_income": "lots"}})
    assert bad.status_code == 400 and "annual_family_income" in bad.get_json()["errors"]
    assert c.get("/api/v2/profile").get_json()["attributes"]["gender"]["value"] == "female"
    c.put("/api/v2/profile", json={"attributes": {"current_course": None}})
    assert "current_course" not in c.get("/api/v2/profile").get_json()["attributes"]
    # survives logout / login (new session) and mirrors to the legacy column
    c.get("/api/logout")
    assert c.get("/api/v2/profile").status_code == 401
    c2 = login(flask_app.test_client(), u)
    assert c2.get("/api/v2/profile").get_json()["attributes"]["state"]["value"] == "kerala"
    with flask_app.app_context():
        assert M.User.query.get(u.id).state == "Kerala"
        hist = [h["reason"] for h in store.history(M.User.query.get(u.id))]
        assert "updated" in hist and "cleared" in hist


def test_every_column_attribute_roundtrips():
    for a in STATIC.values():
        if not a.codec:
            continue
        samples = []
        if a.type == A.BOOL:
            samples = [True, False]
        elif a.type in (A.ENUM,):
            samples = a.option_values()
        elif a.type == A.MULTI:
            samples = [a.option_values()[:2]]
        elif a.type == A.INT:
            samples = [int(a.min or 0) + 1]
        elif a.type == A.FLOAT:
            samples = [2.5]
        elif a.type == A.DATE:
            samples = ["2001-02-03"]
        elif a.type == A.TEXT:
            samples = ["Bengaluru Urban"]
        for v in samples:
            assert A.decode_column(a, A.encode_column(a, v)) == v, (a.id, v)


# --------------------------------------------------------------------------- 3
def test_profile_dependency_invalidation(flask_app):
    with flask_app.app_context():
        u = make_user()
        store.set_attributes(u, {"marital_status": "Married", "num_children": 2, "num_daughters": 1,
                                 "has_ration_card": True, "ration_card_type": "BPL", "is_disabled": True,
                                 "disability_percentage": 60, "owns_agricultural_land": True, "land_size_acres": 3},
                             source="profile")
        r = store.set_attributes(u, {"marital_status": "Single", "has_ration_card": False, "is_disabled": False,
                                     "owns_agricultural_land": False}, source="profile")
        assert set(r["invalidated"]) >= {"num_children", "num_daughters", "ration_card_type",
                                         "disability_percentage", "land_size_acres"}
        snap = store.snapshot(u)
        assert snap.get("ration_card_type").kind == "not_applicable"
        assert snap.get("land_size_acres").value == 0.0
        assert snap.get("num_children").value == 0       # the form hides child counts for a Single profile
        # questionnaire answers about children are NOT wiped by the profile-form rule
        store.set_attributes(u, {"num_daughters": 1}, source="questionnaire")
        store.set_attributes(u, {"marital_status": "Single"}, source="profile")
        assert store.snapshot(u).get("num_daughters").value == 1


# --------------------------------------------------------------------------- 4
def test_derivations_avoid_redundant_questions(flask_app):
    with flask_app.app_context():
        u = make_user()
        store.set_attributes(u, {"date_of_birth": "2004-01-10", "marital_status": "Single", "gender": "Male",
                                 "education_status": "Currently Studying", "occupation": "Student",
                                 "ration_card_type": "BPL", "has_ration_card": True,
                                 "documents_available": ["Bank Passbook"]}, source="profile")
        s = make_scheme("Youth Skill Grant T4", conditions=[
            ("age", "gte", 18.0, "hard", "aged 18"), ("age", "lte", 25.0, "hard", "to 25"),
            ("marital_status", "eq", "unmarried", "hard", "unmarried"), ("is_student", "eq", True, "hard", "students"),
            ("is_bpl", "eq", True, "hard", "BPL families"), ("has_bank_account", "eq", True, "hard", "bank account")])
        d = detail(u, s)
        assert d["status"] == "possible" and d["reason_code"] == "full_review_pending"   # not reviewed yet
        assert d["questionnaire"]["questions"] == []        # nothing to ask: everything derivable
        assert all(r["status"] == "met" for r in d["requirements"])


# --------------------------------------------------------------------------- 5
_SCHEME_TEXT = ("The applicant must be a permanent resident of Goa. Applicants must be aged between 18 and 35 years. "
                "The annual family income should not exceed Rs. 3 lakh. Government employees are not eligible. "
                "The applicant must hold a valid registration with the Goa Khadi and Village Industries Board.")


def with_units(fn):
    """Wrap an extraction payload builder: give every candidate unit (marked * in the prompt) an explicit
    status, as the v3 schema requires. Units cited by a requirement are re-marked 'requirement'."""
    import re as _re

    def handler(prompt):
        out = fn(prompt) if callable(fn) else fn
        out = dict(out)
        if "unit_status" not in out:
            out["unit_status"] = {m: "background" for m in _re.findall(r"\[(S\d+)\]\*", prompt)}
        return out
    return handler


def _extraction_payload(cid_age, evidence_age="aged between 18 and 35 years"):
    return {
        "summary": "Support for young Goan artisans.", "beneficiary_type": "individual",
        "requirements": [
            {"id": "R1", "description": "Must live in Goa", "category": "domicile", "rule": "must", "subject": "applicant",
             "attribute": "state", "operator": "eq", "value": "Goa", "evidence": "a permanent resident of Goa"},
            {"id": "R2", "description": "Age 18-35", "category": "age", "rule": "must", "subject": "applicant",
             "attribute": "age", "operator": "between", "value": [18, 35], "evidence": evidence_age,
             "structured_condition_ids": [cid_age]},
            {"id": "R3", "description": "Family income up to 3 lakh", "category": "income", "rule": "must",
             "subject": "household", "attribute": "annual_family_income", "operator": "lte", "value": 300000,
             "evidence": "annual family income should not exceed Rs. 3 lakh"},
            {"id": "R4", "description": "Not a government employee", "category": "occupation", "kind": "exclusion",
             "rule": "must_not", "subject": "applicant", "attribute": "is_government_employee", "operator": "is_true",
             "evidence": "Government employees are not eligible"},
            {"id": "R5", "description": "Registered with the Goa KVIB", "category": "certification", "rule": "must",
             "subject": "applicant", "attribute": "x_registered_with_khadi_board", "operator": "is_true",
             "evidence": "valid registration with the Goa Khadi and Village Industries Board",
             "new_attribute": {"label": "Registered with the State Khadi & Village Industries Board", "data_type": "bool",
                               "question": "Are you registered with your State Khadi and Village Industries Board?"}},
        ],
        "logic": {"op": "and", "items": ["R1", {"req": "R2"}, "R3", "R4", "R5"]},
        "structured_review": [{"condition_id": cid_age, "verdict": "supported", "evidence": "aged between 18 and 35 years"}],
        "documents": [{"name": "Income certificate", "mandatory": True}],
        "administrative_notes": [],
    }


def test_extraction_validation_and_evidence(ctx, fake_llm):
    s = make_scheme("Goa Artisan Grant T5", eligibility=_SCHEME_TEXT,
                    conditions=[("age", "gte", 18.0, "hard", "aged between 18 and 35 years")])
    cid = str(M.Condition.query.filter_by(scheme_id=s.id).first().id)
    fake_llm.handlers["requirement_extraction"] = with_units(lambda p: _extraction_payload(cid))
    row = extraction.run_extraction(s, M.Condition.query.filter_by(scheme_id=s.id).all())
    assert row.status == "ok"
    reqs = json.loads(row.requirements_json)
    assert reqs["R1"]["value"] == "goa" and reqs["R4"]["negate"] is True
    assert REGISTRY.get("x_registered_with_khadi_board") is not None          # dynamic attribute created
    assert json.loads(row.notes_json)["complete"] is True
    # invented evidence -> requirement dropped and set marked incomplete (never silently trusted)
    s2 = make_scheme("Goa Artisan Grant T5b", eligibility=_SCHEME_TEXT,
                     conditions=[("age", "gte", 18.0, "hard", "aged between 18 and 35 years")])
    cid2 = str(M.Condition.query.filter_by(scheme_id=s2.id).first().id)
    fake_llm.handlers["requirement_extraction"] = with_units(
        lambda p: _extraction_payload(cid2, evidence_age="must be a young person of good character"))
    row2 = extraction.run_extraction(s2, M.Condition.query.filter_by(scheme_id=s2.id).all())
    notes = json.loads(row2.notes_json)
    # an untraceable requirement is never trusted: the set is stored INCOMPLETE (never decisive)
    assert row2.status == "incomplete" and notes["complete"] is False
    assert "R2" not in json.loads(row2.requirements_json)
    assert any(d["id"] == "R2" for d in notes["dropped"])
    assert fake_llm.count("requirement_correction") >= 1          # a correction round with the exact problem
    assert any("not an exact quote" in p for pur, p in fake_llm.calls if pur == "requirement_correction")


def test_extraction_rejects_double_negative_and_subject_misuse(ctx, fake_llm):
    s = make_scheme("Girl Savings T5c", eligibility="The account can be opened for a girl child below 10 years of age.")
    bad = {"summary": "Savings for girls.", "requirements": [
        {"id": "R1", "description": "Girl below 10", "rule": "must", "subject": "child", "attribute": "age",
         "operator": "lt", "value": 10, "evidence": "girl child below 10 years of age"},
        {"id": "R2", "description": "not NRI", "rule": "must_not", "subject": "applicant", "attribute": "has_aadhaar",
         "operator": "is_false", "evidence": "girl child below 10 years"}], "logic": {"op": "all", "items": ["R1", "R2"]}}
    good = {"summary": "Savings for girls.", "requirements": [
        {"id": "R1", "description": "Has a daughter below 10", "rule": "must", "subject": "child",
         "attribute": "x_has_daughter_below_10_years", "operator": "is_true", "evidence": "girl child below 10 years of age",
         "new_attribute": {"label": "Has a daughter below 10 years of age", "data_type": "bool",
                           "question": "Do you have a daughter who is below 10 years of age?"}}],
        "logic": {"op": "all", "items": ["R1"]}}
    seen = []

    def handler(prompt):
        seen.append(prompt)
        return bad if len(seen) == 1 else good
    fake_llm.handlers["requirement_extraction"] = with_units(handler)
    row = extraction.run_extraction(s, [])
    assert row.status == "ok"
    assert "double negative" in seen[1] and "describes the applicant" in seen[1]
    u = make_user()
    store.set_attributes(u, {"date_of_birth": "1990-01-01"}, source="profile")
    d = detail(u, s)
    assert d["status"] == "possible"   # parent's own age is NOT used against them
    assert [q["attribute"] for q in d["questionnaire"]["questions"]] == ["x_has_daughter_below_10_years"]


# --------------------------------------------------------------------------- 6
def test_structured_conversion_and_operators(ctx):
    from ymcore.structured import build_structured

    class C:
        def __init__(self, field, op, value, ctype="hard", frag="x"):
            self.id, self.field, self.operator, self.value = uuid.uuid4().hex, field, op, value
            self.condition_type, self.source_fragment = ctype, frag
    st = build_structured(1, [C("state", "eq", '"Gujarat"'), C("state", "eq", '"Goa"'), C("age", "gt", "18.0"),
                              C("age", "lt", "60.0"), C("category", "one_of", '["SC", "ST", "EWS"]'),
                              C("gender", "one_of", '["male", "female"]'), C("occupation", "eq", '"Micro Enterprise"'),
                              C("is_disabled", "eq", "true", "soft"), C("education_level", "gte", '"Class 10"'),
                              C("state", "eq", '"All India"')])
    reqs = st["requirements"]
    by_attr = {}
    for r in reqs.values():
        by_attr.setdefault(r["attribute"], []).append(r)
    assert {v for r in by_attr["state"] for v in (r["value"] if isinstance(r["value"], list) else [r["value"]])} == {"gujarat", "goa"}
    assert {r["operator"] for r in by_attr["age"]} == {"gt", "lt"}
    assert "gender" not in by_attr                              # male+female == no restriction
    assert by_attr["occupation"][0]["needs_review"] and not by_attr["occupation"][0]["askable"]
    assert by_attr["is_disabled"][0]["mandatory"] is False      # soft -> preference only
    assert by_attr["education_level"][0]["value"] == "secondary"
    # OR semantics within a field, AND across fields
    facts = {"state": "goa", "age": 30, "social_category": "obc", "is_ews": True, "education_level": "graduate"}
    statuses = {rid: logic.evaluate_requirement(r, lambda a: (facts.get(a), a in facts)).status if r["mandatory"] else logic.NA
                for rid, r in reqs.items()}
    assert logic.evaluate_tree(st["logic"], statuses) == logic.UNKNOWN   # only the unrecognised occupation is open
    facts["state"] = "kerala"
    statuses = {rid: logic.evaluate_requirement(r, lambda a: (facts.get(a), a in facts)).status if r["mandatory"] else logic.NA
                for rid, r in reqs.items()}
    assert logic.evaluate_tree(st["logic"], statuses) == logic.NOT_MET


def test_three_valued_logic():
    a = STATIC
    assert logic.compare(a["age"], None, "gte", 18) is None
    assert logic.compare(a["age"], 17, "gte", 18) is False
    assert logic.compare(a["annual_family_income"], logic.Interval(100000, 300000), "lte", 300000) is True
    assert logic.compare(a["annual_family_income"], logic.Interval(100000, 300000), "lte", 250000) is None
    assert logic.compare(a["annual_family_income"], logic.Interval(500000, 800000), "lte", 250000) is False
    assert logic.compare(a["education_level"], "graduate", "gte", "higher_secondary") is True
    assert logic.compare(a["social_category"], "obc_ii", "in", ["obc"]) is True
    assert logic.compare(a["social_category"], "vjnt", "in", ["obc"]) is None
    assert logic.compare(a["social_category"], "general", "in", ["sc", "st"]) is False
    assert logic.compare(a["current_course"], logic.NOT_APPLICABLE, "eq", "B.Tech") is False
    assert logic.compare(a["district"], "Bengaluru Urban", "eq", "Bangalore") is None    # text mismatch is not proof
    tree = {"op": "all", "items": ["a", {"op": "any", "items": ["b", "c"]}]}
    assert logic.evaluate_tree(tree, {"a": "met", "b": "unknown", "c": "met"}) == "met"
    assert logic.relevant_unknowns(tree, {"a": "met", "b": "unknown", "c": "met"}) == []
    assert logic.evaluate_tree(tree, {"a": "not_met", "b": "unknown", "c": "unknown"}) == "not_met"
    assert set(logic.relevant_unknowns({"op": "all", "items": [{"op": "any", "items": ["b", "c"]}, {"op": "any", "items": ["d", "e"]}]},
                                       {"b": "unknown", "c": "unknown", "d": "unknown", "e": "unknown"})) == {"b", "c", "d", "e"}


# --------------------------------------------------------------------------- 7
def test_inference_requires_evidence_and_expires(ctx, fake_llm):
    define_dynamic("x_enrolled_in_technical_degree_t7", "Enrolled in a technical (engineering) degree",
                   "Are you enrolled in an engineering or other technical degree course?")
    s = make_scheme("Tech Scholarship T7")
    ai_set(s, [{"id": "R1", "description": "Enrolled in a technical degree", "attribute": "x_enrolled_in_technical_degree_t7",
                "operator": "is_true"}], {"op": "all", "items": ["R1"]})
    u = make_user()
    store.set_attributes(u, {"current_course": "B.Tech Computer Science", "education_status": "Currently Studying",
                             "occupation": "Student", "state": "Karnataka"}, source="profile")
    # 1) unsupported "established" claim (no evidence) is rejected
    fake_llm.handlers["contextual_inference"] = lambda p: {"results": [
        {"attribute": "x_enrolled_in_technical_degree_t7", "status": "established", "value": True, "certainty": "certain",
         "evidence": [], "reasoning": "seems so"}]}
    d = pipeline.scheme_detail(u, s.id)
    assert d["status"] == "possible"
    # 2) evidence-backed inference is accepted and shown as inferred, not as a confirmed answer
    M.Inference.query.filter_by(user_id=u.id).delete(); M.db.session.commit()
    fake_llm.handlers["contextual_inference"] = lambda p: {"results": [
        {"attribute": "x_enrolled_in_technical_degree_t7", "status": "established", "value": True, "certainty": "certain",
         "evidence": ["current_course"], "reasoning": "B.Tech is an engineering degree"}]}
    # ... but only if an independent second check agrees
    fake_llm.handlers["inference_check"] = lambda p: {"verdicts": [
        {"attribute": "x_enrolled_in_technical_degree_t7", "verdict": "not_certain"}]}
    assert pipeline.scheme_detail(u, s.id)["status"] == "possible"
    M.Inference.query.filter_by(user_id=u.id).delete(); M.db.session.commit()
    fake_llm.handlers["inference_check"] = lambda p: {"verdicts": [
        {"attribute": "x_enrolled_in_technical_degree_t7", "verdict": "certain"}]}
    d = pipeline.scheme_detail(u, s.id)
    assert d["status"] == "eligible"
    assert d["requirements"][0]["facts"][0]["kind"] == "inferred"
    assert M.UserAttribute.query.filter_by(user_id=u.id, attr_id="x_enrolled_in_technical_degree_t7").first() is None
    # 3) the inference expires as soon as its evidence changes
    store.set_attributes(u, {"current_course": "B.Com"}, source="profile")
    fake_llm.handlers["contextual_inference"] = lambda p: {"results": [
        {"attribute": "x_enrolled_in_technical_degree_t7", "status": "unknown"}]}
    assert pipeline.scheme_detail(u, s.id)["status"] == "possible"
    # 4) "likely" is never enough
    M.Inference.query.filter_by(user_id=u.id).delete(); M.db.session.commit()
    fake_llm.handlers["contextual_inference"] = lambda p: {"results": [
        {"attribute": "x_enrolled_in_technical_degree_t7", "status": "established", "value": False, "certainty": "likely",
         "evidence": ["current_course"], "reasoning": "B.Com is commerce"}]}
    assert pipeline.scheme_detail(u, s.id)["status"] == "possible"


# --------------------------------------------------------------------------- 8
def test_classification_rules(ctx):
    s_ok = make_scheme("Women Grant T8a")
    ai_set(s_ok, [{"id": "R1", "description": "Woman", "attribute": "gender", "operator": "eq", "value": "female"},
                  {"id": "R2", "description": "Karnataka", "attribute": "state", "operator": "eq", "value": "karnataka"}],
           {"op": "all", "items": ["R1", "R2"]})
    s_inc = make_scheme("Women Grant T8b")
    ai_set(s_inc, [{"id": "R1", "description": "Woman", "attribute": "gender", "operator": "eq", "value": "female"}],
           {"op": "all", "items": ["R1"]}, notes={"complete": False})
    u = make_user()
    store.set_attributes(u, {"gender": "Female"}, source="profile")
    assert detail(u, s_ok)["status"] == "possible"            # state unknown: never eligible, never ineligible
    store.set_attributes(u, {"state": "Karnataka"}, source="profile")
    assert detail(u, s_ok)["status"] == "eligible"
    d_inc = detail(u, s_inc)                                  # incomplete analysis: never decisive
    assert d_inc["status"] == "possible" and d_inc["reason_code"] == "review_required"
    store.set_attributes(u, {"state": "Kerala"}, source="profile")
    d = detail(u, s_ok)
    assert d["status"] == "ineligible" and d["blocking"][0]["attribute"] == "state"


# --------------------------------------------------------------------------- 9, 3
def test_questionnaire_only_relevant_unknowns(ctx):
    s = make_scheme("Farm Or Fish T9")
    ai_set(s, [{"id": "R1", "description": "Farmer", "attribute": "is_farmer", "operator": "is_true"},
               {"id": "R2", "description": "Fisher", "attribute": "is_fisherman", "operator": "is_true"},
               {"id": "R3", "description": "Rural", "attribute": "residence_area", "operator": "eq", "value": "rural"}],
           {"op": "all", "items": ["R3", {"op": "any", "items": ["R1", "R2"]}]})
    u = make_user()
    store.set_attributes(u, {"is_farmer": True}, source="profile")
    qs = [q["attribute"] for q in detail(u, s)["questionnaire"]["questions"]]
    assert qs == ["residence_area"]       # fisherman is irrelevant once "farmer" satisfies the OR
    store.set_attributes(u, {"residence_area": "Urban"}, source="profile")
    d = detail(u, s)
    assert d["status"] == "ineligible" and d["questionnaire"]["questions"] == []


def test_single_profile_rules_out_child_scheme_and_child_question(ctx):
    define_dynamic("x_child_class_primary_c9", "Child's school class", "Which class is your child studying in?", "int")
    s = make_scheme("Child School Support C9")
    ai_set(s, [{"id": "R1", "description": "Child studies in Class I to VIII",
                "attribute": "x_child_class_primary_c9", "operator": "between", "value": [1, 8],
                "subject": "child"}], {"op": "all", "items": ["R1"]})
    u = make_user()
    store.set_attributes(u, {"marital_status": "Single"}, source="profile")
    snap = store.snapshot(u)
    assert snap.get("num_children").value == 0
    d = detail(u, s)
    assert d["status"] == "ineligible"
    assert d["questionnaire"]["questions"] == []


def test_child_questions_wait_until_profile_confirms_a_child(ctx):
    define_dynamic("x_child_class_primary_c9b", "Child's school class", "Which class is your child studying in?", "int")
    s = make_scheme("Child School Support C9b")
    ai_set(s, [{"id": "R1", "description": "Child studies in Class I to VIII",
                "attribute": "x_child_class_primary_c9b", "operator": "between", "value": [1, 8],
                "subject": "child"}], {"op": "all", "items": ["R1"]})
    u = make_user()
    qs = detail(u, s)["questionnaire"]["questions"]
    assert [q["attribute"] for q in qs] == ["num_children", "x_child_class_primary_c9b"]
    assert qs[1]["show_if"] == {"attribute": "num_children", "op": "gt", "value": 0}


def test_married_single_parent_keeps_child_count_fields_active(ctx):
    u = make_user()
    store.set_attributes(u, {"marital_status": "Married, single parent"}, source="profile")
    snap = store.snapshot(u)
    assert snap.get("marital_status").value == "married_single_parent"
    assert snap.get("num_children") is None
    store.set_attributes(u, {"num_children": 2}, source="profile")
    assert store.snapshot(u).get("num_children").value == 2


def test_questionnaire_dependency_show_if(ctx):
    s = make_scheme("Ration Scheme T9b")
    ai_set(s, [{"id": "R1", "description": "AAY card", "attribute": "ration_card_type", "operator": "in", "value": ["aay"]}],
           {"op": "all", "items": ["R1"]})
    u = make_user()
    qs = detail(u, s)["questionnaire"]["questions"]
    assert [q["attribute"] for q in qs] == ["has_ration_card", "ration_card_type"]
    assert qs[1]["show_if"]["attribute"] == "has_ration_card"
    store.set_attributes(u, {"has_ration_card": False}, source="questionnaire")
    d = detail(u, s)
    assert d["status"] == "ineligible" and d["questionnaire"]["questions"] == []


# --------------------------------------------------------------------------- 10, 11, 14
def test_cross_scheme_dedup_and_reuse(flask_app):
    with flask_app.app_context():
        define_dynamic("x_holds_professional_certification_t10", "Holds a professional certification",
                       "Do you hold a valid professional certification in your trade?")
        ids = []
        for n in ("A", "B", "C"):
            s = make_scheme(f"Cert Scheme T10{n}")
            ai_set(s, [{"id": "R1", "description": "Certified professional", "attribute": "x_holds_professional_certification_t10",
                        "operator": "is_true"}], {"op": "all", "items": ["R1"]})
            ids.append(s.id)
        u = creds(make_user())
    c = login(flask_app.test_client(), u)
    m = c.get("/api/v2/matches").get_json()
    q = [q for q in m["questionnaire"]["questions"] if q["attribute"] == "x_holds_professional_certification_t10"]
    assert len(q) == 1 and q[0]["scheme_count"] == 3          # one question for three schemes
    r = c.post("/api/v2/answers", json={"answers": [{"attribute": "x_holds_professional_certification_t10", "value": True}],
                                        "rerun": "fast"}).get_json()
    eligible = {s["id"] for s in r["matches"]["eligible"]}
    assert set(ids) <= eligible                                # all three reclassified at once
    assert "x_holds_professional_certification_t10" not in [x["attribute"] for x in r["matches"]["questionnaire"]["questions"]]
    with flask_app.app_context():
        row = M.UserAttribute.query.filter_by(user_id=u.id, attr_id="x_holds_professional_certification_t10").one()
        assert row.source == "questionnaire" and json.loads(row.value_json) is True


# --------------------------------------------------------------------------- 12
def test_answer_reused_for_new_scheme(ctx):
    define_dynamic("x_registered_street_vendor_t12", "Registered street vendor", "Do you have a street vending certificate?")
    u = make_user()
    store.set_attributes(u, {"x_registered_street_vendor_t12": True}, source="questionnaire")
    # "three months later" a new scheme appears that needs the same fact
    s = make_scheme("Vendor Loan T12")
    ai_set(s, [{"id": "R1", "description": "Registered vendor", "attribute": "x_registered_street_vendor_t12",
                "operator": "is_true"}], {"op": "all", "items": ["R1"]})
    d = detail(u, s)
    assert d["status"] == "eligible" and d["questionnaire"]["questions"] == []


# --------------------------------------------------------------------------- 13
def test_matches_always_use_latest_data(flask_app):
    with flask_app.app_context():
        s = make_scheme("Income Cap T13")
        ai_set(s, [{"id": "R1", "description": "Income below 2 lakh", "attribute": "annual_family_income",
                    "operator": "lte", "value": 200000}], {"op": "all", "items": ["R1"]})
        sid = s.id
        u = creds(make_user())
    c = login(flask_app.test_client(), u)
    c.put("/api/v2/profile", json={"attributes": {"annual_family_income": 150000}})
    m1 = c.get("/api/v2/matches").get_json()
    assert sid in {x["id"] for x in m1["eligible"]}
    c.put("/api/v2/profile", json={"attributes": {"annual_family_income": 450000}})
    v = c.get("/api/user/eligibility-verdicts").get_json()
    assert v["current"] is False                               # stale run is not served as current
    m2 = c.get("/api/v2/matches").get_json()
    assert sid in {x["id"] for x in m2["ineligible"]}
    assert m1["profile_fingerprint"] != m2["profile_fingerprint"]


# --------------------------------------------------------------------------- 15
def test_conflicts_and_staleness(ctx):
    s = make_scheme("Farmer Aid T15")
    ai_set(s, [{"id": "R1", "description": "Farmer", "attribute": "is_farmer", "operator": "is_true"},
               {"id": "R2", "description": "Income below 2 lakh", "attribute": "annual_family_income", "operator": "lte",
                "value": 200000}], {"op": "all", "items": ["R1", "R2"]})
    u = make_user()
    store.set_attributes(u, {"is_farmer": False, "occupation": "Farmer", "annual_family_income": 100000}, source="profile")
    snap = store.snapshot(u)
    assert snap.conflicts and snap.get("is_farmer").conflict
    d = detail(u, s)
    assert d["status"] == "possible"                            # contradiction is never silently resolved
    kinds = {q["attribute"]: q["kind"] for q in d["questionnaire"]["questions"]}
    assert kinds.get("is_farmer") == "clarify" and kinds.get("occupation") == "clarify"
    store.set_attributes(u, {"is_farmer": True}, source="clarification")
    assert detail(u, s)["status"] == "eligible"
    # income answered more than a year ago becomes stale -> confirm question, not silent reuse
    row = M.UserAttribute.query.filter_by(user_id=u.id, attr_id="annual_family_income").one()
    row.confirmed_at = datetime.utcnow() - timedelta(days=400)
    M.db.session.commit()
    d = detail(u, s)
    assert d["status"] == "possible"
    assert {q["attribute"]: q["kind"] for q in d["questionnaire"]["questions"]}["annual_family_income"] == "confirm"
    store.set_attributes(u, {"annual_family_income": 100000}, source="questionnaire")   # "yes, still correct"
    assert detail(u, s)["status"] == "eligible"


# --------------------------------------------------------------------------- 16
def test_user_isolation(flask_app):
    with flask_app.app_context():
        a, b = creds(make_user("Alice")), creds(make_user("Bob"))
    ca, cb = login(flask_app.test_client(), a), login(flask_app.test_client(), b)
    ca.put("/api/v2/profile", json={"attributes": {"state": "Goa", "is_farmer": True}})
    pb = cb.get("/api/v2/profile").get_json()["attributes"]
    assert "state" not in pb and "is_farmer" not in pb
    # a user id in the payload is ignored; the session decides whose data is written
    cb.post("/api/v2/answers", json={"user_id": a.id, "answers": [{"attribute": "is_citizen", "value": True}], "rerun": False})
    assert "is_citizen" not in ca.get("/api/v2/profile").get_json()["attributes"]
    assert "is_citizen" in cb.get("/api/v2/profile").get_json()["attributes"]


# --------------------------------------------------------------------------- 17
def test_llm_failure_is_never_fail_open(ctx, fake_llm):
    s = make_scheme("Unreviewed Scheme T17", eligibility="Only for residents of Goa.",
                    conditions=[("state", "eq", "Goa", "hard", "residents of Goa")])
    u = make_user()
    store.set_attributes(u, {"state": "Goa"}, source="profile")
    fake_llm.fail.add("requirement_extraction")                     # model keeps returning garbage
    row = extraction.run_extraction(s, M.Condition.query.filter_by(scheme_id=s.id).all())
    assert row.status == "failed"
    pipeline.INDEX.invalidate()
    d = detail(u, s)
    assert d["status"] == "possible" and d["basis"] == "pending"     # one failure never decides anything
    # a second failed attempt: labelled "analysis failed"; summary data alone can never confirm eligibility
    extraction.run_extraction(s, M.Condition.query.filter_by(scheme_id=s.id).all())
    pipeline.INDEX.invalidate()
    d = detail(u, s)
    assert d["status"] == "possible" and d["basis"] == "summary" and d["reason_code"] == "analysis_failed"
    store.set_attributes(u, {"state": "Kerala"}, source="profile")
    assert detail(u, s)["status"] == "ineligible"                   # ...but a clear rejection still shows
    store.set_attributes(u, {"state": "Goa"}, source="profile")
    # recovery: a later successful analysis replaces the summary-based decision
    for r in M.SchemeRequirementSet.query.filter_by(scheme_id=s.id).all():
        r.created_at = datetime.utcnow() - timedelta(hours=7)
    M.db.session.commit()
    fake_llm.fail.clear()
    fake_llm.handlers["requirement_extraction"] = with_units(lambda p: {
        "summary": "Goa residents.", "requirements": [{"id": "R1", "description": "Goa resident", "attribute": "state",
                                                      "operator": "eq", "value": "goa", "evidence": "residents of Goa"}],
        "logic": {"op": "all", "items": ["R1"]}})
    assert extraction.ensure_requirement_set(s, force=True).status == "ok"
    pipeline.INDEX.invalidate()
    d = detail(u, s)
    assert d["status"] == "eligible" and d["basis"] == "guidelines"


# --------------------------------------------------------------------------- 18
def test_strict_audit_uses_profile_and_saves_answers(flask_app):
    with flask_app.app_context():
        define_dynamic("x_owns_handloom_t18", "Owns a handloom", "Do you own a handloom?")
        s = make_scheme("Handloom Weaver Support Scheme T18")
        ai_set(s, [{"id": "R1", "description": "Woman applicant", "attribute": "gender", "operator": "eq", "value": "female"},
                   {"id": "R2", "description": "Owns a handloom", "attribute": "x_owns_handloom_t18", "operator": "is_true"}],
               {"op": "all", "items": ["R1", "R2"]})
        sid = s.id
        u = creds(make_user())
    c = login(flask_app.test_client(), u)
    c.put("/api/v2/profile", json={"attributes": {"gender": "Female"}})
    st = c.post("/api/v2/strict-audit/start", json={"query": "Handloom Weaver Support T18"}).get_json()
    assert st["id"] == sid and st["status"] == "possible"
    assert [q["attribute"] for q in st["questionnaire"]["questions"]] == ["x_owns_handloom_t18"]   # gender not re-asked
    r = c.post("/api/v2/strict-audit/answer", json={"scheme_id": sid, "answers": [{"attribute": "x_owns_handloom_t18", "value": True}]}).get_json()
    assert r["scheme"]["status"] == "eligible"
    with flask_app.app_context():
        assert M.UserAttribute.query.filter_by(user_id=u.id, attr_id="x_owns_handloom_t18").one().source == "strict_audit"
    m = c.get("/api/v2/matches").get_json()                   # the same answer drives Find My Matches
    assert sid in {x["id"] for x in m["eligible"]}
    legacy = c.post("/api/chat/audit-init", json={"scheme_id": sid}).get_json()
    assert legacy["verdict"] == "ELIGIBLE"


# --------------------------------------------------------------------------- sheets
def _filled_page_png(items, page, pages, code, fills, writes=None, rotate=0):
    """Render a real sheet page and fill bubbles like a pen would. fills: {no: [letters]}."""
    import io
    from PIL import ImageDraw, ImageFont
    from ymcore import omr
    img = omr.draw_page(items, page, pages, code, "Test", "26 Nov 2026").convert("RGB")
    d = ImageDraw.Draw(img)
    for it in items:
        if it.get("page") != page:
            continue
        for letter in fills.get(it["no"], []):
            cx, cy = it["bubbles"][letter]
            d.ellipse([cx - 12, cy - 12, cx + 12, cy + 12], fill=(20, 20, 90))
        if writes and it["no"] in writes:
            x0, y0, _, _ = it["box"]
            d.text((x0 + 20, y0 + 10), writes[it["no"]], font=ImageFont.load_default(size=34), fill=(20, 20, 90))
    if rotate:
        img = img.rotate(rotate, expand=True, fillcolor=(80, 90, 100))
    buf = io.BytesIO(); img.save(buf, format="JPEG", quality=85)
    return buf.getvalue()


def _write_handler(text_by_no, alt=None):
    def handler(prompt):
        import re
        nos = [int(n) for n in re.findall(r"answer box of Q(\d+)", prompt)]
        second = "character by character" in prompt
        src = alt if (second and alt) else text_by_no
        return {"answers": [{"no": n, "legible": n in src, "text": src.get(n)} for n in nos]}
    return handler


def test_sheet_generation_and_scan_mapping(flask_app, fake_llm):
    with flask_app.app_context():
        s = make_scheme("Sheet Scheme T19")
        ai_set(s, [{"id": "R1", "description": "Farmer", "attribute": "is_farmer", "operator": "is_true"},
                   {"id": "R2", "description": "Income", "attribute": "annual_family_income", "operator": "lte", "value": 200000},
                   {"id": "R3", "description": "Category", "attribute": "social_category", "operator": "in", "value": ["sc", "st"]},
                   {"id": "R4", "description": "AAY card", "attribute": "ration_card_type", "operator": "in", "value": ["aay"]}],
               {"op": "all", "items": ["R1", "R2", "R3", "R4"]})
        u = make_user()
        sheet = sheets.create_sheet(u, scope="scheme", scheme_id=s.id)
        row = M.QuestionnaireSheet.query.get(sheet["code"])
        items = json.loads(row.items_json)
        by = {it["attribute"]: it for it in items}
        assert set(by) == {"is_farmer", "annual_family_income", "social_category", "has_ration_card", "ration_card_type"}
        assert by["ration_card_type"]["show_if"] == {"no": by["has_ration_card"]["no"], "letters": ["A"]}
        assert all(it.get("bubbles") or it.get("box") for it in items)       # every answer has a measured location
        sc = next(o["letter"] for o in by["social_category"]["options"] if o["value"] == "sc")
        st = next(o["letter"] for o in by["social_category"]["options"] if o["value"] == "st")
        fills = {by["is_farmer"]["no"]: ["A"], by["social_category"]["no"]: [sc, st],      # double mark -> confirm
                 by["has_ration_card"]["no"]: ["B"], by["ration_card_type"]["no"]: ["C"]}  # child of "No" -> n/a
        fake_llm.handlers["sheet_handwriting"] = _write_handler({by["annual_family_income"]["no"]: "1,50,000"},
                                                                alt={by["annual_family_income"]["no"]: "150000"})
        img = _filled_page_png(items, 0, sheet["pages"], row.code, fills, rotate=180,       # upside-down photo
                               writes={by["annual_family_income"]["no"]: "1,50,000"})
        res = sheets.scan(M.User.query.get(u.id), img)
        saved = {x["attribute"] for x in res["saved"]}
        assert saved == {"is_farmer", "annual_family_income", "has_ration_card"}
        assert [x["attribute"] for x in res["needs_confirmation"]] == ["social_category"]
        assert [x["attribute"] for x in res["not_applicable"]] == ["ration_card_type"]
        snap = store.snapshot(M.User.query.get(u.id))
        assert snap.get("annual_family_income").value == 150000 and snap.get("is_farmer").value is True
        row = M.UserAttribute.query.filter_by(user_id=u.id, attr_id="is_farmer").one()
        assert row.source == "document" and row.verification == "scanned_sheet" and sheet["code"] in row.context_json
        assert detail(u, s)["status"] == "ineligible"          # no ration card -> AAY requirement not met


def test_sheet_security_and_code_checks(flask_app, fake_llm):
    import io
    from PIL import Image
    with flask_app.app_context():
        s = make_scheme("Sheet Scheme T20")
        ai_set(s, [{"id": "R1", "description": "Farmer", "attribute": "is_farmer", "operator": "is_true"},
                   {"id": "R2", "description": "Income", "attribute": "annual_family_income", "operator": "lte", "value": 200000}],
               {"op": "all", "items": ["R1", "R2"]})
        owner, other = make_user(), make_user()
        sheet = sheets.create_sheet(owner, scope="scheme", scheme_id=s.id)
        row = M.QuestionnaireSheet.query.get(sheet["code"])
        items = json.loads(row.items_json)
        by = {it["attribute"]: it for it in items}
        img = _filled_page_png(items, 0, sheet["pages"], row.code, {by["is_farmer"]["no"]: ["A"]})
        with pytest.raises(sheets.SheetError):                  # someone else's sheet is never accepted
            sheets.scan(M.User.query.get(other.id), img)
        with pytest.raises(sheets.SheetError):                  # photo doesn't match the selected sheet
            sheets.scan(M.User.query.get(owner.id), img, code="YMS-ZZZZZZ")
        with pytest.raises(sheets.SheetError):
            sheets.scan(M.User.query.get(owner.id), b"not an image")
        blank = io.BytesIO(); Image.new("RGB", (800, 1100), "white").save(blank, format="PNG")
        with pytest.raises(sheets.SheetError):                  # no corner markers -> refuse, don't guess
            sheets.scan(M.User.query.get(owner.id), blank.getvalue())
        assert M.UserAttribute.query.filter_by(user_id=owner.id, attr_id="is_farmer").first() is None
        # handwriting: the two transcriptions disagree -> not saved, asked instead
        fake_llm.handlers["sheet_handwriting"] = _write_handler({by["annual_family_income"]["no"]: "1,80,000"},
                                                                alt={by["annual_family_income"]["no"]: "1,30,000"})
        res = sheets.scan(M.User.query.get(owner.id), _filled_page_png(items, 0, sheet["pages"], row.code,
                          {by["is_farmer"]["no"]: ["A"]}, writes={by["annual_family_income"]["no"]: "1,80,000"}))
        assert {x["attribute"] for x in res["saved"]} == {"is_farmer"}
        assert [x["attribute"] for x in res["needs_confirmation"]] == ["annual_family_income"]
        assert M.UserAttribute.query.filter_by(user_id=owner.id, attr_id="annual_family_income").first() is None


def test_admin_questionnaire_routes_map_bulk_scans_and_feed_profile(flask_app):
    import app as legacy

    with flask_app.app_context():
        scheme = make_scheme("Admin Sheet Mapping T21")
        ai_set(scheme, [{"id": "R1", "description": "Farmer", "attribute": "is_farmer", "operator": "is_true"}],
               {"op": "all", "items": ["R1"]}, documents=[{"name": "Aadhaar Card", "mandatory": True}])
        owner = make_user("Admin Sheet Owner")
        admin = legacy.Admin(email=f"admin-{uuid.uuid4().hex[:8]}@example.com",
                             password_hash=generate_password_hash("admin-pass"))
        M.db.session.add(admin)
        M.db.session.commit()
        owner_id, admin_email, scheme_id = owner.id, admin.email, scheme.id

    client = flask_app.test_client()
    login_response = client.post("/api/admin/login", json={"email": admin_email, "password": "admin-pass"})
    assert login_response.status_code == 200, login_response.get_json()

    listed = client.get("/api/admin/users?page=1&limit=50").get_json()
    listed_owner = next(u for u in listed["users"] if u["id"] == owner_id)
    assert listed_owner["memberId"] == f"YM-{owner_id:06d}"

    q = client.get(f"/api/v2/admin/users/{owner_id}/questionnaire")
    assert q.status_code == 200, q.get_json()
    assert q.get_json()["questions"]

    created = client.post(f"/api/v2/admin/users/{owner_id}/sheets", json={"scope": "scheme", "scheme_id": scheme_id})
    assert created.status_code == 200, created.get_json()
    sheet = created.get_json()
    assert sheet["member_id"] == f"YM-{owner_id:06d}"
    with flask_app.app_context():
        row = M.QuestionnaireSheet.query.get(sheet["code"])
        page_png = sheets.page_image(row, M.User.query.get(owner_id), 0)
        assert page_png.startswith(b"\x89PNG")
        assert sheets.sheet_payload(row, M.User.query.get(owner_id))["member_id"] == f"YM-{owner_id:06d}"
        items = json.loads(row.items_json)
    farmer = next(it for it in items if it["attribute"] == "is_farmer")
    image = _filled_page_png(items, 0, sheet["pages"], sheet["code"], {farmer["no"]: ["A"]})
    bulk = client.post("/api/v2/admin/questionnaire-sheets/bulk-scan",
                       data={"files": [( __import__("io").BytesIO(image), "owner-page.jpg")]},
                       content_type="multipart/form-data")
    assert bulk.status_code == 200, bulk.get_json()
    result = bulk.get_json()["results"][0]
    assert result["user_id"] == owner_id and result["member_id"] == f"YM-{owner_id:06d}"
    assert [a["attribute"] for a in result["saved"]] == ["is_farmer"]
    with flask_app.app_context():
        answer = M.UserAttribute.query.filter_by(user_id=owner_id, attr_id="is_farmer").one()
        assert answer.value_json == "true" and answer.verification == "scanned_sheet"

    printed = client.get(f"/api/v2/admin/users/{owner_id}/eligible-schemes")
    assert printed.status_code == 200, printed.get_json()
    scheme_info = next(x for x in printed.get_json()["eligible_schemes"] if x["id"] == scheme_id)
    assert any(d["name"] == "Aadhaar Card" for d in scheme_info["documents"])

    with flask_app.app_context():
        manual_user = make_user("Admin Manual Answer")
        manual_user_id = manual_user.id
    manual_q = client.get(f"/api/v2/admin/users/{manual_user_id}/questionnaire").get_json()
    farmer_question = next(q for q in manual_q["questions"] if q["attribute"] == "is_farmer")
    fed = client.post(f"/api/v2/admin/users/{manual_user_id}/answers", json={
        "answers": [{"attribute": "is_farmer", "value": True}]
    })
    assert fed.status_code == 200, fed.get_json()
    with flask_app.app_context():
        manual_answer = M.UserAttribute.query.filter_by(user_id=manual_user_id, attr_id=farmer_question["attribute"]).one()
        assert manual_answer.value_json == "true" and manual_answer.source == "questionnaire"

    other = flask_app.test_client()
    assert other.get(f"/api/v2/admin/users/{owner_id}/questionnaire").status_code == 403


def test_omr_code_bar_roundtrip_and_checksum():
    from ymcore import omr
    bits = omr.encode_bits("YMS-7K3QX9", 2)
    assert omr.decode_bits(bits) == ("YMS-7K3QX9", 2)
    for i in range(len(bits)):                                # every single-bit error is rejected
        flipped = list(bits); flipped[i] ^= 1
        assert omr.decode_bits(flipped) is None, i


def test_cinematic_intro_asset_is_preloaded_on_shared_desktop_and_mobile_entry():
    """The landing pages are served by the ym_ui frontend, so this checks the files directly."""
    ui_root = Path(__file__).resolve().parents[2] / "ym_ui"
    desktop_home = ui_root / "desktop_home.html"
    if not desktop_home.is_file():
        pytest.skip("ym_ui frontend not checked out next to ym_api")
    for path in (ui_root / "desktop_home.html", ui_root / "mobile_home.html"):
        html = path.read_text(encoding="utf-8", errors="replace")
        assert 'href="img/ym-intro.svg"' in html
        assert "ym-launch-intro" in html
        assert "dramaticScale" in html and "prefers-reduced-motion: reduce" in html
        assert 'id="glow"' in html  # Existing landing content remains beneath the overlay.
    svg = (ui_root / "img" / "ym-intro.svg").read_text(encoding="utf-8").strip()
    assert svg == (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 155 105">\n'
        '  <text x="0" y="91" font-family="Arial, Helvetica, sans-serif" font-size="105" font-weight="700" fill="#FFFFFF">Y</text>\n'
        '  <text x="63" y="91" font-family="Arial, Helvetica, sans-serif" font-size="105" font-weight="700" fill="#FF7900">M</text>\n'
        '</svg>'
    )


# --------------------------------------------------------------------------- legacy
def test_legacy_endpoints_are_safe(flask_app):
    with flask_app.app_context():
        u = creds(make_user())
    c = login(flask_app.test_client(), u)
    r = c.post("/api/user/answer", json={"field": "email", "value": "attacker@example.com"}).get_json()
    assert r["unmapped_fields"] == ["email"]
    r = c.post("/api/profile", json={"caste": "SC", "income": "", "password_hash": "x", "profile_version": 999})
    assert r.status_code == 200
    with flask_app.app_context():
        fresh = M.User.query.get(u.id)
        assert fresh.email == u.email and fresh.caste == "SC" and fresh.profile_version != 999
    assert flask_app.test_client().post("/api/schemes/1/readiness-ai").status_code == 401   # no impersonation
    assert c.get("/api/v2/admin/requirements/status").status_code == 403



def test_mobile_readiness_uses_engine_fallback_without_ai_provider(flask_app):
    with flask_app.app_context():
        user = creds(make_user())
        scheme = make_scheme(
            "Mobile readiness fallback",
            eligibility="Applicants must be at least 18 years old.",
            conditions=[("age", "gte", 18, "hard", "Age must be at least 18.")],
        )
        scheme_id = scheme.id
    client = login(flask_app.test_client(), user)

    response = client.post(f"/api/schemes/{scheme_id}/readiness-ai", json={})

    assert response.status_code == 200, response.get_json()
    result = response.get_json()
    assert isinstance(result.get("score"), (int, float))
    assert isinstance(result.get("items"), list)


def test_semantic_consolidation_merges_equivalent_attributes(ctx, fake_llm):
    define_dynamic("x_has_trade_certificate_t21", "Holds a trade certificate", "Do you hold a certificate for your trade?")
    define_dynamic("x_certified_in_trade_t21", "Certified in their trade", "Are you certified in your trade?")
    fake_llm.handlers["attribute_consolidation"] = lambda p: {"verdicts": [
        {"a": "x_has_trade_certificate_t21", "b": "x_certified_in_trade_t21", "equivalent": True, "reason": "same fact"}]}
    merged = questionnaire.consolidate(["x_has_trade_certificate_t21", "x_certified_in_trade_t21"])
    assert merged == {"x_has_trade_certificate_t21": "x_certified_in_trade_t21"}
    u = make_user()
    store.set_attributes(u, {"x_has_trade_certificate_t21": True}, source="questionnaire")
    assert store.snapshot(u).get("x_certified_in_trade_t21").value is True
    # decisions are remembered — no second LLM call
    questionnaire.consolidate(["x_has_trade_certificate_t21", "x_certified_in_trade_t21"])
    assert fake_llm.count("attribute_consolidation") == 1


# --------------------------------------------------------------------------- review regressions
def test_review_structured_not_dropped_by_unrelated_link(ctx):
    """A structured condition linked from an AI requirement on a DIFFERENT fact must stay in force."""
    s = make_scheme("Karnataka Income Scheme R1", eligibility="Residents of Karnataka. Income below 2.5 lakh.",
                    conditions=[("state", "eq", "Karnataka", "hard", "Residents of Karnataka"),
                                ("annual_income", "lte", 250000.0, "hard", "Income below 2.5 lakh")])
    cids = {c.field: str(c.id) for c in M.Condition.query.filter_by(scheme_id=s.id)}
    ai_set(s, [{"id": "R1", "description": "Domicile", "attribute": "is_domicile_of_state", "operator": "is_true"},
               {"id": "R2", "description": "Adult", "attribute": "age", "operator": "gte", "value": 18,
                "structured_ids": [cids["annual_income"]]}],
           {"op": "all", "items": ["R1", "R2"]},
           review=[{"condition_id": cids["state"], "verdict": "supported", "override_accepted": False},
                   {"condition_id": cids["annual_income"], "verdict": "supported", "override_accepted": False}])
    u = make_user()
    store.set_attributes(u, {"state": "Tamil Nadu", "annual_family_income": 900000, "date_of_birth": "1990-01-01",
                             "is_domicile_of_state": True}, source="profile")
    d = detail(u, s)
    assert d["status"] == "ineligible"
    assert "annual_family_income" in {b["attribute"] for b in d["blocking"]}


def test_review_contested_condition_never_decides_alone(ctx):
    """Legacy 'government employee' condition contested by the reviewed OR logic -> POSSIBLE, not either extreme."""
    s = make_scheme("Health Cover R1b", eligibility="Employees, or residents not covered under PMJAY.",
                    conditions=[("occupation", "eq", "government employee", "hard", "Employees")])
    cid = str(M.Condition.query.filter_by(scheme_id=s.id).first().id)
    ai_set(s, [{"id": "R1", "description": "Employee", "attribute": "occupation", "operator": "in",
                "value": ["government_employee"], "structured_ids": [cid]},
               {"id": "R2", "description": "Resident", "attribute": "state", "operator": "eq", "value": "nagaland"}],
           {"op": "any", "items": ["R1", "R2"]},
           review=[{"condition_id": cid, "verdict": "partially_supported", "override_accepted": False}])
    u = make_user()
    store.set_attributes(u, {"state": "Nagaland", "occupation": "Farmer"}, source="profile")
    d = detail(u, s)
    assert d["status"] == "eligible"                              # the reviewed OR-logic decides


def test_review_not_applicable_is_neutral_in_any():
    st = {"R1": logic.NA, "R2": logic.NOT_MET}
    assert logic.evaluate_tree({"op": "any", "items": ["R1", "R2"]}, st) == logic.NOT_MET
    assert logic.evaluate_tree({"op": "all", "items": ["R1", "R2"]}, st) == logic.NOT_MET
    assert logic.evaluate_tree({"op": "all", "items": ["R1"]}, st) == logic.MET          # nothing applies
    assert logic.evaluate_tree({"op": "all", "items": ["missing"]}, {}) == logic.UNKNOWN   # never silently met


def test_review_legacy_zero_columns_are_not_reimported(ctx):
    u = make_user()
    u.income = 0
    u.num_daughters = 0                              # what the old form wrote for blank fields
    M.db.session.commit()
    snap = store.snapshot(u)
    assert snap.get("annual_income") is None and snap.get("num_daughters") is None


def test_review_empty_requirement_set_cannot_confirm(ctx, fake_llm):
    s = make_scheme("Open Scheme R5", eligibility="Anyone may apply.")
    fake_llm.handlers["requirement_extraction"] = with_units({"summary": "Open to all citizens.", "requirements": [],
                                                              "logic": {"op": "all", "items": []}})
    row = extraction.run_extraction(s, [])
    assert row.status == "failed"
    pipeline.INDEX.invalidate()
    assert detail(make_user(), s)["status"] == "possible"


def test_review_unverified_alternative_keeps_or_group_open(ctx, fake_llm):
    # (a) an alternative with no source text at all is an invention: dropped, the text decides
    s = make_scheme("Either Way R6", eligibility="Farmers are eligible.")
    fake_llm.handlers["requirement_extraction"] = with_units({"summary": "Farmers or fishers.", "requirements": [
        {"id": "R1", "description": "Farmer", "attribute": "is_farmer", "operator": "is_true",
         "evidence": "Farmers are eligible"},
        {"id": "R2", "description": "Fisher", "attribute": "is_fisherman", "operator": "is_true",
         "evidence": "fishers too (invented)"}],
        "logic": {"op": "any", "items": ["R1", "R2"]}})
    row = extraction.run_extraction(s, [])
    assert row.status == "ok" and "R2" not in json.loads(row.requirements_json)
    # (b) a REAL alternative whose quote is garbled: never dropped silently -> the set stays unresolved
    s2 = make_scheme("Either Way R6b", eligibility="Farmers are eligible. Alternatively, fishers may apply.")
    import re as _re

    def ext(prompt):
        return {"summary": "Farmers or fishers.", "requirements": [
            {"id": "R1", "description": "Farmer", "attribute": "is_farmer", "operator": "is_true",
             "evidence": "Farmers are eligible"},
            {"id": "R2", "description": "Fisher", "attribute": "is_fisherman", "operator": "is_true",
             "evidence": "fisher people can also come"}],
            "logic": {"op": "any", "items": ["R1", "R2"]},
            "unit_status": {m: "requirement" for m in _re.findall(r"\[(S\d+)\]\*", prompt)}}
    fake_llm.handlers["requirement_extraction"] = ext
    row2 = extraction.run_extraction(s2, [])
    assert row2.status == "incomplete"
    pipeline.INDEX.invalidate()
    u = make_user()
    store.set_attributes(u, {"is_farmer": False}, source="profile")
    d = detail(u, s2)
    # the OR group lost a branch it cannot trace: no wrong rejection, no eligibility — review required
    assert d["status"] == "possible" and d["reason_code"] == "review_required"
    store.set_attributes(u, {"is_farmer": True}, source="profile")
    assert detail(u, s2)["status"] == "possible"                   # an incomplete analysis is never decisive


def test_review_conflict_propagates_to_derived_facts(ctx):
    u = make_user()
    store.set_attributes(u, {"has_ration_card": True, "ration_card_type": "BPL"}, source="profile")
    store.set_attributes(u, {"has_ration_card": False}, source="questionnaire")   # invalidates the type
    assert store.snapshot(u).get("is_bpl") is None
    now = datetime.utcnow()
    M.db.session.add(M.UserAttribute(user_id=u.id, attr_id="ration_card_type", value_json='"bpl"', data_type="enum",
                                     source="profile", collected_at=now, updated_at=now, confirmed_at=now))
    M.db.session.commit()                                          # contradictory legacy data
    snap = store.snapshot(u)
    assert snap.conflicts and not snap.get("is_bpl").usable


def test_review_usable_answer_is_never_reasked(ctx):
    s = make_scheme("District Scheme R8")
    ai_set(s, [{"id": "R1", "description": "Lives in Pune district", "attribute": "district", "operator": "eq",
                "value": "Pune"}], {"op": "all", "items": ["R1"]})
    u = make_user()
    store.set_attributes(u, {"district": "Haveli"}, source="profile")
    d = detail(u, s)
    qs = d["questionnaire"]["questions"]
    assert d["status"] == "possible" and len(qs) == 1
    assert qs[0]["attribute"].startswith("x_cond_") and "Lives in Pune district" in qs[0]["text"]
    store.set_attributes(u, {qs[0]["attribute"]: False}, source="questionnaire")
    assert detail(u, s)["status"] == "ineligible"


def test_review_malformed_requirement_does_not_crash():
    assert logic.compare(STATIC["education_level"], "graduate", "between", "10th-12th") is None
    assert logic.compare(STATIC["age"], 30, "between", [1, 2, 3]) is None


def test_review_document_requirement_uses_specific_question(ctx):
    s = make_scheme("Caste Cert Scheme R8b")
    ai_set(s, [{"id": "R1", "description": "Holds a caste certificate", "attribute": "documents_available",
                "operator": "contains_any", "value": ["caste_certificate"]}], {"op": "all", "items": ["R1"]})
    u = make_user()
    store.set_attributes(u, {"documents_available": ["Aadhaar Card"]}, source="profile")
    d = detail(u, s)
    assert [q["attribute"] for q in d["questionnaire"]["questions"]] == ["has_caste_certificate"]
    store.set_attributes(u, {"has_caste_certificate": True}, source="questionnaire")
    assert detail(u, s)["status"] == "eligible"


def test_review_sheet_rescan_never_overwrites_newer_answer(flask_app, fake_llm):
    with flask_app.app_context():
        s = make_scheme("Sheet Scheme R18")
        ai_set(s, [{"id": "R1", "description": "Farmer", "attribute": "is_farmer", "operator": "is_true"}],
               {"op": "all", "items": ["R1"]})
        u = make_user()
        sheet = sheets.create_sheet(u, scope="scheme", scheme_id=s.id)
        row = M.QuestionnaireSheet.query.get(sheet["code"])
        items = json.loads(row.items_json)
        no = items[0]["no"]
        store.set_attributes(u, {"is_farmer": False}, source="questionnaire")      # changed after printing
        res = sheets.scan(M.User.query.get(u.id), _filled_page_png(items, 0, sheet["pages"], row.code, {no: ["A"]}))
        assert res["saved"] == [] and res["needs_confirmation"][0]["attribute"] == "is_farmer"
        assert store.snapshot(M.User.query.get(u.id)).get("is_farmer").value is False



# --------------------------------------------------------------------------- closure: nothing stays "possible"
def test_organisation_schemes_share_one_question(ctx):
    a, b = make_scheme("Startup Grant C1"), make_scheme("NGO Grant C2")
    for sch in (a, b):
        ai_set(sch, [{"id": "R1", "description": "Registered entity", "attribute": "x_is_registered_entity_c1",
                      "operator": "is_true"}], {"op": "all", "items": ["R1"]},
               notes={"complete": True, "beneficiary_type": "organisation", "admin": []})
    u = make_user()
    qa = [q["attribute"] for q in detail(u, a)["questionnaire"]["questions"]]
    assert "applies_as_organisation" in qa
    store.set_attributes(u, {"applies_as_organisation": False}, source="questionnaire")
    assert detail(u, a)["status"] == "ineligible" and detail(u, b)["status"] == "ineligible"


def test_answering_every_question_leaves_no_scheme_possible(ctx):
    """Property: keep answering whatever the questionnaire asks; once it has nothing left to ask,
    every analysed scheme is either eligible or not eligible."""
    import random
    rnd = random.Random(7)
    define_dynamic("x_has_trade_licence_c3", "Holds a trade licence", "Do you hold a trade licence?")
    kinds = []
    s1 = make_scheme("Mixed Conditions C3", conditions=[("occupation", "eq", "Micro Enterprise", "hard", "micro enterprises")])
    cid = str(M.Condition.query.filter_by(scheme_id=s1.id).first().id)
    ai_set(s1, [{"id": "R1", "description": "Aged 18-40", "attribute": "age", "operator": "between", "value": [18, 40]},
                {"id": "R2", "description": "Holds a trade licence", "attribute": "x_has_trade_licence_c3", "operator": "is_true"},
                {"id": "R3", "description": "Unverifiable condition", "attribute": "__unverified__", "operator": "is_true",
                 "askable": False, "needs_review": True}],
           {"op": "all", "items": ["R1", {"op": "any", "items": ["R2", "R3"]}]},
           review=[{"condition_id": cid, "verdict": "supported", "override_accepted": False}])
    s2 = make_scheme("Ration Scheme C4")
    ai_set(s2, [{"id": "R1", "description": "AAY card", "attribute": "ration_card_type", "operator": "in", "value": ["aay"]},
                {"id": "R2", "description": "Lives in Pune district", "attribute": "district", "operator": "eq", "value": "Pune"}],
           {"op": "all", "items": ["R1", "R2"]})
    s3 = make_scheme("Org Scheme C5")
    ai_set(s3, [{"id": "R1", "description": "Rural", "attribute": "residence_area", "operator": "eq", "value": "rural"}],
           {"op": "all", "items": ["R1"]}, notes={"beneficiary_type": "organisation", "admin": []})
    schemes = [s1, s2, s3]
    for trial in range(5):
        u = make_user()
        store.set_attributes(u, {"district": "Haveli"}, source="profile")
        for _ in range(30):
            qs = []
            for sch in schemes:
                qs += detail(u, sch)["questionnaire"]["questions"]
            if not qs:
                break
            q = qs[0]
            a = REGISTRY.get(q["attribute"])
            if q["input"] == "yesno":
                val = rnd.choice([True, False])
            elif q.get("options"):
                val = rnd.choice([o["value"] for o in q["options"]])
            elif q["input"] == "date":
                val = "1995-06-15"
            else:
                val = rnd.choice([25, 50]) if a.type in ("int", "float") else "Pune"
            store.set_attributes(u, {q["attribute"]: val}, source="questionnaire")
        statuses = {sch.name: detail(u, sch)["status"] for sch in schemes}
        assert "possible" not in statuses.values(), statuses
