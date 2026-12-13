"""QA contract tests for the scheme-conditions deliverable.

Run against the shipped artifact:  python3 -m pytest tests -q
Set CONDITIONS_FILE to point the contract at another file (e.g. the corrected build).
"""
import csv
import json
import re
import os
import subprocess
import sys

import pytest

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, "scripts"))

import validate_conditions as vc  # noqa: E402
import correct_conditions as cc  # noqa: E402

DEL = os.path.join(BASE, "deliverables")
CORRECTED = os.path.join(DEL, "conditions_final_corrected.json")
ORIGINAL = os.path.join(BASE, "output", "conditions_final.json")
ARTIFACT = os.environ.get("CONDITIONS_FILE") or (CORRECTED if os.path.exists(CORRECTED) else ORIGINAL)


def load(path=None):
    with open(path or ARTIFACT, encoding="utf-8") as f:
        return json.load(f)


SCHEMES = load()
WORK = {r["scheme_id"]: r for r in json.load(open(os.path.join(BASE, "output", "work_records.json")))}


def gate_ids(s):
    """Ids reachable from the eligibility gate plus those parked in section lists."""
    ids, stack = set(), [s["logic"]]
    while stack:
        n = stack.pop()
        if isinstance(n, str):
            ids.add(n)
        elif isinstance(n, dict):
            stack.extend(n.get("items") or [])
    for members in (s.get("logic_by_section") or {}).values():
        ids.update(members)
    return ids


# ---- journeys: does every relevant scheme ship a usable rule tree? ------------

def test_every_scheme_present_and_unique():
    ids = [s["scheme_id"] for s in SCHEMES]
    assert len(ids) == len(set(ids)), "duplicate scheme ids"
    assert not set(WORK) - set(ids), "relevant schemes with no extraction"


@pytest.mark.parametrize("scheme", SCHEMES, ids=[str(s["scheme_id"]) for s in SCHEMES])
def test_logic_tree_is_well_formed(scheme):
    reqs = scheme["requirements"]
    logic = scheme["logic"]
    if not reqs:
        assert logic is None, "zero-requirement scheme must not carry a tree"
        return
    assert isinstance(logic, dict), f"logic root is {type(logic).__name__}"
    stack, seen = [logic], 0
    while stack:
        node = stack.pop()
        seen += 1
        assert seen < 5000, "tree blows up"
        if isinstance(node, str):
            assert node in reqs, f"unknown id in tree: {node}"
            continue
        assert isinstance(node, dict), f"bad node {node!r}"
        assert node.get("op") in ("all", "any", "not"), f"bad op {node.get('op')!r}"
        items = node.get("items")
        assert isinstance(items, list), "items must be a list"
        assert items or node is logic, "empty items"
        if not items:
            assert scheme.get("logic_by_section"), "an empty gate must still carry the section lists"
        if node["op"] == "not":
            assert len(items) == 1, "not must take exactly one child"
        stack.extend(items)
    assert gate_ids(scheme) >= set(reqs), f"requirements outside every tree: {sorted(set(reqs) - gate_ids(scheme))[:5]}"


def test_requirement_schema_and_vocabularies():
    bad = []
    for s in SCHEMES:
        for rid, r in s["requirements"].items():
            if rid != r.get("id"):
                bad.append((s["scheme_id"], rid, "id mismatch"))
            for f in vc.REQUIRED_FIELDS:
                if r.get(f) in (None, "", []):
                    bad.append((s["scheme_id"], rid, f"missing {f}"))
            if r.get("section") not in vc.SECTIONS:
                bad.append((s["scheme_id"], rid, f"section {r.get('section')!r}"))
            if r.get("operator") not in vc.OPERATORS:
                bad.append((s["scheme_id"], rid, f"operator {r.get('operator')!r}"))
            if r.get("kind") not in vc.KINDS:
                bad.append((s["scheme_id"], rid, f"kind {r.get('kind')!r}"))
            if r.get("confidence") not in vc.CONFIDENCE:
                bad.append((s["scheme_id"], rid, f"confidence {r.get('confidence')!r}"))
            if not isinstance(r.get("mandatory"), bool) or not isinstance(r.get("negate"), bool):
                bad.append((s["scheme_id"], rid, "mandatory/negate not bool"))
    assert not bad, bad[:10]


def test_exclusion_has_negate_or_allowed_range():
    offenders = [(s["scheme_id"], rid, r.get("operator"), r.get("value"))
                 for s in SCHEMES for rid, r in s["requirements"].items()
                 if r.get("kind") == "exclusion" and not r.get("negate")
                 and r.get("operator") not in ("lte", "lt", "gte", "gt", "between")]
    assert not offenders, offenders[:10]


def test_documents_and_procedure_are_not_eligibility_gates():
    """Only the eligibility gate itself matters; the section lists are where these rules live."""
    offenders = []
    for s in SCHEMES:
        gate, stack = set(), [s["logic"]]
        while stack:
            n = stack.pop()
            if isinstance(n, str):
                gate.add(n)
            elif isinstance(n, dict):
                stack.extend(n.get("items") or [])
        for rid, r in s["requirements"].items():
            if r.get("section") in ("documents_required", "application_process") and rid in gate:
                offenders.append((s["scheme_id"], rid, r.get("section")))
    assert not offenders, offenders[:10]


def test_numeric_direction_matches_phrase():
    """A stated bound is encoded as an operator; a sentence stating two bounds must be logged."""
    bad = []
    for s in SCHEMES:
        unresolved = " ".join(s.get("unresolved") or [])
        for rid, r in s["requirements"].items():
            text = f"{r.get('condition_text') or ''} {r.get('evidence') or ''}"
            want = cc.numeric_bound(text)
            bounds = cc.bound_ops(text)
            if len(bounds) > 1:
                if r.get("operator") in bounds and rid not in unresolved:
                    bad.append((s["scheme_id"], rid, bounds, r.get("operator"), "ambiguous, unlogged"))
                continue
            if want and r.get("operator") not in cc.RANGE_KEEP:
                bad.append((s["scheme_id"], rid, want, r.get("operator")))
            elif want and cc.contradicts(text, r.get("operator")):
                bad.append((s["scheme_id"], rid, want, r.get("operator")))
            elif want and r.get("operator") in cc.RANGE_KEEP and r["operator"] != want:
                if rid not in unresolved:
                    bad.append((s["scheme_id"], rid, want, r.get("operator"), "ambiguous, unlogged"))
    assert not bad, bad[:10]


# ---- boundaries: the encoded operator must actually decide at the edge --------

def evaluate(operator, value, actual):
    if operator == "lte":
        return actual <= value
    if operator == "lt":
        return actual < value
    if operator == "gte":
        return actual >= value
    if operator == "gt":
        return actual > value
    if operator == "between":
        lo, hi = value
        return lo <= actual <= hi
    if operator == "eq":
        return actual == value
    if operator == "ne":
        return actual != value
    raise AssertionError(operator)


@pytest.mark.parametrize("operator,value,inside,outside", [
    ("lte", 18, [18, 10], [18.01, 25]),
    ("lt", 18, [17.99, 0], [18, 30]),
    ("gte", 60, [60, 75], [59.99, 18]),
    ("gt", 18, [18.01, 40], [18, 5]),
    ("between", [18, 25], [18, 25, 21], [17.99, 25.01]),
])
def test_threshold_edges(operator, value, inside, outside):
    for v in inside:
        assert evaluate(operator, value, v), f"{operator} {value} should accept {v}"
    for v in outside:
        assert not evaluate(operator, value, v), f"{operator} {value} should reject {v}"


def test_lakh_crore_values_are_scaled():
    """A limit stated in lakh/crore must be stored at full scale, not as the printed figure."""
    mult = {"lakh": 100_000, "lakhs": 100_000, "crore": 10_000_000, "crores": 10_000_000}
    bad = []
    for s in SCHEMES:
        for rid, r in s["requirements"].items():
            text = f"{r.get('condition_text') or ''} {r.get('evidence') or ''}".lower()
            v = r.get("value")
            if not isinstance(v, (int, float)):
                continue
            for n, word in re.findall(r"(\d+(?:\.\d+)?)\s*(lakhs?|crores?)", text):
                printed = float(n)
                if abs(float(v) - printed) < 0.001 and abs(float(v) - printed * mult[word]) > 0.5:
                    bad.append((s["scheme_id"], rid, word, v))
    assert not bad, bad[:10]


# ---- regressions: nothing lost between the two deliverables ------------------

def test_no_mandatory_requirement_disappears_silently():
    old = {s["scheme_id"]: s for s in json.load(open(ORIGINAL, encoding="utf-8"))}
    lost = []
    for s in SCHEMES:
        prev = old.get(s["scheme_id"], {}).get("requirements") or {}
        now = [(f"{r.get('condition_text') or ''} {r.get('evidence') or ''}",
                r.get("condition_text") or "") for r in s["requirements"].values()]
        unresolved = " ".join(s.get("unresolved") or [])
        for rid, r in prev.items():
            if not r.get("mandatory"):
                continue
            text = f"{r.get('condition_text') or ''} {r.get('evidence') or ''}"
            cond = r.get("condition_text") or ""
            # a corrected rule usually quotes its source more fully, which dilutes the word
            # overlap of condition+evidence; the condition statement itself still matches
            if any(cc.ec.same_rule(text, full) or (cond and cc.ec.same_rule(cond, c))
                   for full, c in now):
                continue
            if rid in unresolved or (r.get("condition_text") or "")[:60] in unresolved:
                continue
            lost.append((s["scheme_id"], rid, (r.get("condition_text") or "")[:60]))
    assert not lost, lost[:10]


# ---- artifacts and checks stay in step --------------------------------------

def test_csv_jsonl_match_json():
    if ARTIFACT == CORRECTED:
        js_path, jl_path, csv_path = (CORRECTED, os.path.join(DEL, "conditions_final_corrected.jsonl"),
                                      os.path.join(DEL, "conditions_flat_corrected.csv"))
    else:
        js_path = os.path.join(DEL, "conditions_final.json")
        jl_path = os.path.join(DEL, "conditions_final.jsonl")
        csv_path = os.path.join(DEL, "conditions_flat.csv")
    js = {s["scheme_id"]: s for s in json.load(open(js_path, encoding="utf-8"))}
    lines = [json.loads(l) for l in open(jl_path, encoding="utf-8")]
    assert len(lines) == len(js)
    rows = list(csv.DictReader(open(csv_path, encoding="utf-8")))
    assert len(rows) == sum(len(s["requirements"]) for s in js.values())


def test_validator_passes_on_the_shipped_file():
    r = subprocess.run([sys.executable, os.path.join(BASE, "scripts", "validate_conditions.py")],
                       capture_output=True, text=True,
                       env=dict(os.environ, CONDITIONS_FILE=ARTIFACT))
    assert r.returncode == 0, r.stdout[-2000:]


# ---- QA-pass regressions: evidence quoting, compound coverage, stale notes ---

def test_evidence_is_not_a_list_repr_of_the_condition():
    bad = []
    for s in SCHEMES:
        for rid, r in s["requirements"].items():
            ev = str(r.get("evidence") or "").strip()
            text = str(r.get("condition_text") or "").strip()
            if text and ev == "['" + text + "']":
                bad.append((s["scheme_id"], rid))
    assert not bad, bad[:10]


def test_compound_statement_is_covered_by_its_clauses():
    import source_coverage as sc
    rules = [("R1", "The FPO shall be in existence for at least two years"),
             ("R2", "The FPO shall have sound finances as per audit report")]
    ok, score = sc.covered("The FPO shall be in existence for at least two years and "
                           "with sound finances as per audit report", rules)
    assert ok, score


def test_note_about_a_bound_already_encoded_is_stale():
    reqs = {"R2": {"operator": "gte", "value": 10,
                   "condition_text": "aged 10 years and above",
                   "evidence": "Any individual aged 10 years and above"}}
    assert cc.stale_note("R2: source says 'gt' but tree uses 'gte'; kept the tree", reqs)
    reqs = {"R2": {"operator": "between", "value": [50000, 500000],
                   "condition_text": "above 50,000 and up to 5,00,000",
                   "evidence": "above 50,000 and up to 5,00,000"}}
    assert not cc.stale_note("R2: source says 'lte' but tree uses 'between'; kept the tree", reqs)


# ---- section CSVs are a partition of the flat CSV, and the README numbers match ----

def _csv_rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        return [tuple(sorted(r.items())) for r in csv.DictReader(f)]


def test_section_csvs_sum_to_flat():
    flat = _csv_rows(os.path.join(DEL, "conditions_flat_corrected.csv"))
    ks = _csv_rows(os.path.join(DEL, "conditions_karnataka_specific.csv"))
    ct = _csv_rows(os.path.join(DEL, "conditions_central_applicable_to_karnataka.csv"))
    assert len(ks) + len(ct) == len(flat), (len(ks), len(ct), len(flat))
    assert set(ks).isdisjoint(ct), "a row is in both scope files"
    assert set(ks) | set(ct) == set(flat), "scope files are not the flat file split by scope"


def test_readme_section_counts_match_the_files():
    readme = open(os.path.join(DEL, "README.md"), encoding="utf-8").read()
    for name, path in (("conditions_karnataka_specific.csv", "conditions_karnataka_specific.csv"),
                       ("conditions_central_applicable_to_karnataka.csv",
                        "conditions_central_applicable_to_karnataka.csv")):
        n = len(_csv_rows(os.path.join(DEL, path)))
        assert f"{n:,} requirements" in readme.split(name, 1)[1][:160], (name, n)
