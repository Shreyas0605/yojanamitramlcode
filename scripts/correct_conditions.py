"""Correct the extracted schemes with the two-pass semantic audit.

Pass A  independent extraction under the runtime conventions (negate, operator direction,
        lifecycle / document / procedure separation, explicit exception branches).
Pass B  an independent critic that hunts for false positives/negatives against the source.
Then a deterministic post-pass that enforces the conventions mechanically, so a model slip
cannot ship: exclusion negation, numeric-operator direction, duplicate collapse,
document/procedure rules taken out of the eligibility gate.

Usage:  python3 scripts/correct_conditions.py <ids_csv|all> [workers]
Checkpoints each scheme to output/corrected/<id>.json, so a restart resumes.
"""
import json
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import extract_conditions as ec  # noqa: E402

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "output", "corrected")
SRC = os.path.join(BASE, "output", "conditions_final.json")
WORK = os.path.join(BASE, "output", "work_records.json")
# A scheme with 30+ requirements needs well over 8k output tokens; a capped answer comes back
# truncated and unparseable, so the cap is set high and can be lowered per run from the shell.
MAX_TOKENS = int(os.environ.get("AUDIT_MAX_TOKENS", "32000"))
os.makedirs(OUT, exist_ok=True)

SPEC = """[
 "id": "R1", "category": "age|income|residence|gender|caste|...", "kind": "inclusion|restriction|exclusion (display label only)",
 "subject": "applicant|parent|household|institution|...", "attribute": "snake_case concrete attribute, never a placeholder",
 "operator": "eq|ne|gte|lte|gt|lt|in|not_in|is_true|is_false|between", "value": "number|string|list|null",
 "negate": "bool: true means the condition must NOT hold to be eligible",
 "mandatory": "bool", "section": "eligibility|exclusions|documents_required|benefits|application_process",
 "applies_when": "application|enrolment|claim|renewal|any",
 "condition_text": "one sentence", "evidence": "verbatim quote from the source section",
 "nature": "objective|subjective|procedural|administrative|documentary|background",
 "confidence": "high|medium|low"
]"""

RULES = """Runtime conventions that decide correctness:
1. `kind` is only a display label. Exclusion behaviour is controlled by `negate`.
   "must not be a government employee" -> operator is_true, negate true.
2. Numeric limits encode the ALLOWED range directly: "not exceeding X" -> lte X, "below/under X" -> lt X,
   "at least X" -> gte X, "more than X" -> gt X, "between X and Y" -> between [X,Y].
   Never invert or contradict an operator; never encode an exclusion with an inverted numeric operator.
3. Every alternative route and every exception (including relaxation of a general rule) must be its own
   explicit `any` branch with applies_when, not prose inside condition_text.
4. Lifecycle, claim-time, renewal and post-enrolment clauses are NOT unconditional initial eligibility gates:
   keep them, but give them the right section and applies_when (enrolment/claim/renewal).
5. Document requirements and application-procedure steps keep section documents_required /
   application_process and must not appear as mandatory eligibility gates in the main all-tree.
6. Nothing may be invented: evidence must be verbatim from the source text below.
7. Keep every requirement that the source supports, with a unique id; every id must be used in the logic tree."""

PASS_A = """You are re-extracting the eligibility rules of one Indian government scheme from scratch.
Read every line of the source and build an atomic, faithful rule tree. Do not copy the previous
extraction blindly; use it only as a checklist of what may have been missed.

SOURCE SECTIONS
ELIGIBILITY:
{eligibility}

EXCLUSIONS:
{exclusions}

BENEFITS:
{benefits}

DOCUMENTS:
{documents}

APPLICATION PROCESS:
{process}

PREVIOUS EXTRACTION (may contain errors):
{existing}

{rules}

Requirement shape:
{spec}

logic is {{"op":"all"|"any"|"not","items":[ids or nested nodes]}}. "not" takes exactly one child.
Every requirement id must appear in the tree at least once; no orphan ids.

Return ONLY JSON:
{{"requirements": {{...}}, "logic": {{...}},
 "changes": ["one line per difference from the previous extraction"],
 "unresolved": ["anything you could not decide from the source"]}}"""

PASS_B = """You are an independent critic. The tree below was produced by another extraction pass for
this scheme. Decide whether it can produce a FALSE POSITIVE or FALSE NEGATIVE against the cited source.

SOURCE SECTIONS
ELIGIBILITY:
{eligibility}

EXCLUSIONS:
{exclusions}

BENEFITS:
{benefits}

DOCUMENTS:
{documents}

APPLICATION PROCESS:
{process}

TREE UNDER REVIEW:
{existing}

{rules}

Find, specifically: negate false on an exclusion; double negation; contradictory operators on one
attribute; duplicates; missing upper or lower bound; lost "unless"/"except"/"only if"/"provided that";
OR converted to AND; relaxations left in prose; claim/lifecycle clauses used as initial gates;
document or procedure requirements used as eligibility gates; placeholder attributes.

Correct what is wrong, keep what is right. Return ONLY JSON:
{{"requirements": {{...}}, "logic": {{...}},
 "findings": ["defect -> fix, or 'none'"],
 "changes": ["one line per correction"],
 "unresolved": ["anything genuinely ambiguous in the source"]}}"""

# ---- deterministic conventions ------------------------------------------------

NUM_RULES = (
    ("lte", re.compile(r"\b(not exceeding|up to|at most|maximum of|no more than)\b", re.I)),
    ("lt", re.compile(r"\b(below|under|less than)\b", re.I)),
    ("gte", re.compile(r"\b(at least|minimum of|not less than|no less than)\b", re.I)),
    ("gt", re.compile(r"\b(more than|greater than)\b", re.I)),
)
# a phrase and an operator that cannot both be right
CONTRADICTIONS = {
    "lte": ("gte", "gt"),
    "lt": ("gte", "gt"),
    "gte": ("lte", "lt"),
    "gt": ("lte", "lt"),
}
RANGE_KEEP = {"lte", "lt", "gte", "gt", "between"}
HAS_NUMBER = re.compile(r"\d")
# "between ₹3,00,001 and ₹6,00,000": the figure may follow a currency mark, and the decimal
# point inside "Rs. 7.50" must not cut the phrase off from its number
CURRENCY = r"(?:rs\.?|inr|₹)?\s*"
FIGURE = r"\d[\d,]*(?:\.\d+)?\s*(?:crores?|lakhs?|thousand)?"
BETWEEN_RX = re.compile(
    rf"\bbetween\b.{{0,25}}?\b(?:and|to)\b\s*{CURRENCY}({FIGURE})", re.I)
BOUND_RX = (
    r"(?:{phr}).{{0,15}}?" + CURRENCY + FIGURE
    + r"|" + CURRENCY + FIGURE + r".{{0,15}}?(?:{phr})"
)


def expected_operator(text):
    if BETWEEN_RX.search(text):
        return "between"
    for op, rx in NUM_RULES:
        if rx.search(text) and HAS_NUMBER.search(text):
            return op
    return None


# "under Section 12", "under sub-paragraph 1", "up to October 2009": the phrase points at a
# clause, a rule or a date, not at a quantity, so it states no numeric bound
NOT_A_QUANTITY = re.compile(
    r"\b(?:section|sub-?section|sub-?paragraph|sub-?clause|sub-?rule|paragraph|clause|rule"
    r"|regulation|article|schedule|annexure|chapter|act|format)\b"
    r"|\b(?:january|february|march|april|may|june|july|august|september|october|november|december)\b"
    r"|\d\s*\([a-z0-9]+\)",
    re.I,
)


def _is_quantity(snippet):
    return not NOT_A_QUANTITY.search(snippet)


def bound_spans(text):
    """Every bound the sentence states next to its number, as (operator, snippet)."""
    out = []
    m = BETWEEN_RX.search(text)
    if m and _is_quantity(text[max(0, m.start() - 10):m.end() + 12]):
        out.append(("between", m.group(0)))
    for op, rx in NUM_RULES:
        phr = rx.pattern.replace(r"\b(", "").replace(r")\b", "")
        for m in re.finditer(BOUND_RX.format(phr=phr), text, re.I):
            if _is_quantity(text[max(0, m.start() - 10):m.end() + 12]):
                out.append((op, m.group(0)))
    return out


def span_number(snippet):
    """The figure the bound phrase names, at full scale ("7.50 Lakh" is 750000)."""
    m = re.search(r"(\d[\d,]*(?:\.\d+)?)\s*(crores?|lakhs?|thousand)?", snippet, re.I)
    if not m:
        return None
    val = float(m.group(1).replace(",", ""))
    if m.group(2):
        val *= {"crore": 10_000_000, "lakh": 100_000, "thousand": 1_000}[m.group(2).lower().rstrip("s")]
    return int(val) if val == int(val) else val


def numeric_bound(text):
    """The bound the sentence states, only when the phrase sits next to its number."""
    spans = bound_spans(text)
    return spans[0][0] if spans else None


def bound_ops(text):
    """Every bound the sentence states, in the order the phrases appear."""
    return [op for op, _ in bound_spans(text)]


def contradicts(text, operator):
    """The bound the sentence states, when the stored operator is clearly the opposite one."""
    bounds = bound_ops(text)
    if len(bounds) == 1 and operator in CONTRADICTIONS.get(bounds[0], ()):
        return bounds[0]
    return None


def numbers(text):
    return {float(x) for x in re.findall(r"\d+(?:\.\d+)?", text)}


def normalise_tree(node):
    """A nested list is the same tree under AND, as normalise_logic_root documents for the root,
    so a model that returns ["R1","R2"] in place of a node cannot break the walkers below."""
    if isinstance(node, list):
        return {"op": "all", "items": [normalise_tree(x) for x in node]}
    if isinstance(node, dict):
        return {"op": node.get("op"), "items": [normalise_tree(x) for x in (node.get("items") or [])]}
    return node


def fix_conventions(rec, source_text):
    """Mechanical rules from the spec that must hold regardless of what the model returned."""
    reqs = rec["requirements"]
    rec["logic"] = normalise_tree(rec.get("logic"))
    changes, unresolved = [], []
    log = {"exclusions_fixed": [], "thresholds_fixed": [], "duplicates_collapsed": [],
           "separated_from_gate": [], "placeholders": []}

    for rid, r in reqs.items():
        text = f"{r.get('condition_text') or ''} {r.get('evidence') or ''}"
        bounds = bound_ops(text)
        want = None
        if len(bounds) == 1:
            want = bounds[0]
        elif len(bounds) > 1 and r.get("operator") in bounds:
            # the sentence states two bounds ("below X but more than Y"): log it, do not guess
            unresolved.append(f"{rid}: source states {' and '.join(bounds)}; kept {r.get('operator')}")
        if want and want != r.get("operator") and r.get("operator") in RANGE_KEEP \
                and not contradicts(text, r.get("operator")) and want != "between":
            # the sentence states one bound and the tree kept a neighbouring one: the source's own
            # operator wins, since "below 65" and "65 and below" admit different applicants
            old_op = r["operator"]
            r["operator"] = want
            changes.append(f"{rid}: operator {old_op} -> {want} (source states that bound exactly)")
            log["thresholds_fixed"].append(rid)
        if want and want != r.get("operator") and (r.get("operator") not in RANGE_KEEP
                                                   or contradicts(text, r.get("operator"))):
            old_op = r["operator"]
            r["operator"] = want
            if want in ("lte", "lt", "gte", "gt") and not isinstance(r.get("value"), (int, float)):
                nums = numbers(text)
                if len(nums) == 1:
                    r["value"] = nums.pop()
            changes.append(f"{rid}: operator {old_op} -> {want} (source states the opposite bound)")
            log["thresholds_fixed"].append(rid)
        # a limit printed as "2.5 crore" is stored at full scale: the sentence names the figure and
        # its unit, so that product is the value, whatever unit the stored number happened to use
        if isinstance(r.get("value"), (int, float)) and r.get("operator") in RANGE_KEEP:
            m = re.search(r"(\d[\d,]*(?:\.\d+)?)\s*(crore|crores|lakh|lakhs)\b", text, re.I)
            if m:
                mult = {"crore": 10_000_000, "lakh": 100_000}[m.group(2).lower().rstrip("s")]
                target = int(round(float(m.group(1).replace(",", "")) * mult))
                v = float(r["value"])
                if v > 0 and abs(v - target) > 1e-6:
                    r["value"] = target
                    changes.append(f"{rid}: value {v:g} -> {target} (source says {m.group(1)} {m.group(2)})")
                    log["thresholds_fixed"].append(rid)
        attr = str(r.get("attribute") or "")
        if not attr.strip() or attr.strip("_") in ("condition", "unknown", "other"):
            log["placeholders"].append(rid)
            unresolved.append(f"{rid}: attribute {attr!r} is a placeholder")
        # an exclusion must carry its negation, unless its own direction already encodes it
        if r.get("kind") == "exclusion" and not r.get("negate"):
            if r.get("operator") in RANGE_KEEP:
                changes.append(f"{rid}: exclusion kept as allowed-range {r['operator']} rule")
            else:
                r["negate"] = True
                changes.append(f"{rid}: exclusion had negate false -> true")
                log["exclusions_fixed"].append(rid)

    # duplicates: same attribute, operator, value and negate AND the same rule in words;
    # a shared coarse key alone does not make two different conditions one rule
    buckets, drop = {}, set()
    for rid, r in reqs.items():
        key = (r.get("attribute"), r.get("operator"), json.dumps(r.get("value"), sort_keys=True), r.get("negate"))
        text = f"{r.get('condition_text') or ''} {r.get('evidence') or ''}"
        for kept_id, kept_text in buckets.get(key, []):
            if ec.same_rule(text, kept_text):
                drop.add(rid)
                changes.append(f"{rid}: duplicate of {kept_id}; collapsed")
                log["duplicates_collapsed"].append(rid)
                break
        else:
            buckets.setdefault(key, []).append((rid, text))

    def prune(node):
        if isinstance(node, str):
            return node if node not in drop else None
        out = []
        for it in node.get("items") or []:
            p = prune(it)
            if p is not None and p not in out:
                out.append(p)
        if not out:
            return None
        return {"op": node["op"], "items": out}

    if drop:
        pruned = prune(rec["logic"])
        if pruned is not None:
            rec["logic"] = pruned
        for rid in drop:
            reqs.pop(rid, None)

    # documents and procedure rules keep their section, out of the eligibility gate
    gate = {"eligibility", "exclusions"}
    if isinstance(rec["logic"], dict):
        def keep_gate(node):
            if isinstance(node, str):
                return node if reqs.get(node, {}).get("section") in gate else None
            items = [x for x in (keep_gate(it) for it in node.get("items") or []) if x]
            return {"op": node["op"], "items": items} if items else None

        gate_tree = keep_gate(rec["logic"])
        outside = [rid for rid, r in reqs.items() if r.get("section") not in gate]
        if outside and gate_tree is None:
            # nothing in this scheme gates eligibility: the tree is empty and every rule lives
            # in its own section list
            rec["logic"] = {"op": "all", "items": []}
            rec["logic_by_section"] = {}
            for rid in outside:
                rec["logic_by_section"].setdefault(reqs[rid]["section"], []).append(rid)
            log["separated_from_gate"] = outside
            changes.append(f"scheme states no eligibility gate; {len(outside)} rule(s) kept in their sections")
        elif outside and gate_tree is not None:
            rec["logic"] = gate_tree
            rec["logic_by_section"] = {}
            for rid in outside:
                rec["logic_by_section"].setdefault(reqs[rid]["section"], []).append(rid)
            log["separated_from_gate"] = outside
            changes.append(f"kept {len(outside)} document/procedure/lifecycle rule(s) out of the eligibility gate")

    # every requirement must be reachable from the gate or from its section list
    reach = set()
    stack = [rec.get("logic")]
    while stack:
        n = stack.pop()
        if isinstance(n, str):
            reach.add(n)
        elif isinstance(n, dict):
            stack.extend(n.get("items") or [])
    for members in (rec.get("logic_by_section") or {}).values():
        reach.update(members)
    for rid, r in reqs.items():
        if rid in reach:
            continue
        if r.get("section") in gate:
            if not isinstance(rec.get("logic"), dict):
                rec["logic"] = {"op": "all", "items": [rid]}
            elif rec["logic"].get("op") == "all":
                rec["logic"].setdefault("items", []).append(rid)
            else:
                rec["logic"] = {"op": "all", "items": [rec["logic"], rid]}
        else:
            rec.setdefault("logic_by_section", {}).setdefault(r.get("section"), []).append(rid)
        changes.append(f"{rid}: was unreachable from the tree; attached under {r.get('section')}")

    # a two-bound sentence stored as a single comparison keeps a list as its value: turn the
    # ordered numeric pair into a real range, and send every other shape to a human
    for rid, r in reqs.items():
        v = r.get("value")
        if r.get("operator") not in ("lt", "lte", "gt", "gte") or not isinstance(v, list):
            continue
        nums = [x for x in v if isinstance(x, (int, float)) and not isinstance(x, bool)]
        text = f"{r.get('condition_text') or ''} {r.get('evidence') or ''}"
        if numeric_bound(text) == "between":
            pair = nums[:2] if len(nums) >= 2 else nums
            if len(pair) == 2 and pair[0] < pair[1]:
                changes.append(f"{rid}: operator {r['operator']} -> between for the stated range "
                               f"{pair[0]}-{pair[1]}")
                r["operator"] = "between"
                r["value"] = [pair[0], pair[1]]
                log.setdefault("ranges_fixed", []).append(rid)
                continue
        unresolved.append(f"{rid}: value is a list under operator {r.get('operator')} "
                          f"({v}); the bound cannot be read mechanically from it")

    # an evidence quote has to be a verbatim slice of the source; a paraphrased one is snapped to
    # the closest real sentence instead of being shipped as a quote it cannot support
    if isinstance(source_text, dict):
        src_text = "\n".join(str(v) for v in source_text.values() if v)
    else:
        src_text = str(source_text or "")
    marks = [(m.group(0), m.start(), m.end()) for m in re.finditer(r"[a-z0-9]+", src_text.lower())]
    src_words = [w for w, _, _ in marks]
    if src_words:
        for rid, r in reqs.items():
            ev_raw = r.get("evidence")
            if isinstance(ev_raw, (dict, list)):
                ev_raw = " ".join(str(v) for v in (ev_raw.values() if isinstance(ev_raw, dict)
                                                   else ev_raw))
                r["evidence"] = ev_raw
            ev = re.findall(r"[a-z0-9]+", str(ev_raw or "").lower())
            if not ev or _found_in(ev, src_words):
                continue
            # cut a verbatim window of the source that is as long as the quote, so the repair
            # keeps the quote's content instead of shrinking it to one short fragment
            start, run = None, 0
            for size in (len(ev), 10, 6, 3):
                size = min(size, len(ev))
                for i in range(len(src_words) - size + 1):
                    if src_words[i:i + size] == ev[:size]:
                        start, run = i, size
                        break
                if start is not None:
                    break
            if start is None:
                # a paraphrase shares no run of words with the source: quote the source sentence
                # that shares the most words with the rule instead of shipping a fake quote
                want = set(ev) | set(re.findall(
                    r"[a-z0-9]+", str(r.get("condition_text") or "").lower()))
                best, score = None, 0
                for sent in re.split(r"(?<=[.;:!?])\s+|\n+", src_text):
                    st = set(re.findall(r"[a-z0-9]+", sent.lower()))
                    over = len(st & want)
                    if over > score and len(sent.strip()) >= 20:
                        best, score = sent.strip(), over
                if best and score >= 3:
                    r["evidence"] = best[:400]
                    changes.append(f"{rid}: evidence replaced by the closest source sentence "
                                   f"(the model's quote was a paraphrase)")
                continue
            end = min(len(marks), start + max(len(ev), run))
            r["evidence"] = src_text[marks[start][1]:marks[end - 1][2]].strip()
            changes.append(f"{rid}: evidence snapped to the source sentence that supports it")

    # drop index entries left over from an earlier pass: they would point at ids this record no
    # longer has, without disturbing which rules the gate already kept out
    rec["logic_by_section"] = {sec: [rid for rid in ids if rid in reqs]
                               for sec, ids in (rec.get("logic_by_section") or {}).items()}

    rec["changes"] = changes + list(rec.get("changes") or [])
    rec["unresolved"] = unresolved + list(rec.get("unresolved") or [])
    rec["convention_log"] = log
    return rec


FIGURE_RX = re.compile(
    r"(?:rs\.?|inr|₹)?\s*(\d[\d,]*(?:\.\d+)?)\s*(crores?|lakhs?|thousand)?", re.I)
SCALE = {"crore": 10_000_000, "lakh": 100_000, "thousand": 1_000}


def figures(text):
    """Every figure the sentence prints, at full scale and in reading order."""
    out = []
    for m in FIGURE_RX.finditer(text):
        val = float(m.group(1).replace(",", ""))
        if m.group(2):
            val *= SCALE[m.group(2).lower().rstrip("s")]
        out.append(val)
    return out


def range_in_text(pair, text):
    """True when the sentence prints both bounds, in order: its own range, however worded."""
    lo, hi = pair
    figs = figures(text)
    starts = [i for i, f in enumerate(figs) if abs(f - lo) < 1e-6]
    return any(any(abs(f - hi) < 1e-6 for f in figs[i + 1:]) for i in starts)


def fix_range_operators(rec):
    """A stored range has to be a range the source states.

    A pair of numbers read out of the sentence (a clause number and a year, a rate and a sum)
    is not a range, and shipping one turns a procedural statement into a numeric gate. A pair the
    sentence does print, in order, is kept as written; where the sentence states one bound, that
    bound and its own figure are stored; where it states no bound the rule is the plain fact.
    """
    changes = []
    notes = []
    for rid, r in rec.get("requirements", {}).items():
        v = r.get("value")
        op = r.get("operator")
        text = f"{r.get('condition_text') or ''} {r.get('evidence') or ''}"
        # a rule that keeps one side of a range the sentence states gets the whole range
        if op in ("lt", "lte", "gt", "gte"):
            for span_op, snippet in bound_spans(text):
                if span_op != "between":
                    continue
                pair = figures(snippet)[:2]
                if len(pair) == 2 and pair[0] < pair[1]:
                    changes.append(f"{rid}: {op} {v} -> between {pair[0]:g}-{pair[1]:g} "
                                   f"(the source states a range)")
                    r["operator"], r["value"] = "between", pair
                    ops = {o for o, _ in bound_spans(text)}
                    if len(ops) > 1:
                        notes.append(f"{rid}: the sentence also states another bound "
                                     f"({', '.join(sorted(ops - {'between'}))}); "
                                     f"it needs a rule of its own")
                break
            continue
        if op not in RANGE_KEEP or not isinstance(v, list):
            continue
        if not (len(v) == 2 and all(isinstance(x, (int, float)) and not isinstance(x, bool)
                                    for x in v)) and op == "between":
            continue
        if op == "between" and len(v) == 2 and range_in_text(v, text):
            continue
        spans = bound_spans(text)
        if len(spans) == 1:
            num = span_number(spans[0][1])
            if num is not None and spans[0][0] != "between":
                changes.append(f"{rid}: {op} {v} -> {spans[0][0]} {num:g} "
                               f"(the source states one bound, not a range)")
                r["operator"], r["value"] = spans[0][0], num
                continue
            if op == "between":
                notes.append(f"{rid}: between {v} kept, but the source states one bound and no "
                             f"figure pair; check the range")
            continue
        if len(spans) > 1:
            if op == "between":
                notes.append(f"{rid}: between {v} kept as the outer envelope; the source states "
                             f"several bounds and the bands need splitting")
            continue
        changes.append(f"{rid}: {op} {v} -> is_true (the source states no range; "
                       f"the numbers in it are clause or date references)")
        r["operator"], r["value"] = "is_true", None
    if notes:
        rec["unresolved"] = list(rec.get("unresolved") or []) + notes
    if changes:
        rec["changes"] = changes + list(rec.get("changes") or [])
    return changes


OP_NOTE = re.compile(r"^(\S+):\s*source say?s?\s+'?(\w+)'?.*?(?:tree uses\s+'?(\w+)'?|kept\s+(\w+))", re.I)


def _found_in(words, source_words):
    """True when this evidence word run appears in the source text."""
    n = len(words)
    if not n:
        return False
    for size in (n, 10, 6, 3, 2):
        size = min(size, n)
        probe = words[:size]
        for i in range(len(source_words) - size + 1):
            if source_words[i:i + size] == probe:
                return True
    return False


def _side(op):
    return {"lt": "upper", "lte": "upper", "gt": "lower", "gte": "lower",
            "between": "range"}.get(str(op))


def stale_note(note, reqs):
    """True when an unresolved note describes a defect the record no longer has.

    Notes written by an earlier pass stay in the record after the rule has been repaired, so
    every note that makes a claim about the current data is checked against it before shipping.
    """
    text = str(note).strip()
    if text.lower() in ("none", "none.", "n/a", "null", ""):
        return True
    m = OP_NOTE.match(text)
    if m:
        rid, want, used, kept = m.groups()
        r = reqs.get(rid)
        if r is None:
            return False
        # drop the note when the rule now carries the operator the note says the source states,
        # when it already encodes that side of the bound (gt/gte are both a lower bound: the
        # strictness is settled by the rule's own quoted sentence, not by the note), or when the
        # rule has since been re-encoded with a different operator than the one the note saw
        cur = r.get("operator")
        if cur == want or cur != used:
            return True
        return _side(cur) is not None and _side(cur) == _side(want)
    m = re.match(r"^(\S+):\s*attribute\s+(\S+)\s+is a placeholder", text, re.I)
    if m:
        r = reqs.get(m.group(1))
        if r is None:
            return False
        attr = str(r.get("attribute") or "")
        return "__" not in attr and attr not in ("", "None", m.group(2))
    m = re.match(r"^(\S+):\s*mandatory requirement dropped without replacement:\s*(.+)", text, re.I)
    if m:
        dropped_text = m.group(2).strip().lower()
        want = set(ec._tokens(dropped_text))
        for other in reqs.values():
            have = set(ec._tokens(str(other.get("condition_text") or "")))
            if not (want and have and len(have) >= 4):
                continue
            # the statement is carried by another rule when that rule's own words sit inside
            # it ("Notarized Affidavit." inside "The applicant must submit a Notarized Affidavit.")
            if len(want & have) / len(want | have) >= 0.85 or len(want & have) / len(have) >= 0.85:
                return True
        return False
    return False


def reconcile_unresolved(rec):
    """Drop unresolved notes that no longer describe the record; keep every live one."""
    reqs = rec.get("requirements") or {}
    kept, dropped = [], 0
    for note in rec.get("unresolved") or []:
        if stale_note(note, reqs):
            dropped += 1
        else:
            kept.append(note)
    rec["unresolved"] = kept
    if dropped:
        rec["changes"] = list(rec.get("changes") or []) + [
            f"{dropped} unresolved note(s) removed: they described a defect this pass already repaired"]
    return rec


def semantic_checks(rec, source_text):
    """Findings that need a human: contradictions, missing bounds, ambiguous negations."""
    out = []
    reqs = rec["requirements"]
    by_attr = {}
    for rid, r in reqs.items():
        by_attr.setdefault(r.get("attribute"), []).append((rid, r))
    for attr, rows in by_attr.items():
        if len(rows) < 2:
            continue
        ranges = [(rid, r) for rid, r in rows if r.get("operator") in RANGE_KEEP]
        vals = []
        for rid, r in ranges:
            v = r.get("value")
            if isinstance(v, (int, float)):
                vals.append((rid, r["operator"], float(v)))
            elif isinstance(v, list) and len(v) == 2 and all(isinstance(x, (int, float)) for x in v):
                vals.append((rid, "between", float(v[0]), float(v[1])))
        if len({v[1] for v in vals}) > 1 and len(vals) > 1:
            out.append(f"{attr}: several bounds on the same attribute {vals}; check which limits apply")
    for rid, r in reqs.items():
        if r.get("negate") and r.get("operator") in RANGE_KEEP:
            out.append(f"{rid}: negated range rule; a range usually encodes the allowed window without negate")
        if r.get("operator") == "between" and not (isinstance(r.get("value"), list) and len(r["value"]) == 2):
            out.append(f"{rid}: between without a two-element range {r.get('value')!r}")
        if r.get("section") == "eligibility" and r.get("nature") in ("procedural", "administrative") \
                and r.get("applies_when") not in ("claim", "renewal", "enrolment"):
            out.append(f"{rid}: procedural rule sits in eligibility without applies_when")
    return out


def write_error(path, sid, err):
    """Record a failed attempt, but never replace a usable correction already on disk."""
    if os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as f:
                cached = json.load(f)
        except Exception:  # noqa: BLE001  unreadable checkpoint is replaced
            cached = None
        if cached and not cached.get("error"):
            return cached
    out = {"scheme_id": sid, "error": err}
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False)
    os.replace(tmp, path)
    return out


def one(rec, prev):
    sid = rec["scheme_id"]
    path = os.path.join(OUT, f"{sid}.json")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            cached = json.load(f)
        if not cached.get("error"):  # an error checkpoint is retried, not counted as a correction
            return cached
    st = ec.source_block(rec)
    fill = dict(st, rules=RULES, spec=SPEC,
                existing=json.dumps({"requirements": prev.get("requirements") or {},
                                     "logic": prev.get("logic")}, ensure_ascii=False))
    prompt_a = PASS_A.format(**fill)
    started = time.time()
    try:
        a = ec.parse_json(ec.chat(ec.MODEL, prompt_a, max_tokens=MAX_TOKENS))
    except Exception as e:  # noqa: BLE001  truncation or transport
        try:
            a = ec.parse_json(ec.chat(ec.MODEL, prompt_a + "\n\nReturn the same answer as compact "
                                      "single-line JSON, nothing truncated.", max_tokens=MAX_TOKENS))
        except Exception as e2:  # noqa: BLE001
            return write_error(path, sid, f"{type(e).__name__}: {e} / retry: {e2}")
    a = {k: a.get(k) for k in ("requirements", "logic", "changes", "unresolved")}
    a["requirements"] = a.get("requirements") or {}
    a = ec.normalise_record(a, rec.get("source_text"))
    a["requirements"], a["logic"], drops = ec.filter_unsupported(a["requirements"], a["logic"], rec)

    prompt_b = PASS_B.format(**dict(fill, existing=json.dumps(
        {"requirements": a["requirements"], "logic": a["logic"]}, ensure_ascii=False)))
    b = None
    for attempt in range(2):
        try:
            raw_b = ec.chat(ec.MODEL, prompt_b if attempt == 0 else
                            prompt_b + "\n\nReturn the same answer as compact single-line JSON, "
                                       "nothing truncated.", max_tokens=MAX_TOKENS)
            b = ec.parse_json(raw_b)
            break
        except Exception as e:  # noqa: BLE001  truncation or transport
            last_b = f"{type(e).__name__}: {e}"
    if b is None:
        return write_error(path, sid, f"review pass failed: {last_b}")
    if not (b.get("requirements") or {}):
        b["requirements"], b["logic"] = a["requirements"], a["logic"]
    b.pop("scheme_id", None)
    b["scheme_id"] = sid
    b = ec.normalise_record(b, rec.get("source_text"))
    b["requirements"], b["logic"], drops_b = ec.filter_unsupported(b["requirements"], b["logic"], rec)
    b = fix_conventions(b, rec.get("source_text"))
    fix_range_operators(b)
    b["semantic_findings"] = semantic_checks(b, rec.get("source_text"))

    # no mandatory requirement may vanish silently between the two passes
    def text_of(r):
        return f"{r.get('condition_text') or ''} {r.get('evidence') or ''}"

    new_texts = [text_of(r) for r in b["requirements"].values()]
    dropped = []
    for rid, r in (prev.get("requirements") or {}).items():
        if not r.get("mandatory"):
            continue
        if not any(ec.same_rule(text_of(r), t) for t in new_texts):
            dropped.append(f"{rid}: mandatory requirement dropped without replacement: "
                           f"{(r.get('condition_text') or '')[:90]}")
    if dropped:
        b["unresolved"] = dropped + list(b.get("unresolved") or [])
        b["needs_human_review"] = True
    b["dropped_mandatory"] = dropped
    b["problems"] = ec.validate(b["requirements"], b["logic"])
    b["changes"] = list(dict.fromkeys(list(b.get("changes") or []) + drops + drops_b))
    b["pass_a"] = {"requirements": len(a["requirements"])}
    b["model"] = ec.MODEL
    b["seconds"] = round(time.time() - started, 1)
    b["ts"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(b, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)
    return b


def main():
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    workers = int(sys.argv[2]) if len(sys.argv) > 2 else int(os.environ.get("WORKERS", "10"))
    final = {s["scheme_id"]: s for s in json.load(open(SRC, encoding="utf-8"))}
    work = {r["scheme_id"]: r for r in json.load(open(WORK, encoding="utf-8"))}
    ids = sorted(final) if which == "all" else [int(x) for x in which.split(",") if x]
    print(f"correcting {len(ids)} schemes with {workers} workers", flush=True)
    done = err = 0
    started = time.time()

    def job(sid):
        rec = dict(work[sid])
        rec["scheme_id"] = sid
        rec["requirements"] = final[sid]["requirements"]
        rec["logic"] = final[sid]["logic"]
        try:
            return sid, one(rec, final[sid])
        except Exception as e:  # noqa: BLE001  one bad scheme must not stop the whole pool
            return sid, {"error": f"{type(e).__name__}: {e}"}

    with ThreadPoolExecutor(max_workers=workers) as ex:
        for i, (sid, res) in enumerate(ex.map(job, ids), 1):
            if res.get("error"):
                err += 1
                print(f"[{i}/{len(ids)}] {sid} ERROR {res['error'][:90]}", flush=True)
            else:
                done += 1
                print(f"[{i}/{len(ids)}] {sid} reqs={len(res['requirements'])} "
                      f"fixes={len(res.get('changes') or [])} open={len(res.get('unresolved') or [])}",
                      flush=True)
    print(f"DONE ok={done} failed={err} in {round(time.time() - started)}s", flush=True)


if __name__ == "__main__":
    main()
