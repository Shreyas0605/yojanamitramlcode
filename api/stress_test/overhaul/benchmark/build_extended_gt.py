"""Assemble EXTENDED_GROUND_TRUTH.json from the per-scheme authoring modules.

Run:  ./venv/Scripts/python -I stress_test/overhaul/benchmark/build_extended_gt.py
Reads the production DB strictly read-only (table `scheme` only) to copy real scheme text.
"""
import json
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import gt_long  # noqa: E402
import gt_real  # noqa: E402
import gt_synth_a  # noqa: E402
import gt_synth_b  # noqa: E402
from gtlib import finalize  # noqa: E402

FIELD_ORDER = ["scheme_code", "name", "category", "description", "eligibility", "exclusions", "benefits",
               "documents_required", "application_process", "target_audience", "beneficiary_type", "source",
               "source_scheme_id", "phenomena", "logic", "logic_omitted", "decoys", "ground_truth"]

CONVENTIONS = {
    "units": "money in rupees per year (monthly x 12; 1 lakh = 100000; 1 crore = 10000000); land in acres (1 ha = 2.47105 acres, rounded to 2 decimals, tolerance +/-0.01); age/duration in completed years unless the dynamic_meaning names another unit",
    "operators": "the ALLOWED state is expressed positively: 'must not own land exceeding 2 ha' => land_size_acres lte 4.94; 'must not be X' => X is_false. 'below/less than' => lt, 'up to/not exceeding/not more than' => lte, 'at least/not less than' => gte, 'above/more than' => gt",
    "enum_values": "lowercase option values from ymcore/attributes.py; district values are lowercase free text",
    "fallback": "fallback_appropriate=true conditions (subjective/discretionary/procedural) have expected_operator=null and expected_value=null; they should be asked verbatim or flagged, never turned into a reusable fact",
    "dynamic": "expected_attribute=null and dynamic_attribute_required=true when no vocabulary id captures the meaning exactly; dynamic_meaning names the exact fact (and unit)",
    "applies_when": "a condition with applies_when is only evaluated when applies_when holds; otherwise it is vacuously satisfied. Conditional rules whose trigger is NOT a vocabulary fact are encoded in `logic` instead (e.g. ANY(trigger_is_false_fact, rule) or ANY(base_rule, ALL(trigger, exception_rule)))",
    "logic": "op all/any over condition ids; negation never appears as an operator (it lives in polarity/operator). Every mandatory condition appears exactly once; non-mandatory (preference) conditions are listed in logic_omitted",
    "test_values": "pass/fail are values of the expected attribute (or of the dynamic fact) evaluated with the expected operator, assuming applies_when holds; for fallback conditions true/false mean meets/does not meet",
    "acceptable_alternatives": "optional list of other encodings a grader may accept (each with a note on whether credit is full or partial)",
    "decoys": "verbatim snippets that are NOT eligibility conditions (benefit amounts, preferences, process steps, contacts, clarifications); extracting them as mandatory conditions is a false positive",
    "source_text": "verbatim substring of the named section after whitespace normalisation. Real scheme text = DB text with HTML tags stripped and whitespace collapsed; HTML entities (e.g. &amp;) were NOT decoded, and no source_text contains an entity",
    "categories": "A simple standard attribute, B custom fact, C document, D AND/OR/conditional logic, E negative/exclusion, F subjective/discretionary, G numeric threshold nuance, H long/complex scheme (used for every condition of the two >26k-character synthetic schemes); secondary_categories lists other applicable letters",
}


def build():
    schemes =gt_real.build() + gt_synth_a.build() + gt_long.build() + gt_synth_b.build()
    out = []
    for s in schemes:
        s = finalize(s)
        s.setdefault("decoys", [])
        if s["source"] != "real":
            s.pop("source_scheme_id", None)
        out.append({k: s[k] for k in FIELD_ORDER if k in s})
    out.sort(key=lambda s: s["scheme_code"])

    conds = [c for s in out for c in s["ground_truth"]]
    meta = {
        "description": "Independent extension of the extraction benchmark: 10 real schemes (copied from the scheme table) + 17 synthetic schemes. Written from scheme text only.",
        "total_schemes": len(out),
        "real_schemes": sum(1 for s in out if s["source"] == "real"),
        "synthetic_schemes": sum(1 for s in out if s["source"] == "synthetic"),
        "total_conditions": len(conds),
        "mandatory_conditions": sum(1 for c in conds if c["mandatory"]),
        "categories": dict(sorted(Counter(c["category"] for c in conds).items())),
        "nature": dict(Counter(c["nature"] for c in conds)),
        "subject": dict(Counter(c["subject"] for c in conds)),
        "sections": dict(Counter(c["section"] for c in conds)),
        "dynamic_conditions": sum(1 for c in conds if c["dynamic_attribute_required"]),
        "fallback_conditions": sum(1 for c in conds if c["fallback_appropriate"]),
        "phenomena": dict(sorted(Counter(p for s in out for p in s["phenomena"]).items())),
        "conventions": CONVENTIONS,
    }
    return {"meta": meta, "schemes": out}


if __name__ == "__main__":
    data = build()
    path = os.path.join(HERE, "EXTENDED_GROUND_TRUTH.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    m = data["meta"]
    print(f"wrote {path}: {m['total_schemes']} schemes, {m['total_conditions']} conditions")
