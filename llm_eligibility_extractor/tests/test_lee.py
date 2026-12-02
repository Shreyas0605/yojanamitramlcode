"""Offline tests (scripted fake provider; no API calls). Run: .venv\\Scripts\\python -m pytest -q tests"""
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "benchmark"))
from lee.outputs import build  # noqa: E402
from lee.pipeline import Context, process  # noqa: E402
from lee.preprocess import clean_with_map, locate, preprocess  # noqa: E402
from lee.providers import ProviderError, Result  # noqa: E402
from lee.registry import Registry  # noqa: E402
import score  # noqa: E402

REG = Registry(os.path.join(HERE, "inputs", "registry_snapshot.json"))
SCHEME = {"id": 999001, "name": "Test Scheme",
          "description": "Support for women &amp; girls in Bihar.",
          "eligibility": "1.\nThe applicant must be a woman aged between 21 and 45 years.\n2.\nThe applicant must be a resident of Bihar.\n"
                         "3.\nThe applicant must hold a valid fishing licence.",
          "exclusions": "Government employees are not eligible.",
          "benefits": "Rs. 5,000 per year."}


class Fake:
    name, model = "fake", "fake-1"

    def __init__(self, answers):
        self.answers = answers

    def generate(self, system, user, schema, name):
        if name not in self.answers:
            raise ProviderError(f"no scripted answer for {name}")
        return Result(json.dumps(self.answers[name]), 100, 50, 0.01, self.model, self.name, 1)


def extraction(**over):
    base = {
        "statement_labels": [{"statement_id": f"S{i}", "label": l} for i, l in
                             enumerate(["description", "eligibility_condition", "eligibility_condition",
                                        "eligibility_condition", "exclusion", "benefit"], 1)],
        "conditions": [
            {"id": "C1", "type": "inclusion", "statement_ids": ["S2"], "evidence_quote": "must be a woman", "condition_text": "female",
             "attribute_key": "gender", "attribute_reason": "same concept", "operator": "equals", "value": "female", "unit": None,
             "negated": False, "applies_to": "applicant", "time_reference": None, "confidence": 0.95, "ambiguity": None},
            {"id": "C2", "type": "inclusion", "statement_ids": ["S2"], "evidence_quote": "aged between 21 and 45 years", "condition_text": "age 21-45",
             "attribute_key": "age", "attribute_reason": "same", "operator": "between", "value": [21, 45], "unit": "years",
             "negated": False, "applies_to": "applicant", "time_reference": None, "confidence": 0.95, "ambiguity": None},
            {"id": "C3", "type": "inclusion", "statement_ids": ["S3"], "evidence_quote": "resident of Bihar", "condition_text": "Bihar",
             "attribute_key": "state", "attribute_reason": "same", "operator": "equals", "value": "bihar", "unit": None,
             "negated": False, "applies_to": "applicant", "time_reference": None, "confidence": 0.95, "ambiguity": None},
            {"id": "C4", "type": "inclusion", "statement_ids": ["S4"], "evidence_quote": "hold a valid fishing licence", "condition_text": "fishing licence",
             "attribute_key": "new:has_valid_fishing_licence", "attribute_reason": "no existing concept", "operator": "is_true", "value": None,
             "unit": None, "negated": False, "applies_to": "applicant", "time_reference": None, "confidence": 0.9, "ambiguity": None},
            {"id": "C5", "type": "exclusion", "statement_ids": ["S5"], "evidence_quote": "Government employees are not eligible",
             "condition_text": "govt employees excluded", "attribute_key": "is_government_employee", "attribute_reason": "same",
             "operator": "is_true", "value": None, "unit": None, "negated": False, "applies_to": "applicant", "time_reference": None,
             "confidence": 0.95, "ambiguity": None}],
        "logic_nodes": [{"node_id": "N1", "op": "AND", "children": ["C1", "C2", "C3", "C4", "N2"]},
                        {"node_id": "N2", "op": "NOT", "children": ["C5"]}],
        "logic_root": "N1",
        "custom_attribute_proposals": [{"key": "new:has_valid_fishing_licence", "display_name": "Holds a valid fishing licence",
                                        "definition": "Applicant holds a currently valid fishing licence", "data_type": "boolean",
                                        "values": [], "unit": None, "synonyms": ["fisherman licence"],
                                        "related_but_distinct": ["driving licence"], "verification": "licence copy", "confidence": 0.8}],
        "documents": [], "application_requirements": [], "benefits": [{"statement_ids": ["S6"], "text": "Rs 5000"}],
        "post_approval_obligations": [], "unresolved_items": []}
    base.update(over)
    return base


def ctx(answers, tmp, review="off"):
    return Context(Fake(answers), REG, tmp, review_mode=review)


def test_offsets_survive_html_entities():
    raw = "Women &amp; girls <b>only</b>."
    clean, mp = clean_with_map(raw)
    assert clean == "Women & girls only."
    s = preprocess({"id": 1, "name": "x", "description": raw})
    hit = locate(s, ["S1"], "girls only")
    assert raw[hit[2]:hit[3]].replace("</b>", "").replace("<b>", "") == "girls only"


def test_bare_list_markers_join_their_statement():
    s = preprocess(SCHEME)
    assert [x.text for x in s.statements][1].startswith("1. The applicant must be a woman")


def test_clean_extraction_is_completed_with_exact_evidence():
    with tempfile.TemporaryDirectory() as t:
        r = process(SCHEME, ctx({"extraction": extraction()}, t))
    assert r["extraction_status"] == "completed", r["quality"]["flags"]
    c1 = r["conditions"][0]
    assert SCHEME["eligibility"][c1["source_start"]:c1["source_end"]] == "must be a woman"
    assert r["conditions"][3]["attribute_status"] == "proposed" and len(r["custom_attribute_proposals"]) == 1
    assert r["logic_tree"]["op"] == "AND"


def test_fabricated_evidence_is_flagged():
    e = extraction()
    e["conditions"][0]["evidence_quote"] = "must be a man of good standing"
    with tempfile.TemporaryDirectory() as t:
        r = process(SCHEME, ctx({"extraction": e}, t))
    assert r["conditions"][0]["evidence_status"] == "not_found" and r["extraction_status"] == "needs_review"


def test_exclusion_without_not_is_flagged():
    e = extraction(logic_nodes=[{"node_id": "N1", "op": "AND", "children": ["C1", "C2", "C3", "C4", "C5"]}])
    with tempfile.TemporaryDirectory() as t:
        r = process(SCHEME, ctx({"extraction": e}, t))
    assert any("exclusion is not under NOT" in f for f in r["quality"]["flags"])


def test_unknown_attribute_and_unplaced_condition_are_flagged():
    e = extraction()
    e["conditions"][2]["attribute_key"] = "residence_state_xyz"
    e["logic_nodes"][0]["children"].remove("C1")
    with tempfile.TemporaryDirectory() as t:
        r = process(SCHEME, ctx({"extraction": e}, t))
    f = " ".join(r["quality"]["flags"])
    assert "not in the registry" in f and "C1 (inclusion) is not placed" in f


def test_uncited_condition_statement_triggers_gap_review():
    e = extraction()
    e["conditions"] = [c for c in e["conditions"] if c["id"] != "C3"]
    e["logic_nodes"][0]["children"].remove("C3")
    gap = {"findings": [{"statement_id": "S3", "verdict": "missing_condition", "explanation": "residence"}],
           "new_conditions": [dict(extraction()["conditions"][2], id="C6")], "new_custom_attribute_proposals": []}
    with tempfile.TemporaryDirectory() as t:
        r = process(SCHEME, ctx({"extraction": e, "gap_review": gap}, t))
        assert any(c["condition_id"] == "C6" and c["added_by_gap_review"] for c in r["conditions"])
        assert "C6" in json.dumps(r["logic_tree"])
        assert r["extraction_status"] == "needs_review"          # gap-review additions are always reviewed


def test_outputs_build_all_files():
    with tempfile.TemporaryDirectory() as t:
        r = process(SCHEME, ctx({"extraction": extraction()}, t))
        os.makedirs(os.path.join(t, "schemes"))
        json.dump(r, open(os.path.join(t, "schemes", "999001.json"), "w"))
        build(t, REG, "x" * 64, os.path.join(HERE, "inputs", "catalogue.json.gz"))
        for f in ("scheme_extractions.json", "conditions.json", "attribute_registry.json", "custom_attribute_proposals.json",
                  "logic_trees.json", "unresolved_items.json", "extraction_manifest.json", "quality_report.json",
                  "cost_report.json", "failed_schemes.json", "EXTRACTION_REPORT.md"):
            assert os.path.exists(os.path.join(t, f)), f


def test_scorer_treats_exclusion_conventions_and_between_as_equal():
    with tempfile.TemporaryDirectory() as t:
        r = process(SCHEME, ctx({"extraction": extraction()}, t))
    gold = {"conditions": [
        {"id": "G1", "type": "inclusion", "statement_ids": ["S2"], "concept": "woman", "attribute_key": "gender", "operator": "equals", "value": "female"},
        {"id": "G2", "type": "inclusion", "statement_ids": ["S2"], "concept": "age", "attribute_key": "age", "operator": "greater_than_or_equal", "value": 21, "unit": "years"},
        {"id": "G3", "type": "inclusion", "statement_ids": ["S2"], "concept": "age", "attribute_key": "age", "operator": "less_than_or_equal", "value": 45, "unit": "years"},
        {"id": "G4", "type": "inclusion", "statement_ids": ["S3"], "concept": "resident of Bihar", "attribute_key": "state", "operator": "equals", "value": "bihar"},
        {"id": "G5", "type": "inclusion", "statement_ids": ["S4"], "concept": "valid fishing licence", "attribute_key": "custom:fishing_licence", "operator": "is_true", "value": None},
        {"id": "G6", "type": "inclusion", "statement_ids": ["S5"], "concept": "not a government employee", "attribute_key": "is_government_employee", "operator": "is_false", "value": None}],
        "logic": {"op": "AND", "items": ["G1", "G2", "G3", "G4", "G5", "G6"]},
        "statements": {"S1": "description", "S2": "eligibility_condition", "S3": "eligibility_condition",
                       "S4": "eligibility_condition", "S5": "exclusion", "S6": "benefit"}}
    m = score.score_split({999001: gold}, {999001: r})
    assert m["condition_recall"]["value"] == 1.0 and m["condition_precision"]["value"] == 1.0
    assert m["logic_tree_accuracy"]["value"] == 1.0 and m["negation_accuracy"]["value"] == 1.0


def test_blind_reviewer_omission_triggers_gap_and_cannot_rubber_stamp():
    """The requirement hides in the description (no earlier check looks there); only the blind reviewer finds it."""
    scheme = dict(SCHEME, description="Only residents of Bihar can apply.")
    e = extraction()                                           # complete except the description's requirement
    blind = {"requirements": [{"statement_ids": ["S1"], "kind": "inclusion", "requirement": "resident of Bihar"},
                              {"statement_ids": ["S2"], "kind": "inclusion", "requirement": "woman aged 21-45"},
                              {"statement_ids": ["S4"], "kind": "inclusion", "requirement": "fishing licence"},
                              {"statement_ids": ["S5"], "kind": "exclusion", "requirement": "not a government employee"}]}
    gap = {"findings": [{"statement_id": "S1", "verdict": "missing_condition", "explanation": "residence"}],
           "new_conditions": [dict(extraction()["conditions"][2], id="C6", statement_ids=["S1"],
                                   evidence_quote="residents of Bihar")], "new_custom_attribute_proposals": []}
    with tempfile.TemporaryDirectory() as t:
        r = process(scheme, ctx({"extraction": e, "blind_review": blind, "gap_review": gap}, t, review="risky"))
    rv = r["quality"]["independent_review"]
    assert "S1" in rv["omitted"] and "S1" not in rv["omitted_after_gap"]
    c6 = next(c for c in r["conditions"] if c["condition_id"] == "C6")
    assert c6["evidence_status"] == "verified" and r["extraction_status"] == "needs_review"


def test_logic_reconstruction_replaces_draft_tree_only_when_complete():
    better = {"logic_nodes": [{"node_id": "N1", "op": "AND", "children": ["C1", "C2", "N2", "N3"]},
                              {"node_id": "N2", "op": "OR", "children": ["C3", "C4"]},
                              {"node_id": "N3", "op": "NOT", "children": ["C5"]}], "logic_root": "N1"}
    incomplete = {"logic_nodes": [{"node_id": "N1", "op": "AND", "children": ["C1"]}], "logic_root": "N1"}
    with tempfile.TemporaryDirectory() as t:
        r = process(SCHEME, ctx({"extraction": extraction(), "logic_reconstruction": better}, t))
        assert r["quality"]["logic_pass"] == "used" and '"OR"' in json.dumps(r["logic_tree"])
        r2 = process(SCHEME, ctx({"extraction": extraction(), "logic_reconstruction": incomplete}, t))
        assert r2["quality"]["logic_pass"].startswith("not used") and '"OR"' not in json.dumps(r2["logic_tree"])


def test_agent_provider_queues_then_answers_and_runner_skips_checkpoint():
    from lee.providers import AgentProvider, AwaitingAgent
    from lee.run import run
    with tempfile.TemporaryDirectory() as q, tempfile.TemporaryDirectory() as rd:
        os.environ["LLM_AGENT_DIR"] = q
        try:
            prov = AgentProvider()
        finally:
            del os.environ["LLM_AGENT_DIR"]
        prov.current_sid = 7
        try:
            prov.generate("sys", "user", {"type": "object"}, "extraction")
            raise AssertionError("expected AwaitingAgent")
        except AwaitingAgent:
            pass
        pend = os.listdir(os.path.join(q, "pending"))
        assert len(pend) == 1 and json.load(open(os.path.join(q, "pending", pend[0])))["scheme_id"] == 7
        key = AgentProvider.key("extraction", "sys", "user")
        open(os.path.join(q, "responses", f"{key}.json"), "w").write('{"ok": true}')
        assert json.loads(prov.generate("sys", "user", {"type": "object"}, "extraction").text) == {"ok": True}
        # a scheme waiting for an answer gets no checkpoint, so a rerun continues its chain
        ctx = Context(prov, REG, rd)
        res = run([{"id": 99, "name": "x", "eligibility": "Applicant must be a farmer.", "benefits": "", "description": ""}], ctx, workers=1)
        assert res.get("waiting") == 1 and not os.listdir(os.path.join(rd, "schemes"))
