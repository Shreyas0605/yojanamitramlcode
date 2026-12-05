"""Automated tests for YM-SLM (run from slm/: python -m pytest -q tests)."""
import gzip
import json
import os
import random
import sys

import pytest
import torch

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import dsl  # noqa: E402
import synth  # noqa: E402
from model import Config, YMSLM  # noqa: E402

DATA = os.path.join(HERE, "data")


def jl(name, n=None):
    """Load a JSONL dataset. Large corpora are shipped gzipped (checksums in MANIFEST.sha256)."""
    path = os.path.join(DATA, name)
    opener = gzip.open if not os.path.exists(path) and os.path.exists(path + ".gz") else open
    if opener is gzip.open:
        path += ".gz"
    out = []
    with opener(path, "rt", encoding="utf-8") as fh:
        for i, line in enumerate(fh):
            if n is not None and i >= n:
                break
            out.append(json.loads(line))
    return out


# ------------------------------------------------------------------ the rule language
def test_parse_format_roundtrip():
    s = "ALL ( age >= 18 ; ANY ( social_category IN sc st ; gender = female ) ; is_income_tax_payer = no )"
    assert dsl.fmt(dsl.parse(s)) == s


def test_canonical_form_is_order_independent():
    assert dsl.same("ALL ( age >= 18 ; gender = female )", "ALL ( gender = female ; age >= 18 )")
    assert not dsl.same("ALL ( age >= 18 ; gender = female )", "ANY ( age >= 18 ; gender = female )")


@pytest.mark.parametrize("bad", ["ALL ( age >= 18", "unknown_attr = yes", "age >= abc", "gender = robot", "is_bpl = maybe"])
def test_invalid_outputs_are_rejected(bad):
    with pytest.raises(dsl.ParseError):
        dsl.parse(bad)


def test_negation_is_exact_on_every_profile():
    rng = random.Random(0)
    trees = [dsl.parse(s) for s in ["ALL ( age >= 18 ; gender = female )", "ANY ( is_bpl = yes ; annual_family_income <= 100000 )",
                                    "social_category NOTIN general", "IF ( is_farmer = yes ) THEN ( land_size_acres <= 2.5 )"]]
    for t in trees:
        for _ in range(200):
            p = {"age": rng.randint(10, 70), "gender": rng.choice(["male", "female"]), "is_bpl": rng.random() < .5,
                 "annual_family_income": rng.choice([50000, 100000, 100001]), "social_category": rng.choice(["general", "sc"]),
                 "is_farmer": rng.random() < .5, "land_size_acres": rng.choice([1, 2.5, 3])}
            assert dsl.evaluate(dsl.negate(t), p) == (not dsl.evaluate(t, p))


def test_conditional_requirement_applies_only_when_triggered():
    t = dsl.parse("IF ( is_farmer = yes ) THEN ( land_size_acres <= 2 )")
    assert dsl.evaluate(t, {"is_farmer": False, "land_size_acres": 50}) is True
    assert dsl.evaluate(t, {"is_farmer": True, "land_size_acres": 50}) is False


def test_review_is_never_decidable():
    assert dsl.evaluate(dsl.parse("ALL ( age >= 18 ; REVIEW )"), {"age": 30}) is None


def test_age_range_becomes_one_between_requirement():
    unit = {"id": "S2", "section": "eligibility", "text": "between 18 and 35 years"}
    reqs, problems = {}, []
    node = dsl.to_logic(dsl.parse("ALL ( age >= 18 ; age <= 35 ; is_citizen = yes )"), unit, reqs, problems)
    ops = sorted((r["attribute"], r["operator"], str(r["value"])) for r in reqs.values())
    assert ops == [("age", "between", "[18, 35]"), ("is_citizen", "is_true", "None")] and node["op"] == "all"


def test_conversion_uses_engine_operators():
    unit = {"id": "S3", "section": "eligibility", "text": "x"}
    r = dsl.to_requirement("R1", dsl.parse("is_income_tax_payer = no"), unit)
    assert (r["attribute"], r["operator"], r["value"]) == ("is_income_tax_payer", "is_false", None)
    r = dsl.to_requirement("R2", dsl.parse("social_category IN sc st"), unit)
    assert (r["operator"], r["value"]) == ("in", ["sc", "st"])
    r = dsl.to_requirement("R3", ("special", "COND"), unit)
    assert r["attribute"] == "__condition__" and r["condition"] is True and r["condition_text"] == "x"


# ------------------------------------------------------------------ data separation and labels
def test_training_never_uses_held_out_templates():
    assert all(not r["ood"] for r in jl("synth_train.jsonl", 20000))


def test_ood_test_uses_held_out_wording():
    assert all(r["ood"] for r in jl("synth_test_ood.jsonl"))


def test_no_ood_sentence_pattern_appears_in_training():
    train = {synth.pattern(r["input"]) for r in jl("synth_train.jsonl")}
    ood = [synth.pattern(r["input"]) for r in jl("synth_test_ood.jsonl")]
    leaked = [p for p in ood if p in train]
    assert not leaked, leaked[:3]


def test_all_synthetic_labels_parse():
    for name in ("synth_train.jsonl", "synth_test_iid.jsonl", "synth_test_ood.jsonl"):
        for r in jl(name, 5000):
            dsl.parse(r["target"])


def test_benchmark_schemes_are_not_in_training_data():
    bench = {r["scheme_id"] for r in jl("schemes_bench.jsonl")}
    train = {r["scheme_id"] for r in jl("schemes_train.jsonl")}
    val = {r["scheme_id"] for r in jl("schemes_val.jsonl")}
    assert bench and not (bench & train) and not (bench & val) and not (train & val)


def test_generator_is_deterministic():
    assert synth.unit_examples(50, 9, "train") == synth.unit_examples(50, 9, "train")


def test_exclusion_phrasing_is_labelled_as_negation():
    rng = random.Random(1)
    bank = synth.concepts(rng)
    checked = 0
    while checked < 50:
        try:
            text, sec, _, tree = synth.build_unit(synth.Ctx(rng, "train"), bank, kind="excl_sentence")
        except synth.Skip:
            continue
        assert "not" in text.lower() or "exclud" in text.lower() or "cannot" in text.lower()
        checked += 1


# ------------------------------------------------------------------ the model
def test_model_is_randomly_initialised_and_shapes_are_right():
    torch.manual_seed(0)
    m = YMSLM(Config(vocab=500, d=64, heads=2, enc_layers=1, dec_layers=1, ff=128))
    src, tgt = torch.randint(4, 500, (3, 11)), torch.randint(4, 500, (3, 7))
    assert m(src, tgt).shape == (3, 7, 500)
    assert abs(m.emb.weight.std().item() - 0.02) < 0.005          # fresh N(0, 0.02) init, nothing loaded


def test_greedy_decoding_is_deterministic():
    torch.manual_seed(0)
    m = YMSLM(Config(vocab=200, d=32, heads=2, enc_layers=1, dec_layers=1, ff=64, max_tgt=12))
    src = torch.randint(4, 200, (2, 9))
    a, _ = m.greedy(src, 1, 2)
    b, _ = m.greedy(src, 1, 2)
    assert torch.equal(a, b)


# ------------------------------------------------------------------ safety of the integration format
class FakeExtractor:
    """Extractor logic with a scripted model output (no weights needed)."""
    from infer import Extractor as _E
    inputs_for = staticmethod(_E.inputs_for)
    analyse = _E.analyse
    requirement_set = _E.requirement_set

    def __init__(self, outputs, min_conf=0.5):
        self.outputs, self.min_conf = outputs, min_conf

    def predict(self, inputs):
        res = []
        for (text, conf), _ in zip(self.outputs, inputs):
            try:
                tree, err = dsl.parse(text), None
            except dsl.ParseError as e:
                tree, err = None, str(e)
            res.append({"dsl": text, "tree": tree, "conf": conf, "error": err})
        return res


UNITS = [{"id": "S1", "section": "eligibility", "text": "The applicant must be a resident of Bihar."},
         {"id": "S2", "section": "eligibility", "text": "The applicant must be below 40 years of age."}]


def test_confident_output_gives_complete_set():
    rs = FakeExtractor([("state = bihar", 0.99), ("age < 40", 0.97)]).requirement_set(UNITS)
    assert rs["status"] == "ok" and len(rs["requirements"]) == 2


@pytest.mark.parametrize("outputs", [[("state = bihar", 0.99), ("age < 40", 0.2)],      # low confidence
                                     [("state = bihar", 0.99), ("age <", 0.99)],        # unparseable
                                     [("state = bihar", 0.99), ("REVIEW", 0.99)]])      # unsafe to interpret
def test_unsure_model_output_is_never_complete(outputs):
    rs = FakeExtractor(outputs).requirement_set(UNITS)
    assert rs["status"] == "incomplete" and rs["notes"]["complete"] is False


def test_sentence_too_long_for_the_model_is_never_complete():
    class Long(FakeExtractor):
        def predict(self, inputs):
            res = super().predict(inputs)
            res[1]["truncated"] = True
            return res
    rs = Long([("state = bihar", 0.99), ("age < 40", 0.99)]).requirement_set(UNITS)
    assert rs["status"] == "incomplete"


def test_requirement_wording_read_as_no_condition_needs_review():
    units = [{"id": "S1", "section": "eligibility", "text": "1. Applicant must have attended the training programme."},
             {"id": "S2", "section": "eligibility", "text": "The applicant must be below 40 years of age."}]
    rs = FakeExtractor([("NONE", 0.9), ("age < 40", 0.99)]).requirement_set(units)
    assert rs["status"] == "incomplete"


def test_list_group_becomes_any():
    units = [{"id": "S1", "section": "eligibility", "text": "Any of the following persons are eligible:"},
             {"id": "S2", "section": "eligibility", "text": "(a) Widows"},
             {"id": "S3", "section": "eligibility", "text": "(b) Persons with disabilities"}]
    rs = FakeExtractor([("GROUP_ANY", 0.99), ("ALL ( gender = female ; marital_status = widowed )", 0.99),
                        ("is_disabled = yes", 0.99)]).requirement_set(units)
    assert rs["logic"]["items"][0]["op"] == "any"
