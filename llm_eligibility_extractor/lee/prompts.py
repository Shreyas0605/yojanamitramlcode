"""Prompts for the semantic engine (extraction, gap review, independent review)."""
from __future__ import annotations

import json

from .schema import APPLIES_TO, OPERATORS, STATEMENT_LABELS, UNITS

SYSTEM_EXTRACT = (
    "You are a senior analyst of Indian government welfare schemes. You turn official scheme text into precise, "
    "atomic, logically structured eligibility data. You never invent a requirement, never drop one, and never "
    "change its meaning. When wording is unclear you keep the original wording and flag it. You answer with one "
    "JSON object that follows the given schema exactly.")

RULES = f"""
TASK
Read every numbered statement (S-ids) of the scheme and return the JSON object described below.

1. statement_labels — give EVERY statement exactly one label from {STATEMENT_LABELS}.
   Duplicated statements still get a label. Nothing may be skipped.

2. conditions — one entry per ATOMIC, independently checkable requirement.
   Types:
   * inclusion = who qualifies;
   * exclusion = who is disqualified;
   * exception = a relaxation, exemption or alternative pathway that modifies another condition;
   * priority = a preference in selection (not a requirement).
   Split compound sentences. "a woman aged 21–45 who has been an SHG member for 2 years" gives four
   conditions: gender equals female; age between [21,45]; SHG membership is_true; SHG membership duration
   >= 2 years. Do NOT split one concept artificially, and do NOT merge independent requirements.
   NOT conditions: benefits, documents to submit, application steps, post-approval duties, descriptions.
   Put those in their own lists. A document is a condition only when holding it is itself required
   ("must possess a valid fishing licence").
   Fields:
   * id: "C1", "C2", ...
   * statement_ids: the S-ids the condition comes from.
   * evidence_quote: the SHORTEST EXACT substring of one cited statement that states the condition,
     copied character-for-character.
   * condition_text: a plain-English restatement.
   * operator: one of {OPERATORS}.
   * value: number, string, boolean, a list, or null. Money is a plain rupee number (2 lakh -> 200000).
     `between` takes [low, high], inclusive. Exclusive limits use greater_than or less_than. Keep the
     text's boundary exactly: "below 60" is less_than 60; "up to 60" is less_than_or_equal 60.
   * unit: one of {UNITS}, or null.
   * time_reference: e.g. "as on 1 January of the application year", or null.
   * applies_to: one of {APPLIES_TO}. Use the person the condition is about: "father must be a farmer"
     -> parent.
   * negated: true only when the condition itself is negated and you did not express it through the
     operator.
   * confidence: 0..1.
   * ambiguity: null, or the reason the meaning is unclear. Thresholds left to "norms" or "as
     prescribed" stay with value null and an ambiguity note. Never guess a number.
   Exclusions describe the DISQUALIFYING property: "Government employees are not eligible" ->
   type exclusion, attribute is_government_employee, operator is_true.

3. ATTRIBUTE CHOICE (attribute_key + attribute_reason):
   * Use a STANDARD key only when it is EXACTLY the same concept, unit and data type.
   * Otherwise use a listed CUSTOM key that is exactly the same concept.
   * Otherwise propose a new one: attribute_key "new:<snake_case_key>", plus ONE entry in
     custom_attribute_proposals with display_name, a precise definition, data_type, values (enum),
     unit, synonyms, related_but_distinct, verification (how it can be proven, e.g. "certificate from
     Fisheries Dept"), and confidence.
   * Never pick a key just because its name looks similar.
   * These are always DIFFERENT concepts: land ownership vs land cultivation vs tenancy; loan default vs
     earlier receipt of a loan; driving licence vs fishing licence; any certificate vs a specific
     certificate; SHG membership vs membership duration; business ownership vs business registration;
     earlier application vs earlier receipt of a benefit; income vs assets.
   * A new attribute must be one coherent, reusable concept. NEVER put a value into an attribute's name:
     no thresholds ("age_above_18", "minimum_capital_25_lakh"), states ("native_of_madhya_pradesh",
     "is_puducherry_resident"), years or classes ("pursuing_btech_3rd_4th_year"), amounts or categories.
     Use the general attribute with operator + value:
     - `age` greater_than_or_equal 18;
     - `state` equals "madhya_pradesh" for residence, domicile or nativity in a named state;
     - `social_category` in ["sc","st"];
     - `year_of_study` in [3,4];
     - `religion` in [...] when religions are listed.
     This also applies to CUSTOM keys already in the registry: do not reuse one that has a value in its
     name. Propose the general concept instead.
   * QUANTITIES are numbers, never yes/no attributes. Amounts, counts, durations, ages, years, percentages
     and distances become a numeric attribute (integer or number) with operator, value and unit. For
     example: "stayed outside the state for at most 3 months" -> new:months_outside_state
     less_than_or_equal 3 months; "minimum capital investment Rs 25 lakh" -> new:capital_investment
     greater_than_or_equal 2500000 INR.
   * ONE FACT PER CONDITION: "a regular faculty member holding a PhD" is two conditions (employment type;
     education_level equals doctorate). "Registered with the welfare board for at least 1 year" is two
     conditions (registration; registration duration >= 12 months).
   * Statements in the description or target_audience that restrict WHO may apply (e.g. "for marine
     fishermen of coastal districts") are eligibility conditions even when the eligibility section does
     not repeat them.
   * AFTER-APPROVAL RULES ARE NOT CONDITIONS. Grounds for cancelling, stopping, recovering or forfeiting a
     benefit once granted are post_approval_obligations. Examples: misconduct, false information found
     later, death, remarriage after the grant, the unit closing within N years, plagiarism, misuse of
     funds. Who may APPLY is eligibility; what happens AFTER selection is not.
   * NO META-CONDITIONS. Never invent an attribute that stands for other conditions ("meets any one of the
     following", "eligible for full assistance", "fulfils all criteria"). Structure is expressed ONLY with
     logic nodes.
   * ALTERNATIVES KEEP THEIR OWN REQUIREMENTS. When a text lists alternative categories (a), (b), (c), each
     with extra requirements, or gives a threshold that depends on a category, every alternative gets its
     own condition(s) and its own AND group inside an OR. Examples:
     - "income up to Rs 30,000 in rural areas and Rs 25,000 in urban areas" ->
       OR(AND(residence_area=rural, income<=30000), AND(residence_area=urban, income<=25000));
     - "teachers of (a) universities with NAAC accreditation or (b) deemed universities" ->
       OR(AND(category=a, naac=true), category=b).
     Never merge a list of alternatives into one vague condition.

4. LOGIC — a flat list of logic_nodes {{node_id, op: AND|OR|NOT, children}}. Children are condition ids
   or node ids. Set logic_root to the top node.
   * Include every inclusion, exclusion and exception condition; never include priorities.
   * Put exclusions under a NOT node.
   * Encode real meaning:
     - "SC or ST" -> OR;
     - "X unless Y" / "X, relaxed for Y" -> OR(X, Y), or OR(AND(base), AND(category, relaxed));
     - "if a farmer, land <= 2 acres" -> OR(NOT(farmer), land <= 2);
     - "any one of the following" -> OR;
     - "all of the following" -> AND.
   * Never flatten alternatives or exceptions into a plain AND.
   * If there is no eligibility condition at all, logic_root is null and logic_nodes is empty.

5. unresolved_items — statements whose eligibility meaning cannot be determined safely, with the reason.
   Do not silently drop anything.

OUTPUT SHAPE — exactly these keys (lists may be empty):
{{"statement_labels": [{{"statement_id": "S1", "label": "description"}}],
 "conditions": [{{"id": "C1", "type": "inclusion", "statement_ids": ["S3"], "evidence_quote": "...", "condition_text": "...",
   "attribute_key": "age", "attribute_reason": "...", "operator": "greater_than_or_equal", "value": 18, "unit": "years",
   "negated": false, "applies_to": "applicant", "time_reference": null, "confidence": 0.9, "ambiguity": null}}],
 "logic_nodes": [{{"node_id": "N1", "op": "AND", "children": ["C1", "N2"]}}, {{"node_id": "N2", "op": "NOT", "children": ["C2"]}}],
 "logic_root": "N1",
 "custom_attribute_proposals": [{{"key": "new:has_fishing_licence", "display_name": "...", "definition": "...",
   "data_type": "boolean", "values": [], "unit": null, "synonyms": [], "related_but_distinct": [], "verification": "...",
   "confidence": 0.8}}],
 "documents": [{{"statement_ids": ["S9"], "text": "..."}}], "application_requirements": [], "benefits": [],
 "post_approval_obligations": [], "unresolved_items": [{{"statement_ids": ["S5"], "reason": "..."}}]}}
data_type is one of boolean, integer, number, enum, text, date. "values" holds strings only.

Return ONLY the JSON object.
"""


def render_statements(scheme) -> str:
    out = []
    for s in scheme.statements:
        dup = f" (duplicate of {s.duplicate_of})" if s.duplicate_of else ""
        out.append(f"{s.id} [{s.section}]{dup}: {s.text}")
    return "\n".join(out)


def extraction_prompt(scheme, standard_text: str, custom_text: str) -> str:
    return (f"{RULES}\nSTANDARD ATTRIBUTES (key | label | type | values)\n{standard_text}\n\n"
            f"CUSTOM ATTRIBUTES ALREADY IN THE REGISTRY (use only if exactly the same concept)\n{custom_text}\n\n"
            f"SCHEME {scheme.scheme_id}: {scheme.name}\nSTATEMENTS\n{render_statements(scheme)}\n")


SYSTEM_GAP = ("You audit an eligibility extraction for completeness. You decide, for each listed statement, whether "
              "it states an eligibility, exclusion, exception or priority condition that the extraction missed. "
              "You never invent conditions; you answer with one JSON object following the schema.")


def gap_prompt(scheme, uncovered: list, conditions: list, standard_text: str, custom_text: str) -> str:
    have = "\n".join(f"{c['id']}: {c.get('condition_text', '')} [{', '.join(c.get('statement_ids', []))}]" for c in conditions)
    stm = "\n".join(f"{s.id} [{s.section}]: {s.text}" for s in uncovered)
    start = len(conditions) + 1
    return (f"These statements were labelled as conditions but no extracted condition cites them.\n\n"
            f"STATEMENTS TO CHECK\n{stm}\n\nCONDITIONS ALREADY EXTRACTED\n{have or '(none)'}\n\n"
            f"For each statement give verdict already_covered | not_a_condition | missing_condition | ambiguous. "
            f"For missing conditions add new_conditions (ids starting at C{start}, same field rules as the main "
            f"extraction: atomic, exact evidence_quote, operator/value/unit, attribute choice) and any "
            f"new_custom_attribute_proposals.\n\nRULES OF THE MAIN EXTRACTION\n{RULES}\n"
            f"STANDARD ATTRIBUTES\n{standard_text}\n\nCUSTOM ATTRIBUTES\n{custom_text}\n\n"
            f"FULL SCHEME FOR CONTEXT\n{render_statements(scheme)}\n")


SYSTEM_LOGIC = ("You build the logical structure of a scheme's eligibility from its complete list of atomic conditions. "
                "You do not add, remove or change conditions; you only decide how they combine (AND / OR / NOT), "
                "following the scheme text exactly. Answer with one JSON object.")


def logic_prompt(scheme, conds: list) -> str:
    lines = [f"{c['id']} [{c['type']}] ({', '.join(c.get('statement_ids') or [])}) {c.get('condition_text', '')} :: "
             f"{c.get('attribute_key')} {c.get('operator')} {json.dumps(c.get('value'), ensure_ascii=False)}"
             for c in conds if c["type"] != "priority"]
    return ("Combine these conditions into the scheme's real eligibility logic.\n"
            "* Every condition below appears exactly once (or more, if the text reuses it in several branches).\n"
            "* Exclusions go under NOT.\n"
            "* Alternatives (OR) and per-alternative requirements (OR of ANDs) follow the text.\n"
            "* Exceptions and relaxations become alternatives to the rule they relax.\n"
            "* A condition that applies only in some cases becomes OR(NOT(case), condition).\n"
            "* Use node ids N1, N2, ...\n\n"
            f"CONDITIONS\n" + "\n".join(lines) + f"\n\nSCHEME TEXT\n{render_statements(scheme)}\n\n"
            'Return {"logic_nodes": [{"node_id": "N1", "op": "AND", "children": ["C1", "N2"]}], "logic_root": "N1"}.\n')


SYSTEM_BLIND = ("You independently read an Indian government scheme and list EVERY requirement a person must meet "
                "(inclusion), every disqualification (exclusion), every relaxation/alternative pathway (exception) and "
                "every selection preference (priority), each with the S-ids it comes from. Benefits, documents to "
                "submit and application steps are not requirements unless holding/doing them is itself required. "
                "Be exhaustive: one entry per separate requirement. Answer with one JSON object.")


def blind_prompt(scheme) -> str:
    return (f"SCHEME {scheme.scheme_id}: {scheme.name}\nSTATEMENTS\n{render_statements(scheme)}\n\n"
            "Return {\"requirements\": [{\"statement_ids\": [\"S3\"], \"kind\": \"inclusion\", \"requirement\": \"...\"}]}.\n")


SYSTEM_REVIEW = ("You are an independent reviewer. You have NOT seen this extraction before and you do not trust it. "
                 "First read the scheme text yourself and decide what the eligibility rules are; then compare with the "
                 "extraction and report every omission, unsupported claim, wrong attribute, wrong operator/value/unit, "
                 "wrong negation and wrong AND/OR/NOT structure. Do not approve by default: answer 'accept' only if you "
                 "find no material issue. Answer with one JSON object following the schema.")


def review_prompt(scheme, record: dict) -> str:
    conds = [{k: c.get(k) for k in ("condition_id", "condition_type", "statement_ids", "condition_text", "attribute_key",
                                     "operator", "value", "unit", "applies_to", "ambiguity")} for c in record["conditions"]]
    return (f"SCHEME {scheme.scheme_id}: {scheme.name}\nSTATEMENTS\n{render_statements(scheme)}\n\n"
            f"EXTRACTED CONDITIONS\n{json.dumps(conds, ensure_ascii=False)}\n\n"
            f"EXTRACTED LOGIC TREE\n{json.dumps(record['logic_tree'], ensure_ascii=False)}\n\n"
            f"Report issues with severity high (changes who is eligible), medium or low.\n")
