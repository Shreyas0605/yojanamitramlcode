"""
Deterministic semantic guards for extracted requirements.

The language model proposes requirements; these checks verify properties that can be decided
from the source words alone and either return a precise problem description (fed back to the
model for correction) or perform a safe deterministic repair:

  * numeric direction & strictness   "not exceeding 2 hectares" must never become "> 2 ha";
                                      "below 2,50,000" is strict, "up to" is inclusive
  * negation                         must_not is only allowed with positive operators, so a
                                      double negative cannot be expressed at all
  * geographic specificity           a condition that names a state must restrict the state
  * document qualifiers              recency, Aadhaar linkage, account type must survive
  * subjective / discretionary words "genuine", "satisfactory", "viable" ... are never turned
                                      into reusable self-assessed facts
  * attribute reuse                  an existing custom attribute may only be reused for the
                                      same fact (sea-fishing is not "agricultural experience")
"""
from __future__ import annotations

import re
from typing import Iterable, Optional

from . import attributes as A

# --------------------------------------------------------------------------- #
# Text normalisation
# --------------------------------------------------------------------------- #
NUM_WORDS = {"zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
             "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "fifteen": 15, "eighteen": 18, "twenty": 20,
             "twenty-one": 21, "twenty one": 21, "twenty-five": 25, "thirty": 30, "thirty-five": 35, "forty": 40,
             "forty-five": 45, "fifty": 50, "sixty": 60, "sixty-five": 65, "seventy": 70, "hundred": 100}


def norm(s: str) -> str:
    s = (s or "").lower()
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace("–", "-").replace("—", "-")
    s = re.sub(r"\b(rs|inr|no|nos)\.\s*", r"\1 ", s)      # "Rs. 2,50,000" is not a sentence end
    s = s.replace("₹", " rs ")
    return re.sub(r"\s+", " ", s).strip()


_NUM_RE = re.compile(
    r"(?<![\w.])(\d{1,3}(?:,\d{2,3})+(?:\.\d+)?|\d+(?:\.\d+)?)\s*(lakhs?|lacs?|crores?|cr\b|thousand|k\b|%|percent)?",
    re.IGNORECASE)


def numbers_in(text: str) -> list:
    """[(value, start, end)] for every number, with Indian digit grouping and lakh/crore multipliers."""
    t = norm(text)
    out = []
    for m in _NUM_RE.finditer(t):
        raw = m.group(1).replace(",", "")
        try:
            v = float(raw)
        except ValueError:
            continue
        mult = (m.group(2) or "").lower()
        if mult.startswith(("lakh", "lac")):
            v *= 100000
        elif mult.startswith(("crore", "cr")):
            v *= 10000000
        elif mult in ("thousand", "k"):
            v *= 1000
        out.append((v, m.start(), m.end()))
    for w, n in NUM_WORDS.items():
        for m in re.finditer(rf"\b{re.escape(w)}\b", t):
            out.append((float(n), m.start(), m.end()))
    return sorted(out, key=lambda x: x[1])


# Ordered: longer / negated phrases first (they contain the shorter ones).
_BEFORE = [
    ("not less than", "gte"), ("no less than", "gte"), ("not below", "gte"), ("not under", "gte"),
    ("not more than", "lte"), ("no more than", "lte"), ("not exceeding", "lte"), ("not exceed", "lte"),
    ("not above", "lte"), ("not over", "lte"), ("does not exceed", "lte"), ("do not exceed", "lte"),
    ("should not exceed", "lte"), ("must not exceed", "lte"), ("shall not exceed", "lte"),
    ("at least", "gte"), ("atleast", "gte"), ("minimum of", "gte"), ("minimum", "gte"), ("min.", "gte"),
    ("up to", "lte"), ("upto", "lte"), ("maximum of", "lte"), ("maximum", "lte"), ("max.", "lte"),
    ("within", "lte"), ("less than", "lt"), ("lower than", "lt"), ("below", "lt"), ("under", "lt"),
    ("more than", "gt"), ("greater than", "gt"), ("higher than", "gt"), ("above", "gt"), ("exceeding", "gt"),
    ("exceeds", "gt"), ("over", "gt"),
]
_AFTER = [("or more", "gte"), ("and above", "gte"), ("or above", "gte"), ("and more", "gte"), ("plus", "gte"),
          ("or less", "lte"), ("and below", "lte"), ("or below", "lte"), ("and less", "lte")]
_BETWEEN = re.compile(r"\bbetween\b|\bfrom\s*$|\bto\s*$|-\s*$|\baged\s*$")


_NEG = re.compile(r"\b(not|no|never|cannot|neither|nor|without)\b")
_EXCL_AFTER = re.compile(r"^[^.;]{0,70}?\b(excluded|ineligible|not eligible|disqualified|debarred|"
                         r"shall not be|will not be|are not|is not|cannot)\b")
_FLIP = {"gt": "lte", "gte": "lt", "lt": "gte", "lte": "gt"}


def _clause(before: str) -> str:
    """The part of `before` that belongs to the same clause as the number."""
    cut = max(before.rfind("."), before.rfind(";"), before.rfind(","), before.rfind(":"),
              before.rfind(" and "), before.rfind(" or "), before.rfind("("))
    return before[cut + 1:] if cut >= 0 else before


def cue_for(text: str, start: int, end: int, negative_context: bool = False) -> Optional[str]:
    """The comparison the source ALLOWS for a number: gte/gt/lte/lt, 'between', or None.
    'must not own land exceeding 2 ha' -> lte; 'income above 5 lakh are excluded' -> lte."""
    op = _raw_cue(text, start, end)
    if op in (None, "between"):
        return op
    t = norm(text)
    before = _clause(t[max(0, start - 80):start])
    positions = [before.rfind(c) for c, o in _BEFORE if o == op and before.rfind(c) >= 0]
    cue_pos = max(positions) if positions else len(before)
    neg_before = bool(_NEG.search(before[:cue_pos]))
    excl_after = bool(_EXCL_AFTER.search(t[end:end + 90]))
    # an exclusion-section context only applies to descriptive clauses ("persons owning more than
    # 2 ha") — a clause with its own modal or negation ("must not own ... exceeding") already says it
    self_contained = bool(re.search(r"\b(must|should|shall|not|no|never|only)\b", before))
    neg_ctx = negative_context and not self_contained
    flips = int(neg_before) + int(excl_after or neg_ctx)
    return _FLIP[op] if flips % 2 else op


def _raw_cue(text: str, start: int, end: int) -> Optional[str]:
    t = norm(text)
    after = t[end:end + 22]
    before = t[max(0, start - 34):start]
    # "18 to 40", "18-40", "between 18 and 40"
    if re.match(r"\s*(-|to|and)\s*\d", after) or re.search(r"\bbetween\b[^.;]*$", before) \
            or re.search(r"\d\s*(-|to)\s*$", before):
        return "between"
    for cue, op in _AFTER:
        if re.match(rf"\s*(?:years?|yrs|months?|days?|acres?|hectares?|ha|%|percent|marks|rupees|rs\.?|"
                    rf"lakh|per\s+\w+|of age|\w+)?\s*{re.escape(cue)}\b", after):
            return op
    best = None
    for cue, op in _BEFORE:
        i = before.rfind(cue)
        if i < 0:
            continue
        gap = before[i + len(cue):]
        if len(gap) > 26 or re.search(r"[.;]", gap):
            continue
        if best is None or i + len(cue) > best[0]:
            best = (i + len(cue), op)
    return best[1] if best else None


# Unit factors that may separate a source number from a requirement value.
_FACTORS = (1.0, 12.0, 1 / 12.0, 2.47105, 1 / 2.47105, 100000.0, 1000.0, 10000000.0, 0.01, 100.0, 365.0, 52.0)


def _matches(v_req: float, v_src: float) -> bool:
    for f in _FACTORS:
        x = v_src * f
        if x == 0 and v_req == 0:
            return True
        if x and abs(v_req - x) / max(abs(x), 1e-9) <= 0.012:
            return True
    return False


_LOWER = {"gte", "gt"}
_UPPER = {"lte", "lt"}


def numeric_direction_problem(req: dict, text: str, negative_context: bool = False) -> Optional[str]:
    """Compare a numeric requirement with the comparison words the source uses for its number."""
    op = req.get("operator")
    if op not in ("gt", "gte", "lt", "lte", "between"):
        return None
    vals = req.get("value")
    targets = [v for v in (vals if isinstance(vals, list) else [vals]) if isinstance(v, (int, float))]
    if not targets:
        return None
    nums = numbers_in(text)
    if op == "between":
        return None
    t = float(targets[0])
    hits = [n for n in nums if _matches(t, n[0])]
    if not hits:
        return None
    cues = {cue_for(text, s, e, negative_context) for _, s, e in hits} - {None}
    if not cues or "between" in cues:
        return None
    if any(c == op for c in cues):
        return None
    c = sorted(cues)[0]
    quote = norm(text)[:160]
    if (c in _UPPER and op in _LOWER) or (c in _LOWER and op in _UPPER):
        return (f"direction is inverted: the text (\"{quote}\") sets {'an upper' if c in _UPPER else 'a lower'} "
                f"limit ({c}), but the requirement uses '{op}'. Express the ALLOWED range positively with "
                f"rule 'must' and operator '{c}'.")
    if {c, op} in ({"lt", "lte"}, {"gt", "gte"}):
        word = {"lt": "strictly below", "lte": "up to and including", "gt": "strictly above",
                "gte": "at least (including)"}[c]
        return (f"boundary: the text (\"{quote}\") means {word} the limit, so the operator must be '{c}', "
                f"not '{op}'.")
    return None


# --------------------------------------------------------------------------- #
# Negation
# --------------------------------------------------------------------------- #
POSITIVE_OPS = {"is_true", "eq", "in", "contains_any", "contains_all"}


def negation_problem(req: dict) -> Optional[str]:
    if req.get("rule") != "must_not":
        return None
    op = req.get("operator")
    if op in POSITIVE_OPS:
        return None
    if op in ("gt", "gte", "lt", "lte", "between"):
        return (f"rule 'must_not' cannot be combined with the comparison '{op}' (it hides the direction of the "
                f"limit). Write the allowed range with rule 'must', e.g. 'must not own more than 2 ha' -> "
                f"land_size_acres lte 4.94 with rule 'must'.")
    return (f"double negative: rule 'must_not' with operator '{op}'. Use rule 'must' with '{op}', or "
            f"rule 'must_not' with the positive operator.")


# --------------------------------------------------------------------------- #
# Geography
# --------------------------------------------------------------------------- #
_STATE_ALIASES = {"orissa": "odisha", "pondicherry": "puducherry", "j&k": "jammu_kashmir", "j & k": "jammu_kashmir",
                  "jammu and kashmir": "jammu_kashmir", "jammu & kashmir": "jammu_kashmir", "nct of delhi": "delhi",
                  "new delhi": "delhi", "andaman and nicobar": "andaman_nicobar", "andaman & nicobar": "andaman_nicobar",
                  "dadra and nagar haveli": "dnh_dd", "daman and diu": "dnh_dd", "uttaranchal": "uttarakhand",
                  "bengal": "west_bengal", "tamilnadu": "tamil_nadu"}


def _state_patterns() -> list:
    pats = []
    for o in A.STATIC["state"].options:
        names = {o.label.lower(), o.value.replace("_", " ")} | {s.lower() for s in getattr(o, "synonyms", ()) or ()}
        for n in names:
            if len(n) >= 3:
                pats.append((re.compile(rf"\b{re.escape(n)}\b"), o.value))
    for n, v in _STATE_ALIASES.items():
        pats.append((re.compile(rf"(?<![\w&]){re.escape(n)}(?![\w&])"), v))
    return pats


_STATE_PATS = None


def states_in(text: str) -> set:
    global _STATE_PATS
    if _STATE_PATS is None:
        _STATE_PATS = _state_patterns()
    t = norm(text)
    found = set()
    for rx, v in _STATE_PATS:
        if rx.search(t):
            found.add(v)
    # "West Bengal" must not also count as "Bengal"-only noise; "Andhra Pradesh" vs "Pradesh" handled by labels
    return found


_OTHER_PERSON = re.compile(r"\b(father|mother|parent|parents|guardian|spouse|husband|wife|son|daughter|child|"
                           r"children|ward|grandfather|grandmother|widow of|deceased)\b('s)?|\bat (?:his|her|the) "
                           r"enrolment\b|\bat birth\b", re.IGNORECASE)


def about_other_person(text: str) -> bool:
    """A residence condition about someone else (the father's domicile at enrolment) or about the past
    must not be turned into the applicant's current state of residence."""
    return bool(_OTHER_PERSON.search(text or ""))


_EXCEPTION = re.compile(r"\b(shall not apply|does not apply|will not apply|not applicable (?:to|where|in case|for)|"
                        r"exempt(?:ed)? from|is exempted|are exempted|relax(?:ed|ation|able)|except (?:where|in case|"
                        r"for|when|if)|unless|provided that|however,? (?:in case|where|for|if))\b", re.IGNORECASE)


def exception_clause(text: str) -> bool:
    """Does the sentence carve out an exception to another condition?"""
    return bool(_EXCEPTION.search(text or ""))


_PREFERENCE = re.compile(r"\b(priority|preference|preferred|preferential|weightage|precedence)\b", re.IGNORECASE)
_NOT_PREFERENCE = re.compile(r"\b(must|mandatory|compulsory|required|eligible only|only (?:those|applicants|for)|"
                             r"priority households?|priority sector|phh)\b", re.IGNORECASE)


def preference_only(text: str) -> bool:
    """'Priority will be given to ...' is a preference — never a condition that can reject anyone."""
    return bool(_PREFERENCE.search(text or "")) and not _NOT_PREFERENCE.search(text or "")


_GOVT_OF = re.compile(r"\b(?:government|govt\.?)\s+of\s+(?:the\s+)?(?:state\s+of\s+)?([a-z& ]{3,40}?)(?=[,.;:()]|\s+(?:and|has|is|was|"
                      r"through|in|for|under|to|with)\b|$)", re.IGNORECASE)
_STATE_GOVT = re.compile(r"\b([a-z ]{3,30}?)\s+(?:state\s+)?(?:government|govt\.?)\b", re.IGNORECASE)
_IMPLEMENTED_IN = re.compile(r"\b(?:implemented|applicable|available|operational|launched|introduced)\s+(?:only\s+)?in\s+"
                             r"(?:the\s+)?(?:north[- ]eastern\s+|eastern\s+|hilly\s+)?(?:states?\s+(?:of\s+)?)?([^.;]{3,200})",
                             re.IGNORECASE)
_OPEN_ALL = re.compile(r"\b(all states|any state|all over india|across (?:the )?(?:country|india)|throughout (?:the )?"
                       r"(?:country|india)|pan[- ]india|all (?:the )?states and union territories|nationwide|every state|"
                       r"all union territories)\b", re.IGNORECASE)


def scheme_states(text: str) -> set:
    """States a scheme belongs to, read from implementing-government phrases only
    ("Government of Kerala", "Kerala State Government", "implemented in the States of Assam, ...")."""
    out = set()
    for rx in (_GOVT_OF, _STATE_GOVT):
        for m in rx.finditer(text or ""):
            before = (text or "")[max(0, m.start() - 40):m.start()].lower()
            if re.search(r"\b(employee|employees|employed|servant|servants|service|pension|pensioner|retired)\b", before):
                continue          # "an employee of the Government of Karnataka" is not a residence rule
            out |= states_in(m.group(1))
    for m in _IMPLEMENTED_IN.finditer(text or ""):
        out |= states_in(m.group(1))
    return out


def open_to_all_states(text: str) -> bool:
    return bool(_OPEN_ALL.search(text or ""))


RESIDENCE_ATTRS = {"state", "is_domicile_of_state", "has_domicile_certificate", "years_in_state", "is_rural",
                   "is_urban", "residence_area", "district", "block_taluk", "is_citizen"}
_RESIDENCE_WORDS = re.compile(r"\b(resident|residents|residing|reside|resides|domicile|domiciled|native|"
                              r"permanent|belong|belongs|belonging|living|lives|settled|from|of the state)\b")


def geography_problem(req: dict, text: str, constrained_states: set) -> Optional[set]:
    """States named by a residence condition that no requirement restricts to. Returns the missing set."""
    attr = A.REGISTRY.resolve(req.get("attribute") or "")
    named = states_in(text)
    if not named:
        return None
    if attr not in RESIDENCE_ATTRS and not _RESIDENCE_WORDS.search(norm(text)):
        return None
    if attr == "state":
        return None
    missing = named - constrained_states
    return missing or None


# --------------------------------------------------------------------------- #
# Document qualifiers
# --------------------------------------------------------------------------- #
GENERIC_DOC_ATTRS = {"has_income_certificate", "has_caste_certificate", "has_bank_account", "has_aadhaar",
                     "has_domicile_certificate", "has_disability_certificate", "has_ration_card", "has_land_records",
                     "has_voter_id", "has_pan_card", "documents_available"}
_QUALIFIERS = [
    (re.compile(r"\b(?:issued|obtained|dated|made)?\s*(?:within|in)\s+(?:the\s+)?(?:last|past|preceding|previous)\s+"
                r"(\w+)\s+(months?|years?|days?)"), "recency"),
    (re.compile(r"\bnot\s+older\s+than\s+(\w+)\s+(months?|years?|days?)"), "recency"),
    (re.compile(r"\bissued\s+(?:after|on or after|since)\s+[\w ,./-]{3,30}"), "recency"),
    (re.compile(r"\bvalid\s+for\s+(?:at\s+least\s+)?(\w+)\s+(months?|years?|days?)"), "validity"),
    (re.compile(r"\b(?:linked|seeded|connected|mapped)\s+(?:with|to)\s+(?:the\s+)?(?:applicant'?s?\s+)?aadhaa?r\b|"
                r"\baadhaa?r[- ](?:linked|seeded|enabled|based)\b"), "aadhaar_link"),
    (re.compile(r"\b(current|savings|jan dhan|joint|salary|post office)\s+(?:bank\s+)?account\b"), "account_type"),
]


def qualifiers_in(text: str) -> list:
    """[(kind, phrase)] qualifiers that must survive extraction."""
    t = norm(text)
    out = []
    for rx, kind in _QUALIFIERS:
        for m in rx.finditer(t):
            out.append((kind, m.group(0).strip()))
    return out


def _qual_tokens(kind: str, phrase: str) -> set:
    p = norm(phrase)
    if kind in ("recency", "validity"):
        m = re.search(r"(\w+)\s+(month|year|day)", p)
        if m:
            n = NUM_WORDS.get(m.group(1), m.group(1))
            return {str(n).split(".")[0], m.group(2)}
        return {"issued"}
    if kind == "aadhaar_link":
        return {"aadhaar"}
    if kind == "account_type":
        return {p.split()[0]}
    return set()


def _has_prefix(label: str, prefix: str) -> bool:
    return any(w.startswith(prefix) for w in re.findall(r"[a-z0-9]+", norm(label)))


def _has_tokens(label: str, need: set) -> bool:
    t = norm(label)
    for w, n in NUM_WORDS.items():
        t = re.sub(rf"\b{re.escape(w)}\b", str(n), t)
    words = set(re.findall(r"[a-z0-9]+", t))
    words |= {w[:-1] for w in words if w.endswith("s")}
    return all(n in words for n in need)


def qualifier_problem(req: dict, text: str, attr: Optional[A.Attr]) -> Optional[str]:
    """A qualifier in the source that the chosen attribute cannot express."""
    quals = qualifiers_in(text)
    if not quals:
        return None
    aid = A.REGISTRY.resolve(req.get("attribute") or "")
    label = ""
    if attr is not None:
        label = f"{attr.label} {attr.question or ''} {attr.id}"
    for kind, phrase in quals:
        need = _qual_tokens(kind, phrase)
        if kind == "aadhaar_link":
            if aid == "aadhaar_bank_linked" or (_has_prefix(label, "aadhaar") and
                                                (_has_prefix(label, "link") or _has_prefix(label, "seed"))):
                continue
            if aid in GENERIC_DOC_ATTRS or "bank" in norm(text):
                return (f"the text requires a bank account linked with Aadhaar (\"{phrase}\"); use attribute "
                        f"'aadhaar_bank_linked' instead of '{aid}'.")
            continue
        if aid in GENERIC_DOC_ATTRS or not _has_tokens(label, need):
            return (f"the qualifier \"{phrase}\" is lost: '{aid}' cannot express it. Create an x_ attribute whose "
                    f"label and question include the qualifier (e.g. 'Has an income certificate issued within the "
                    f"last 6 months').")
    return None


# --------------------------------------------------------------------------- #
# Subjective / discretionary conditions
# --------------------------------------------------------------------------- #
_SUBJECTIVE = re.compile(
    r"\b(genuine|genuinely|commitment|committed|commit to|commits to|satisfactory|satisfactorily|sufficient|"
    r"significant|viable|viability|deserving|meritorious|indigent|good character|good conduct|good moral|"
    r"reputed|reputation|outstanding|exceptional|adequate|suitable|suitability|demonstrate[sd]?|"
    r"to the satisfaction of|at the discretion|discretion of|as may be (?:prescribed|decided|notified|specified)|"
    r"such (?:other|additional) conditions|deemed fit|considered fit|found fit|actively involved|"
    r"proven track record|interest in)\b", re.IGNORECASE)


# --------------------------------------------------------------------------- #
# Education level / course specificity
# --------------------------------------------------------------------------- #
_LEVEL = re.compile(r"\b(post[- ]?graduat\w*|pg|masters?|m\.?\s?(?:a|sc|com|tech|e|ba|phil)\b|ph\.?\s?d|doctor\w*|"
                    r"graduat\w*|bachelor\w*|degree|undergraduate|ug|diploma|iti|polytechnic|class\s*(?:x|xii|10|12|"
                    r"8|5)|(?:10|12)th|sslc|puc|higher secondary|secondary|matric\w*|engineering|medical|mbbs|"
                    r"b\.?\s?(?:a|sc|com|tech|e|ed)\b|nursing|law)\b", re.IGNORECASE)
LEVELLESS_ATTRS = {"education_status", "is_student", "institution_type", "year_of_study"}


def education_level_problem(req: dict, text: str) -> Optional[str]:
    """'Currently enrolled in a postgraduate course' must not become just 'is studying'."""
    aid = A.REGISTRY.resolve(req.get("attribute") or "")
    if aid not in LEVELLESS_ATTRS:
        return None
    m = _LEVEL.search(text or "")
    if not m:
        return None
    return (f"the condition names a course or level (\"{m.group(0)}\") but '{aid}' cannot express it — anyone "
            f"studying anything would pass. Use an x_ attribute that names it (e.g. 'Currently enrolled in a "
            f"postgraduate course'); education_level is only the highest level already COMPLETED.")


_NEG_WORD = re.compile(r"\b(?:not|never)\b|n't\b|\bno\b(?![.\-])", re.IGNORECASE)   # "without"/"non-" are fine


def negative_label_problem(label: str, question: str) -> Optional[str]:
    """Custom facts are named positively; negation belongs in rule 'must_not' (no double negatives in questions)."""
    if _NEG_WORD.search(label or "") or _NEG_WORD.search(question or ""):
        return ("name the custom attribute as the POSITIVE fact (e.g. 'Convicted of financial fraud', question "
                "'Have you ever been convicted of financial fraud?') and use rule 'must_not' — a question with "
                "'not' in it confuses applicants.")
    return None


_ORG_QUALIFIER = re.compile(r"\b(registered|engaged|working|operating|incorporated|established|experience|"
                            r"under (?:the )?\w+ act|for the welfare|in the field|sector)\b", re.IGNORECASE)


def organisation_problem(attr_id: str, text: str) -> Optional[str]:
    """'applies_as_organisation' only says "applying for an organisation"; any further qualification
    (registered under an act, engaged in a field, years of operation) needs its own attribute."""
    if attr_id != "applies_as_organisation":
        return None
    m = _ORG_QUALIFIER.search(text or "")
    if not m:
        return None
    return (f"'applies_as_organisation' only means applying for an organisation; the condition also requires "
            f"\"{m.group(0)} ...\" - split it: keep applies_as_organisation AND add an x_ attribute (rule 'must') "
            f"that names the qualification (e.g. 'Organisation is engaged in the welfare of Scheduled Tribes').")


_UNDERTAKING = re.compile(r"\b(?:will|shall)\s+(?:have\s+to\s+)?(?:agree|submit|furnish|sign|undertake|provide|"
                          r"implement|comply|execute|deposit|refund|produce|give|furnish)\b|\bundertak\w*\b|"
                          r"\bself[- ]declaration\b|\bsubmitted\s+(?:at\s+least|before|within)\b|"
                          r"\bmust\s+(?:be\s+)?submit\w*\s+(?:within|before|after)\b", re.IGNORECASE)


def undertaking(text: str) -> bool:
    """A future obligation or application formality ("will agree to sign an MoU", "shall submit details",
    "should be submitted at least one month before") is asked verbatim, never stored as a reusable fact."""
    return bool(_UNDERTAKING.search(text or ""))


_STRONG = re.compile(r"\b(?:must|should|shall)\s+(?:be|have|possess|hold|belong|reside|own|not|also)\b|"
                     r"\bonly\s+(?:those|applicants?|candidates?|you|if|such)\b|\bthen\s+only\b|\bminimum\s+of\b|"
                     r"\bat\s+least\b|\bnot\s+more\s+than\b|\bnot\s+less\s+than\b|\bnot\s+exceed|\b(?:in)?eligible\b|"
                     r"\bmandatory\b|\bcompulsory\b", re.IGNORECASE)


def strong_condition_wording(text: str) -> bool:
    """Wording that normally states a condition on the applicant."""
    return bool(_STRONG.search(text or ""))


def subjective_words(text: str) -> list:
    return sorted({m.group(0).lower() for m in _SUBJECTIVE.finditer(text or "")})


# --------------------------------------------------------------------------- #
# Attribute reuse
# --------------------------------------------------------------------------- #
_STOP = {"the", "a", "an", "of", "and", "or", "to", "in", "on", "for", "by", "with", "be", "is", "are", "must",
         "should", "shall", "have", "has", "had", "applicant", "applicants", "their", "his", "her", "any", "all",
         "who", "which", "that", "this", "as", "at", "from", "not", "no", "also", "will", "may", "can", "it",
         "its", "been", "being", "under", "such", "per", "rs", "only", "either", "both", "if", "than", "you",
         "your", "do", "does", "did", "how", "many", "much", "what", "whether", "valid", "year", "years", "number",
         "active", "currently", "current", "own", "owns", "owned", "least", "minimum", "maximum", "total", "hold",
         "holds", "possess", "possesses", "already", "other", "prior", "previous", "previously", "completed",
         "complete", "received", "receive", "receiving", "x", "ever", "member", "months", "month", "experience",
         "recognised", "recognized", "approved", "government", "govt", "state", "status", "registered",
         "registration", "certificate", "certified", "details", "applicable"}
_SYN = {"farming": "agricultur", "farm": "agricultur", "farmer": "agricultur", "farmers": "agricultur",
        "agriculture": "agricultur", "agricultural": "agricultur", "license": "licence", "fishing": "fish",
        "fisheries": "fish", "fisherman": "fish", "fishermen": "fish", "fisher": "fish", "co-operative": "cooperative",
        "metres": "metre", "meters": "metre", "meter": "metre"}


def _stem(w: str) -> str:
    w = _SYN.get(w, w)
    for suf in ("ings", "ing", "ies", "es", "s", "ed"):
        if len(w) > 4 and w.endswith(suf):
            return w[: -len(suf)]
    return w


def _toks(s: str) -> set:
    return {_stem(w) for w in re.findall(r"[a-z0-9]+", norm(s).replace("co-operative", "cooperative"))}


def salient(label: str) -> set:
    return {t for t in _toks(label) if t not in _STOP and len(t) > 1 and not t.isdigit()}


def reuse_problem(attr: A.Attr, text: str) -> Optional[str]:
    """An existing custom attribute may only be reused when its label names the same fact."""
    src = _toks(text)
    missing = sorted(t for t in salient(attr.label) if t not in src)
    if missing:
        return (f"'{attr.id}' (\"{attr.label}\") is about {', '.join(missing[:5])}, which this condition does not "
                f"mention. Do not reuse it: create a new x_ attribute that names exactly this fact.")
    return None


def numbers_mentioned(text: str) -> set:
    return {round(v, 4) for v, _, _ in numbers_in(text)}
