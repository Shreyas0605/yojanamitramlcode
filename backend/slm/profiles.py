"""
Synthetic (fictional) citizen profiles for training/evaluation. No real user data is used.

    python profiles.py          -> data/profiles_synthetic.jsonl

Each profile lists facts with their KIND, exactly the distinction the ymcore store keeps:
  explicit  — the citizen stated it            derived — computed from other facts (e.g. is_widow)
  unknown   — not provided                     conflict — two sources disagree (must not be decided)
  needs_document — claimed, but a scheme may require documentary proof
Types: full, partial, missing, contradictory, previously_answered, inferable, alternative_route,
failing_mandatory, needs_documents, minimal.
Real-scheme evaluation of profiles runs through the existing E2E simulator (stress_test/overhaul/run_e2e.py),
which builds profile scenarios from each benchmark's ground truth and runs them through the real engine.
"""
from __future__ import annotations

import json
import os
import random

from dsl import CATALOGUE

HERE = os.path.dirname(os.path.abspath(__file__))
CORE = ["age", "gender", "marital_status", "social_category", "religion", "state", "residence_area",
        "annual_family_income", "education_level", "is_disabled", "is_farmer", "owns_agricultural_land",
        "land_size_acres", "is_bpl", "is_income_tax_payer", "is_government_employee", "is_student", "is_citizen"]
TYPES = ["full", "partial", "missing", "contradictory", "previously_answered", "inferable", "alternative_route",
         "failing_mandatory", "needs_documents", "minimal"]


def value(attr, rng):
    a = CATALOGUE[attr]
    if a["type"] == "bool":
        return rng.random() < 0.4
    if attr == "age":
        return rng.randint(5, 85)
    if attr == "annual_family_income":
        return rng.choice([40000, 90000, 150000, 240000, 360000, 750000, 1500000])
    if attr == "land_size_acres":
        return rng.choice([0, 0.5, 1, 2.5, 4, 8])
    if a["type"] in ("int", "float"):
        return rng.randint(0, 10)
    return rng.choice([o["value"] for o in a["options"]])


def derived(facts):
    """Facts the store derives, marked 'derived' (never stated by the citizen)."""
    out = {}
    g, m = facts.get("gender", {}).get("value"), facts.get("marital_status", {}).get("value")
    if g is not None and m is not None:
        out["is_widow"] = {"value": g == "female" and m == "widowed", "kind": "derived", "from": ["gender", "marital_status"]}
    r = facts.get("religion", {}).get("value")
    if r is not None:
        out["is_minority"] = {"value": r in ("muslim", "christian", "sikh", "buddhist", "jain", "parsi"), "kind": "derived",
                              "from": ["religion"]}
    a = facts.get("age", {}).get("value")
    if a is not None:
        out["is_senior_citizen"] = {"value": a >= 60, "kind": "derived", "from": ["age"]}
        out["is_minor"] = {"value": a < 18, "kind": "derived", "from": ["age"]}
    return out


def profile(i, kind, rng):
    facts = {k: {"value": value(k, rng), "kind": "explicit"} for k in CORE}
    notes = ""
    if kind == "partial":
        for k in rng.sample(CORE, rng.randint(6, 11)):
            facts[k] = {"value": None, "kind": "unknown"}
    elif kind == "missing":
        for k in rng.sample(CORE, rng.randint(13, 16)):
            facts[k] = {"value": None, "kind": "unknown"}
    elif kind == "minimal":
        facts = {k: v for k, v in facts.items() if k in ("age", "gender", "state")}
    elif kind == "contradictory":
        k = rng.choice(["age", "annual_family_income", "social_category", "state"])
        other = value(k, rng)
        facts[k] = {"value": None, "kind": "conflict", "sources": [{"source": "profile form", "value": facts[k]["value"]},
                                                                    {"source": "uploaded document", "value": other}]}
        notes = f"{k} conflicts between sources: must be resolved before any scheme depending on it is decided"
    elif kind == "previously_answered":
        facts["x_cond_example_good_conduct"] = {"value": True, "kind": "explicit", "answered_for_scheme": "earlier scheme"}
        notes = "a verbatim condition answer stored earlier must be reused, not asked again"
    elif kind == "inferable":
        dob_year = 2026 - facts["age"]["value"]
        facts["age"] = {"value": None, "kind": "unknown"}
        facts["date_of_birth"] = {"value": f"{dob_year}-06-15", "kind": "explicit"}
        notes = "age is not stated but follows from the date of birth: it must not be asked"
    elif kind == "alternative_route":
        facts["social_category"] = {"value": "general", "kind": "explicit"}
        facts["is_disabled"] = {"value": True, "kind": "explicit"}
        notes = "fails a category route but may qualify through a disability route (OR condition)"
    elif kind == "failing_mandatory":
        facts["is_citizen"] = {"value": False, "kind": "explicit"}
        notes = "fails a near-universal mandatory condition: schemes requiring citizenship must be 'not eligible'"
    elif kind == "needs_documents":
        facts["is_disabled"] = {"value": True, "kind": "needs_document", "document": "disability certificate"}
        notes = "the claim needs documentary proof: possibly eligible until verified, never 'verified fact'"
    facts.update(derived(facts))
    return {"profile_id": f"P{i:05d}", "type": kind, "facts": facts, "notes": notes, "fictional": True}


def main(n_per_type=200):
    rng = random.Random(99)
    rows = [profile(i * len(TYPES) + j, t, rng) for i in range(n_per_type) for j, t in enumerate(TYPES)]
    with open(os.path.join(HERE, "data", "profiles_synthetic.jsonl"), "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")
    print(f"wrote {len(rows)} fictional profiles ({n_per_type} per type x {len(TYPES)} types)")


if __name__ == "__main__":
    main()
