"""
Deterministic, behavioural scorer for requirement extraction.

It compares an extraction result file (same shape as EXTRACTION_RESULTS.json) with a ground
truth file (same shape as EXTRACTION_GROUND_TRUTH.json, optionally with a supplement that adds
logic trees / applies_when / test values) WITHOUT string-matching attribute names:

  * every ground-truth condition is turned into concrete PASS and FAIL "worlds" (consistent sets
    of profile facts at the exact boundary values: "below 2,50,000" => pass 249,999 / fail 250,000);
  * every extracted requirement whose evidence covers the condition's source text is evaluated
    with the production logic engine (ymcore.logic.evaluate_requirement) in those worlds;
  * a condition is CORRECT when some candidate requirement is MET in every pass world and
    NOT_MET in every fail world. Otherwise the scorer says why: inverted, not discriminating
    (lost specificity), boundary error, wrong attribute, dropped (NA), missed, ...

Custom (dynamic) facts are scored on the candidate's own attribute, plus a semantic check that
the attribute's label/question talks about the same thing as the source text (all salient words
of the label must occur in the source text). Subjective / discretionary conditions are correct
only when handled as a verbatim condition question (or flagged for review) — never as a reusable
self-assessed attribute and never as "not applicable".

Nothing here adjusts metrics by hand. Manual adjudications, when needed, live in a separate,
versioned JSON file and are reported next to (never instead of) the automatic numbers.
"""
from __future__ import annotations

import itertools
import json
import os
import random
import re
import sys
from datetime import date, timedelta
from typing import Any, Optional

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from ymcore import attributes as A  # noqa: E402
from ymcore import logic as L  # noqa: E402

MET, NOT_MET, UNKNOWN, NA = L.MET, L.NOT_MET, L.UNKNOWN, L.NA

# --------------------------------------------------------------------------- #
# Ground-truth attribute names -> registry ids (documented, explicit)
# --------------------------------------------------------------------------- #
GT_ATTR_MAP = {
    "residence_type": "residence_area",
    "land_holding_acres": "land_size_acres",
    "is_govt_employee": "is_government_employee",
}

HECTARE_TO_ACRE = 2.47105


def reg_attr(gt_attr: Optional[str]) -> Optional[str]:
    if not gt_attr:
        return None
    return GT_ATTR_MAP.get(gt_attr, gt_attr)


# --------------------------------------------------------------------------- #
# Text helpers
# --------------------------------------------------------------------------- #
_STOP = {"the", "a", "an", "of", "and", "or", "to", "in", "on", "for", "by", "with", "be", "is", "are", "must",
         "should", "shall", "have", "has", "had", "applicant", "applicants", "their", "his", "her", "any", "all",
         "who", "which", "that", "this", "as", "at", "from", "not", "no", "also", "will", "may", "can", "it",
         "its", "been", "being", "under", "such", "per", "rs", "inr", "only", "either", "both", "if", "than"}


def norm(s: str) -> str:
    import html as _html
    # HTML entities (&#39; in copied portal text) are the same characters as the decoded quote
    s = _html.unescape(s or "").lower().replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    s = re.sub(r"[^a-z0-9%₹]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def stem(w: str) -> str:
    for suf in ("ings", "ing", "ies", "es", "s", "ed"):
        if len(w) > 4 and w.endswith(suf):
            return w[: -len(suf)]
    return w


SYN = {"farm": "agricultur", "farmer": "agricultur", "farmers": "agricultur", "license": "licence", "fisheries": "fish", "fishing": "fish", "fisher": "fish", "fishermen": "fish",
       "fisherman": "fish", "agriculture": "agricultur", "agricultural": "agricultur", "farming": "agricultur", "certified": "certif", "certificate": "certif", "certification": "certif",
       "registered": "regist", "registration": "regist", "register": "regist", "membership": "member",
       "members": "member", "cooperative": "co operative", "co-operative": "co operative",
       "metres": "metre", "meters": "metre", "meter": "metre", "connections": "connection"}


_NUMW = {"one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6", "seven": "7", "eight": "8",
         "nine": "9", "ten": "10", "twelve": "12", "fifteen": "15", "twenty": "20", "thirty": "30"}


def toks(s: str) -> set:
    out = set()
    for w in norm(s).split():
        w = _NUMW.get(w, w)
        w = SYN.get(w, w)
        for p in w.split():
            out.add(stem(p))
    return out


def content_toks(s: str) -> set:
    return {t for t in toks(s) if t not in _STOP and len(t) > 1}


GENERIC_LABEL = {"has", "have", "valid", "applicant", "year", "years", "yr", "number", "active", "currently",
                 "current", "own", "owns", "owned", "do", "does", "you", "your", "is", "are", "how", "many",
                 "much", "what", "which", "whether", "least", "minimum", "maximum", "total", "hold", "holds",
                 "possess", "possesses", "already", "any", "other", "prior", "previous", "previously", "completed",
                 "complete", "received", "receive", "receiving", "x", "the", "a", "an", "of", "in", "or", "and",
                 "to", "for", "with", "on", "at", "by", "from", "per", "be", "been", "able", "applicant", "s",
                 "ever", "member", "months", "month", "experience", "certif", "regist", "status", "in",
                 "recognised", "recognized", "recognis", "approved", "approv", "government", "govt", "state"}


NUM_WORDS = {"one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6", "seven": "7",
             "eight": "8", "nine": "9", "ten": "10", "twelve": "12", "fifteen": "15", "twenty": "20",
             "thirty": "30"}
_QUAL_PATTERNS = [
    (re.compile(r"(?:within|in) (?:the )?(?:last|past|preceding|previous)? ?(\w+) (month|year|day)s?"), "recency"),
    (re.compile(r"not older than (\w+) (month|year|day)s?"), "recency"),
    (re.compile(r"valid for (?:at least )?(\w+) (month|year|day)s?"), "validity"),
    (re.compile(r"(?:linked|seeded|connected|mapped) (?:with|to) aadhaar|aadhaar[- ](?:linked|seeded)"), "aadhaar_link"),
    (re.compile(r"\b(current|savings|jan dhan) (?:bank )?account"), "account_type"),
]


def qualifiers_in(text: str) -> list:
    """Qualifiers that must survive extraction: [(kind, required tokens)]."""
    t = norm(text)
    out = []
    for rx, kind in _QUAL_PATTERNS:
        for m in rx.finditer(t):
            if kind in ("recency", "validity"):
                n = NUM_WORDS.get(m.group(1), m.group(1))
                out.append((kind, {n, m.group(2)}))
            elif kind == "aadhaar_link":
                out.append((kind, {"aadhaar"}))
            else:
                out.append((kind, {m.group(1).split()[0]}))
    return out


def qualifier_lost(cond_text: str, label_text: str) -> Optional[str]:
    lt = norm(label_text)
    for w, d in NUM_WORDS.items():
        lt = re.sub(rf"\b{w}\b", d, lt)
    lw = {stem(x) for x in lt.split()}
    for kind, need in qualifiers_in(cond_text):
        if not all(stem(n) in lw or n in lw or n + "s" in lw for n in need):
            return f"{kind} qualifier lost ({' '.join(sorted(need))})"
    return None


def salient_label_toks(label: str) -> set:
    return {t for t in content_toks(label) if t not in GENERIC_LABEL and not t.isdigit()}


# --------------------------------------------------------------------------- #
# Worlds
# --------------------------------------------------------------------------- #
ENUM_FAIL = {
    "gender": {"female": ["male"], "male": ["female"]},
    "residence_area": {"rural": ["urban"], "urban": ["rural"], "semi_urban": ["urban"]},
    "social_category": {"*": ["general"]},
    "marital_status": {"*": ["married", "never_married"]},
    "ration_card_type": {"bpl": ["apl"], "aay": ["apl"], "phh": ["apl"], "apl": ["bpl"]},
    "employment_status": {"unemployed": ["full_time"], "*": ["unemployed"]},
    "occupation": {"farmer": ["private_employee"], "*": ["private_employee"]},
    "state": {"*": ["kerala", "bihar"]},
}


def _state_key(v):
    a = A.STATIC["state"]
    try:
        return A.normalize(a, v)
    except Exception:
        return str(v).lower().replace(" ", "_")


def _enum_norm(attr_id, v):
    a = A.REGISTRY.get(attr_id)
    if a is None or not a.options:
        return str(v).lower()
    try:
        return A.normalize(a, v)
    except Exception:
        return str(v).lower()


def numeric_points(op, value, step):
    """(pass values, fail values) at the exact boundaries."""
    if op == "between":
        lo, hi = float(value[0]), float(value[1])
        return [lo, hi, round((lo + hi) / 2, 2)], [lo - step, hi + step]
    v = float(value)
    if op == "gte":
        return [v, v + 10 * step], [v - step]
    if op == "gt":
        return [v + step], [v]
    if op == "lte":
        return [v, max(0.0, v - 10 * step)], [v + step]
    if op == "lt":
        return [v - step], [v]
    if op == "eq":
        return [v], [v + step]
    raise ValueError(op)


def step_for(attr_id: str, rel: bool = False, value=None):
    if rel and value is not None:
        return abs(float(value if not isinstance(value, list) else value[1])) * 0.02 or 0.01
    a = A.REGISTRY.get(attr_id)
    if a is not None and a.type == A.INT:
        return 1.0
    return 0.01


def attr_worlds(attr_id: str, op: str, value: Any) -> tuple:
    """PASS/FAIL value lists for a registry attribute."""
    a = A.REGISTRY.get(attr_id)
    if op in ("is_true", "is_false") or (a is not None and a.type == A.BOOL):
        want = (op != "is_false") if op in ("is_true", "is_false") else bool(value)
        return [want], [not want]
    if a is not None and a.type in (A.INT, A.FLOAT):
        return numeric_points(op, value, step_for(attr_id))
    if a is not None and a.type == A.ENUM:
        if a.ordinal and op in ("gte", "gt", "lte", "lt"):
            order = sorted(a.ordinal, key=lambda k: a.ordinal[k])
            r = a.ordinal[_enum_norm(attr_id, value)]
            if op == "gte":
                return [o for o in order if a.ordinal[o] >= r][:2], [o for o in order if a.ordinal[o] < r][-1:]
            if op == "gt":
                return [o for o in order if a.ordinal[o] > r][:2], [o for o in order if a.ordinal[o] <= r][-1:]
            if op == "lte":
                return [o for o in order if a.ordinal[o] <= r][-2:], [o for o in order if a.ordinal[o] > r][:1]
            return [o for o in order if a.ordinal[o] < r][-2:], [o for o in order if a.ordinal[o] >= r][:1]
        vals = value if isinstance(value, list) else [value]
        vals = [_state_key(v) if attr_id == "state" else _enum_norm(attr_id, v) for v in vals]
        table = ENUM_FAIL.get(attr_id, {})
        fails = []
        for v in vals:
            fails += table.get(v, table.get("*", []))
        if not fails:
            fails = [o.value for o in a.options if o.value not in vals][:2]
        fails = [f for f in dict.fromkeys(fails) if f not in vals]
        if op in ("eq", "in"):
            return vals, fails
        if op in ("neq", "not_in"):
            return fails, vals
    if a is not None and a.type == A.TEXT and op in ("eq", "in"):
        vals = [str(v).strip().lower() for v in (value if isinstance(value, list) else [value])]
        return vals, ["some_other_place"]
    raise ValueError(f"no worlds for {attr_id} {op} {value}")


def _dob_for_age(age: float) -> str:
    t = date.today()
    y = int(age)
    try:
        d = t.replace(year=t.year - y) - timedelta(days=30)
    except ValueError:
        d = t.replace(year=t.year - y, day=28) - timedelta(days=30)
    return d.isoformat()


def expand(facts: dict) -> dict:
    """Add the related facts a consistent applicant would also have."""
    f = dict(facts)
    if "age" in f:
        f.setdefault("date_of_birth", _dob_for_age(f["age"]))
        f.setdefault("is_minor", f["age"] < 18)
        f.setdefault("is_senior_citizen", f["age"] >= 60)
    es = f.get("employment_status")
    if es is not None:
        f.setdefault("is_unemployed", es == "unemployed")
        f.setdefault("is_student", es == "student")
        f.setdefault("is_self_employed", es == "self_employed")
    oc = f.get("occupation")
    if oc is not None:
        f.setdefault("is_farmer", oc == "farmer")
        f.setdefault("is_government_employee", oc == "government_employee")
        f.setdefault("is_unemployed", oc == "unemployed")
    if f.get("is_government_employee") is True:
        f.setdefault("occupation", "government_employee")
    if f.get("is_government_employee") is False:
        f.setdefault("occupation", "private_employee")
    ra = f.get("residence_area")
    if ra is not None:
        f.setdefault("is_rural", ra == "rural")
        f.setdefault("is_urban", ra == "urban")
    rc = f.get("ration_card_type")
    if rc is not None:
        f.setdefault("is_bpl", rc in ("bpl", "aay", "phh"))
        f.setdefault("has_ration_card", rc != "none")
    ms = f.get("marital_status")
    if ms is not None:
        f.setdefault("is_widow", ms == "widowed")
        f.setdefault("is_single_woman", ms in ("widowed", "divorced", "separated", "abandoned"))
    sc = f.get("social_category")
    if sc is not None:
        f.setdefault("is_tribal", sc == "st")
    if f.get("is_minority") is False:
        f.setdefault("religion", "hindu")
    if f.get("religion") is not None:
        f.setdefault("is_minority", f["religion"] not in ("hindu",))
    if "state" in f:
        f.setdefault("is_domicile_of_state", True)
        f.setdefault("has_domicile_certificate", True)
    if "land_size_acres" in f:
        f.setdefault("owns_agricultural_land", f["land_size_acres"] > 0)
        f.setdefault("is_landless", f["land_size_acres"] == 0)
    if f.get("aadhaar_bank_linked") is not None:
        f.setdefault("has_bank_account", True)
        f.setdefault("has_aadhaar", True)
    if "disability_percentage" in f:
        f.setdefault("is_disabled", True)
    if "num_children" in f:
        f.setdefault("has_girl_child", None)
    if "education_level" in f:
        f.setdefault("education_status", "completed")
    if f.get("is_student") is True:
        f.setdefault("education_status", "pursuing")
    if f.get("is_student") is False:
        f.setdefault("education_status", "completed")
    return {k: v for k, v in f.items() if v is not None}


# --------------------------------------------------------------------------- #
# Requirement evaluation
# --------------------------------------------------------------------------- #
COND_MARKERS = ("x_cond_", "__condition__", "__unverified__")


def is_condition_question(req: dict) -> bool:
    a = str(req.get("attribute") or "")
    return a.startswith(COND_MARKERS) or bool(req.get("needs_review")) or req.get("askable") is False \
        or req.get("nature") in ("subjective", "procedural")


def eval_req(req: dict, facts: dict, *, legacy: bool) -> str:
    if legacy and not req.get("user_answerable", True):
        return NA                                   # ym-req-v2 engine semantics (logic.py:307)
    if is_condition_question(req):
        return UNKNOWN

    def lookup(attr_id):
        if attr_id in facts:
            return facts[attr_id], True
        return None, False

    try:
        return L.evaluate_requirement(req, lookup).status
    except Exception:
        return UNKNOWN


# --------------------------------------------------------------------------- #
# Matching
# --------------------------------------------------------------------------- #
def text_overlap(gt_text: str, req: dict) -> float:
    g = content_toks(gt_text)
    if not g:
        return 0.0
    r = content_toks((req.get("evidence") or "") + " " + (req.get("condition_text") or "") + " " +
                     (req.get("description") or ""))
    return len(g & r) / len(g)


def candidates(cond: dict, reqs: dict, threshold: float = 0.6) -> list:
    out = []
    src = cond["source_text"]
    want = reg_attr(cond.get("expected_attribute"))
    for rid, rq in reqs.items():
        if want in ("applies_as_organisation", "state") and rq.get("attribute") == want and                 rq.get("source") in ("ai", "geo_scheme", "geo_guard", None) and (rid == "ORG" or want == "state"):
            out.append((rid, rq, 1.0))          # scheme-level requirements (organisation / residence) by attribute
            continue
        ov = text_overlap(src, rq)
        ev = norm(rq.get("evidence", "") + " " + rq.get("condition_text", ""))
        if ov >= threshold or (norm(src) and norm(src) in ev):
            out.append((rid, rq, ov))
    return out


DOMAINS = {
    "fishing": {"fish", "sea", "marine", "boat", "trawler", "inland", "aquacultur", "fisheri"},
    "agriculture": {"agricultur", "crop", "cultivat", "agri", "kisan", "harvest", "horticultur"},
    "dairy": {"dairy", "milk", "milch", "cattle", "cow", "buffalo", "livestock"},
    "lpg": {"lpg", "gas", "cylinder", "cooking", "ujjwala"},
    "electricity": {"electricity", "electric", "grid"},
    "solar": {"solar", "rooftop", "photovoltaic"},
    "tax_business": {"gst", "udyam", "msme"},
    "licence_trade": {"professional", "trade"},
    "artisan": {"artisan", "craft", "handicraft"},
    "weaving": {"weav", "weaver", "handloom", "powerloom", "loom"},
    "fpo": {"fpo", "producer"},
    "cooperative": {"co", "operative", "cooperative"},
    "shg": {"shg"},
    "apprenticeship": {"apprentice", "apprenticeship"},
    "vehicle": {"vehicle", "car", "wheeler", "motorised", "motorized"},
    "irrigation": {"irrigat", "borewell", "well", "canal", "pond", "drip", "sprinkler", "pump"},
    "soil": {"soil"},
    "medical": {"medical", "fitness"},
    "crime": {"police", "criminal", "convicted", "fraud", "misconduct"},
}


SCHEME_CONDS: list = []          # the conditions of the scheme being scored (set by score())
SCHEME_SIBLINGS: dict = {}       # condition id -> ids in the same OR group (set by score())


def domains_of(tokens: set) -> set:
    return {d for d, words in DOMAINS.items() if tokens & words}


def dynamic_attr_ok(cond: dict, attr: Optional[A.Attr], *, reused: bool = False) -> tuple:
    """Does the custom attribute describe the condition's fact?

    * an attribute REUSED from another scheme must match precisely: every salient word of its
      label must occur in the source text (reuse of a near-miss attribute is how sea-fishing
      became "agricultural experience");
    * an attribute created for THIS condition may paraphrase, but must not substitute a
      different domain (label introduces a domain the source lacks while the source has a
      domain the label lacks)."""
    if attr is None:
        return False, "attribute unknown"
    src = toks(cond["source_text"] + " " + (cond.get("dynamic_meaning") or "") + " " +
               (cond.get("expected_question_intent") or ""))
    lab_all = toks(attr.label + " " + (attr.question or ""))
    lab_sal = salient_label_toks(attr.label)
    # the attribute must be ABOUT this condition: its salient words overlap this condition's text at least
    # as much as any other condition of the scheme (a quote covering several conditions must not credit one
    # condition's attribute to another)
    cond_sal = {t for t in content_toks(cond["source_text"]) if t not in GENERIC_LABEL}
    covered = bool(cond_sal) and len(cond_sal & lab_all) / len(cond_sal) >= 0.67
    # an attribute that names (at least 2/3 of) this condition's own words is about it — also when it ANDs it
    # with another condition into one question ("handloom weaver deriving 50% of income from weaving")
    if lab_sal and not covered:
        mine = len(lab_sal & src)
        sib = SCHEME_SIBLINGS.get(cond.get("condition_id"), set())   # OR alternatives may share one question
        best_other = max((len(lab_sal & toks(o["source_text"])) for o in SCHEME_CONDS
                          if o.get("condition_id") != cond.get("condition_id") and o.get("condition_id") not in sib),
                         default=0)
        if mine == 0 or mine < best_other:
            return False, "unrelated: attribute is about " + ", ".join(sorted(lab_sal - src)[:5])
    if reused:
        lab = salient_label_toks(attr.label)
        missing = sorted(t for t in lab if t not in src)
        if missing:
            return False, "reused attribute from another scheme; label words not in source: " + ", ".join(missing[:6])
    dl, ds = domains_of(lab_all), domains_of(src)
    if (dl - ds) and (ds - dl):
        return False, f"domain substituted: source {sorted(ds - dl)} -> attribute {sorted(dl - ds)}"
    if ds - dl:
        # only a LOST ALTERNATIVE counts ("member of an FPO or a cooperative" -> cooperative only); context
        # words the label simply leaves out ("... of the FPO") do not
        raw = norm(cond["source_text"])
        lost = []
        for d in ds - dl:
            for w in DOMAINS[d]:
                for m in re.finditer(r"\b" + re.escape(w), raw):
                    window = raw[max(0, m.start() - 30):m.end() + 30]
                    if re.search(r"\bor\b", window):
                        lost.append(d)
                        break
        if lost:
            return False, f"attribute does not cover the alternative: {sorted(set(lost))}"
    return True, ""


# ordered: the longer (negated) phrases are tested before the phrases they contain
_THRESHOLD_CUES = [
    ("not less than", "gte"), ("no less than", "gte"), ("not more than", "lte"), ("no more than", "lte"),
    ("not exceeding", "lte"), ("not exceed", "lte"), ("not above", "lte"), ("not below", "gte"),
    ("at least", "gte"), ("minimum of", "gte"), ("minimum", "gte"), ("up to", "lte"), ("upto", "lte"),
    ("maximum of", "lte"), ("maximum", "lte"), ("within", "lte"), ("less than", "lt"), ("below", "lt"),
    ("under", "lt"), ("more than", "gt"), ("above", "gt"), ("exceeding", "gt"), ("over", "gt"),
]
_AFTER_CUES = [("or more", "gte"), ("and above", "gte"), ("or above", "gte"), ("or less", "lte"),
               ("and below", "lte"), ("or below", "lte")]


def source_threshold(text: str, value) -> Optional[tuple]:
    """(op, value) the source states for a number, read from the words just around it."""
    t = norm(text)
    for w, d in NUM_WORDS.items():
        t = re.sub(rf"\b{w}\b", d, t)
    try:
        v = float(value)
    except (TypeError, ValueError):
        return None
    for m in re.finditer(r"\d+(?:\.\d+)?", t):
        if abs(float(m.group()) - v) > 1e-9:
            continue
        after = t[m.end():m.end() + 20]
        for cue, op in _AFTER_CUES:
            if cue in after:
                return op, v
        before = t[max(0, m.start() - 30):m.start()]
        best = None
        for cue, op in _THRESHOLD_CUES:
            i = before.rfind(cue)
            if i >= 0 and (best is None or i + len(cue) > best[0]):
                best = (i + len(cue), op)
        if best:
            return best[1], v
    return None


_COMPARATIVE_NEG = re.compile(r"\b(?:not|no)\s+(?:less|more|fewer|greater|lower|higher)\s+than\b|\bnot\s+"
                              r"(?:exceeding|exceed|below|above|under|over)\b", re.IGNORECASE)
_NEGW = re.compile(r"\b(?:not|never)\b|n't\b|\bno\b(?![.\-])", re.IGNORECASE)   # "without"/"non-" are not negations


def negated_label(text: str) -> bool:
    """Is the yes/no fact itself negated ("has NOT been convicted")? Comparative phrases such as
    "not less than 25 square metres" are thresholds, not negations."""
    return bool(_NEGW.search(_COMPARATIVE_NEG.sub(" ", text or "")))


_ABOVE = re.compile(r"\b(more than|above|exceed\w*|over|greater than|higher than)\b", re.IGNORECASE)
_BELOW = re.compile(r"\b(less than|below|under|fewer than|lower than)\b", re.IGNORECASE)
_AT_LEAST = re.compile(r"\b(at least|minimum|not less than|no less than|or more)\b", re.IGNORECASE)
_AT_MOST = re.compile(r"\b(up to|upto|at most|maximum|not more than|no more than|not exceeding|or less)\b", re.IGNORECASE)


def label_true_means_allowed(label: str, gt_op: str) -> bool:
    """For a yes/no attribute standing for a numeric condition: does "Yes" describe the ALLOWED side?
    "Earns more than Rs 10,000 per month" (Yes = above) vs an upper limit -> Yes is the violating side."""
    t = label or ""
    if _AT_LEAST.search(t):
        side = "ge"
    elif _AT_MOST.search(t):
        side = "le"
    elif _ABOVE.search(t):
        side = "ge"
    elif _BELOW.search(t):
        side = "le"
    else:
        return True
    allowed = "ge" if gt_op in ("gte", "gt") else ("le" if gt_op in ("lte", "lt") else None)
    return allowed is None or side == allowed


def dyn_worlds(cond: dict, req: dict, attr: Optional[A.Attr]) -> tuple:
    """PASS/FAIL facts for a custom condition, expressed on the candidate's own attribute."""
    aid = req["attribute"]
    op, val = cond["expected_operator"], cond["expected_value"]
    t = attr.type if attr else (A.FLOAT if op in L.NUMERIC_OPS else A.BOOL)
    if t in (A.INT, A.FLOAT) and op in ("is_true", "is_false") and req.get("value") is not None:
        st = source_threshold(cond["source_text"], req["value"] if not isinstance(req["value"], list) else None)
        if st is None:
            return [], []
        op, val = st
    if t == A.BOOL or op in ("is_true", "is_false"):
        flip = False
        want = op != "is_false"
        if attr is not None:
            lab = attr.label + " " + (attr.question or "")
            # negation is judged on the label (questions often add clarifications such as "(not a savings account)")
            flip = negated_label(attr.label or lab) and not negated_label(cond.get("dynamic_meaning") or "")
            if op in ("gt", "gte", "lt", "lte") and not label_true_means_allowed(lab, op):
                want = False          # the yes/no fact names the violating side ("earns more than ...")
        if flip:
            want = not want
        return [{aid: want}], [{aid: not want}]
    if t in (A.INT, A.FLOAT) and op in L.NUMERIC_OPS | {"eq"}:
        scale = 1.0
        src = cond["source_text"].lower()
        unit = (attr.unit or "").lower() if attr else ""
        if "hectare" in src and ("acre" in unit or "acre" in aid):
            scale = HECTARE_TO_ACRE
        v = [x * scale for x in val] if isinstance(val, list) else float(val) * scale
        rel = scale != 1.0
        stp = step_for(aid, rel=rel, value=v)
        if t == A.INT and not rel:
            stp = 1.0
        if rel:  # a converted value is compared with a tolerance
            if op in ("lte", "lt"):
                return [{aid: v * 0.99}], [{aid: v * 1.02}]
            if op in ("gte", "gt"):
                return [{aid: v * 1.01}], [{aid: v * 0.98}]
        p, f = numeric_points(op, v, stp)
        return [{aid: x} for x in p], [{aid: x} for x in f]
    return [], []


# --------------------------------------------------------------------------- #
# Condition scoring
# --------------------------------------------------------------------------- #
def classify_candidate(cond, rid, rq, attrs_by_id, legacy, applies_when=None, created_in=None, scheme_code=None):
    """-> (label, detail). labels: correct | inverted | not_discriminating | boundary | wrong_attribute |
    unrelated | dropped_na | not_mandatory | fallback_ok | self_assessed | inappropriate"""
    created_in = created_in or {}
    if cond.get("mandatory", True) and not rq.get("mandatory", True):
        return "not_mandatory", "a mandatory condition was extracted as optional"
    if legacy and rq.get("mandatory", True) and not rq.get("user_answerable", True):
        return "dropped_na", "user_answerable=false evaluated as not applicable"
    if cond.get("fallback_appropriate"):
        if is_condition_question(rq):
            return "fallback_ok", "asked verbatim / flagged"
        aid = str(rq.get("attribute") or "")
        if aid.startswith("x_"):
            return "self_assessed", f"subjective condition turned into reusable attribute {aid}"
        return "inappropriate", f"subjective condition mapped to {aid}"
    if is_condition_question(rq):
        # a faithful verbatim question is a safe (explicitly unresolved) representation
        return "fallback_ok", "asked verbatim as a condition question"

    gt_attr = reg_attr(cond.get("expected_attribute"))
    aid = rq.get("attribute")
    attr = attrs_by_id.get(aid) or A.REGISTRY.get(aid)
    custom = bool(aid) and str(aid).startswith("x_")
    reused = custom and created_in.get(aid) not in (None, scheme_code)
    if gt_attr and custom and (attr is None or attr.type == A.BOOL):
        # a yes/no custom attribute standing for a standard fact (e.g. "has a dependent child below 18"
        # for num_children >= 1): scored like a custom condition
        gt_attr = None
        cond = {**cond, "expected_operator": "is_true" if cond.get("polarity") != "negative" else "is_false",
                "expected_value": None}
    if not gt_attr and not custom and attr is not None and attr.type != A.BOOL \
            and cond.get("expected_operator") in ("is_true", "is_false"):
        return "unrelated", f"custom yes/no condition; requirement on {aid} captures a different fact"
    gta = A.REGISTRY.get(gt_attr) if gt_attr else None
    if gt_attr and custom and attr is not None and attr.type in (A.INT, A.FLOAT) and gta is not None \
            and gta.type in (A.INT, A.FLOAT) and cond.get("expected_operator") in L.NUMERIC_OPS:
        ok, why = dynamic_attr_ok(cond, attr, reused=reused)
        if not ok:
            return ("unrelated" if why.startswith("unrelated") else "wrong_attribute"), why
        lab = (attr.label + " " + (attr.question or "") + " " + aid).lower()
        factor = 1 / 12.0 if ("month" in lab and "income" in gt_attr) else 1.0
        val = cond["expected_value"]
        val = [v * factor for v in val] if isinstance(val, list) else float(val) * factor
        stp = 1.0 if attr.type == A.INT and factor == 1.0 else 0.01
        pv, fv = numeric_points(cond["expected_operator"], val, stp)
        rp = [eval_req(rq, {aid: v}, legacy=legacy) for v in pv]
        rf = [eval_req(rq, {aid: v}, legacy=legacy) for v in fv]
        if all(x == MET for x in rp) and all(x == NOT_MET for x in rf):
            return "correct", "custom numeric attribute (unit-converted)"
        if all(x == NOT_MET for x in rp) and all(x == MET for x in rf):
            return "inverted", "passes exactly the applicants it should reject"
        return "boundary", f"pass {rp}; fail {rf}"
    if gt_attr:
        try:
            pv, fv = attr_worlds(gt_attr, cond["expected_operator"], cond["expected_value"])
        except Exception as e:
            return "unscorable", f"no worlds: {e}"
        passes = [expand({gt_attr: v}) for v in pv]
        fails = [expand({gt_attr: v}) for v in fv]
    else:
        if custom or (attr is not None and attr.dynamic):
            ok, why = dynamic_attr_ok(cond, attr, reused=reused)
            if not ok:
                return ("unrelated" if why.startswith("unrelated") else "wrong_attribute"), why
        lost = qualifier_lost(cond["source_text"], (attr.label + " " + (attr.question or "")) if attr else str(aid))
        if lost:
            return "not_discriminating", lost
        passes, fails = dyn_worlds(cond, rq, attr)
        if not passes:
            return "unscorable", "no worlds for custom condition"
    if not applies_when and rq.get("applies_when"):
        applies_when = rq["applies_when"]   # body tested where the rule applies (condition itself unverified)
    if applies_when:
        # conditional rule: when it does not apply, the requirement must not fail the applicant
        aw_attr = reg_attr(applies_when["attribute"])
        try:
            apv, afv = attr_worlds(aw_attr, applies_when["operator"], applies_when["value"])
        except Exception:
            apv, afv = [], []
        passes = [expand({**p, aw_attr: apv[0]}) for p in passes] if apv else passes
        fails = [expand({**f, aw_attr: apv[0]}) for f in fails] if apv else fails
        off = [expand({**f, aw_attr: afv[0]}) for f in fails] if afv else []
    else:
        off = []
    rp = [eval_req(rq, w, legacy=legacy) for w in passes]
    rf = [eval_req(rq, w, legacy=legacy) for w in fails]
    ro = [eval_req(rq, w, legacy=legacy) for w in off]
    if all(x == UNKNOWN for x in rp + rf):
        return "unrelated", "requirement does not depend on the condition's facts"
    if all(x == NA for x in rp + rf):
        return "dropped_na", "evaluates as not applicable"
    if any(x == NOT_MET for x in ro):
        return "conditional_lost", "fails applicants the conditional rule does not apply to"
    if all(x == MET for x in rp) and all(x == NOT_MET for x in rf):
        return "correct", ""
    if all(x == NOT_MET for x in rp) and all(x == MET for x in rf):
        return "inverted", "passes exactly the applicants it should reject"
    if all(x == MET for x in rp) and all(x in (MET, NA, UNKNOWN) for x in rf):
        return "not_discriminating", "does not reject a failing applicant (lost specificity)"
    if all(x == MET for x in rp) and any(x == NOT_MET for x in rf):
        return "partial", f"rejects only some failing values: {rf}"
    return "boundary", f"pass worlds -> {rp}; fail worlds -> {rf}"


RANK = ["correct", "fallback_ok", "document_listed", "partial", "conditional_lost", "not_discriminating", "boundary", "inverted",
        "wrong_attribute", "self_assessed", "inappropriate", "not_mandatory", "dropped_na", "unscorable",
        "unrelated"]


def score_condition(cond, reqs, attrs_by_id, legacy, supp=None, created_in=None, scheme_code=None, documents=()):
    supp = supp or {}
    cond = {**cond, **{k: v for k, v in supp.items() if k in ("dynamic_meaning", "qualifiers")}}
    aw = supp.get("applies_when") or cond.get("applies_when")
    cands = candidates(cond, reqs)

    def _doc_listed():
        # a document-list item: represented when the extracted document list names it
        if cond.get("section") != "documents_required":
            return None
        g = content_toks(cond["source_text"])
        for d in documents or []:
            if g and len(g & content_toks(d.get("name", ""))) / len(g) >= 0.6:
                return {"label": "document_listed", "detail": f"in document list: {d.get('name')}", "candidates": []}
        return None
    if not cands:
        return _doc_listed() or {"label": "missed", "detail": "no requirement covers the source text", "candidates": []}
    rows = []
    for rid, rq, ov in cands:
        lab, det = classify_candidate(cond, rid, rq, attrs_by_id, legacy, aw, created_in, scheme_code)
        rows.append({"req": rid, "attribute": rq.get("attribute"), "operator": rq.get("operator"),
                     "value": rq.get("value"), "negate": rq.get("negate"), "label": lab, "detail": det,
                     "overlap": round(ov, 2)})
    related = [r for r in rows if r["label"] != "unrelated"]
    if not related and _doc_listed():
        return {**_doc_listed(), "candidates": rows}
    if not related:
        return {"label": "missed", "detail": "covering requirements are about other facts", "candidates": rows}
    best = min(related, key=lambda r: RANK.index(r["label"]))
    return {"label": best["label"], "detail": best["detail"], "best": best["req"], "candidates": rows}


# --------------------------------------------------------------------------- #
# Logic (structure) scoring by truth-table simulation over condition outcomes
# --------------------------------------------------------------------------- #
def gt_eval(node, truth: dict) -> Optional[bool]:
    if isinstance(node, str):
        return truth.get(node)
    vals = [gt_eval(i, truth) for i in node.get("items", [])]
    vals = [v for v in vals if v is not None]       # None = not applicable
    if not vals:
        return None
    return all(vals) if node.get("op", "all") == "all" else any(vals)


def gt_any_siblings(node, out=None):
    out = out if out is not None else {}
    if isinstance(node, str):
        return out
    if node.get("op") == "any":
        ids = [i for i in node["items"] if isinstance(i, str)]
        for i in ids:
            out[i] = set(ids)
    for i in node.get("items", []):
        gt_any_siblings(i, out)
    return out


def all_condition_ids(node) -> set:
    if isinstance(node, str):
        return {node}
    out = set()
    for i in (node or {}).get("items", []):
        out |= all_condition_ids(i)
    return out


def sub_eval(logic, truth: dict, ids: set) -> Optional[bool]:
    """The GT logic restricted to `ids` (all other conditions neutral)."""
    def ev(n):
        if isinstance(n, str):
            return truth.get(n) if n in ids else None
        vals = [v for v in (ev(i) for i in n.get("items", [])) if v is not None]
        if not vals:
            return None
        return all(vals) if n.get("op", "all") == "all" else any(vals)
    v = ev(logic)
    return True if v is None else v


def scenarios(cond_ids: list, logic, seed: int = 7, cap: int = 96) -> list:
    """All-pass, each single fail, every OR group failing together, plus random combinations."""
    base = {c: True for c in cond_ids}
    out = [dict(base)]
    for c in cond_ids:
        s = dict(base)
        s[c] = False
        out.append(s)
    groups = {frozenset(v) for v in gt_any_siblings(logic).values()}
    for g in groups:
        s = dict(base)
        for c in g:
            s[c] = False
        out.append(s)
        for c in g:            # exactly one branch true
            s2 = dict(s)
            s2[c] = True
            out.append(s2)
    rnd = random.Random(seed)
    if len(cond_ids) <= 6:
        for bits in itertools.product([True, False], repeat=len(cond_ids)):
            out.append(dict(zip(cond_ids, bits)))
    else:
        for _ in range(cap):
            out.append({c: rnd.random() > 0.3 for c in cond_ids})
    uniq, seen = [], set()
    for s in out:
        k = tuple(sorted(s.items()))
        if k not in seen:
            seen.add(k)
            uniq.append(s)
    return uniq


def _aw_key(aw) -> Optional[str]:
    if not aw:
        return None
    return json.dumps({"a": reg_attr(aw.get("attribute")), "o": aw.get("operator"), "v": aw.get("value")}, sort_keys=True)


def score_logic(scheme_gt: dict, logic_gt, cond_scores: dict, result: dict, legacy: bool, csupp=None,
                structural: bool = False) -> dict:
    """Map each GT condition to its best requirement, then compare tree outcomes.

    Conditional rules (applies_when) are simulated per PERSONA: in each persona only the conditional
    conditions of one kind apply and the others are not applicable (both in the ground truth and in the
    extracted logic) — an applicant cannot be General and SC at the same time."""
    csupp = csupp or {}
    reqs = result.get("requirements", {})
    ext_logic = result.get("logic") or {"op": "all", "items": []}
    conds = [c for c in scheme_gt["ground_truth"] if c.get("mandatory", True)]
    cond_ids = [c["condition_id"] for c in conds]
    aw_of = {c["condition_id"]: _aw_key((csupp.get(c["condition_id"]) or {}).get("applies_when") or c.get("applies_when"))
             for c in conds}
    keys = sorted({k for k in aw_of.values() if k})
    personas = [None] + keys if keys else [None]
    req_conds: dict = {}
    for cid in cond_ids:
        sc = cond_scores.get(cid, {})
        if sc.get("label") in ("correct", "fallback_ok", "partial") and sc.get("best"):
            req_conds.setdefault(sc["best"], []).append(cid)
    # a verbatim question stands for every condition its quoted text contains (e.g. "must be unmarried
    # except for those enrolled in PG" covers the rule AND its exception)
    for rid, rq in reqs.items():
        if not is_condition_question(rq):
            continue
        qt = norm(rq.get("condition_text") or rq.get("evidence") or "")
        qtok = content_toks(qt)
        for c in conds:
            ct = content_toks(c["source_text"])
            if c["condition_id"] in req_conds.get(rid, []):
                continue
            if norm(c["source_text"]) in qt or (ct and len(ct & qtok) / len(ct) >= 0.9):
                req_conds.setdefault(rid, []).append(c["condition_id"])
    mism, n = [], 0
    unrepresented = {cid for cid in cond_ids if not any(cid in v for v in req_conds.values())}
    for persona in personas:
        na = {cid for cid, k in aw_of.items() if k and k != persona}
        if structural:
            # structure only: conditions the extraction did not represent are left out (counted by recall)
            na |= unrepresented
        active = [c for c in cond_ids if c not in na]
        for s0 in scenarios(active, logic_gt):
            n += 1
            s = dict(s0)
            truth = {c: (None if c in na else s.get(c, True)) for c in cond_ids}
            expected = gt_eval(logic_gt, truth)
            expected = True if expected is None else expected
            statuses = {}
            for rid, rq in reqs.items():
                if not rq.get("mandatory", True):
                    statuses[rid] = NA
                    continue
                if legacy and not rq.get("user_answerable", True):
                    statuses[rid] = NA
                    continue
                cs = req_conds.get(rid)
                if not cs:
                    # an unmapped extra requirement is neutral; a conditional one that belongs to another
                    # persona is not applicable either
                    statuses[rid] = NA
                    continue
                live = [c for c in cs if c not in na]
                if not live:
                    statuses[rid] = NA
                    continue
                ok = sub_eval(logic_gt, truth, set(live)) if len(live) > 1 else truth[live[0]]
                statuses[rid] = MET if ok else NOT_MET
            actual = L.evaluate_tree(ext_logic, statuses)
            if (actual == MET) != expected:
                mism.append({"persona": persona, "scenario": {k: v for k, v in s.items() if not v},
                             "expected": expected, "actual": actual})
    return {"correct": not mism, "mismatches": mism[:5], "n_scenarios": n}


# --------------------------------------------------------------------------- #
# Evidence traceability
# --------------------------------------------------------------------------- #
def evidence_supported(evidence: str, full_text: str) -> bool:
    q, t = norm(evidence), norm(full_text)
    if not q:
        return False
    if q in t:
        return True
    w = q.split()
    if len(w) < 3:
        return False
    tw = t.split()
    tt = {" ".join(tw[i:i + 3]) for i in range(len(tw) - 2)}
    tris = [" ".join(w[i:i + 3]) for i in range(len(w) - 2)]
    return sum(1 for x in tris if x in tt) / len(tris) >= 0.8


SECTIONS = ("name", "description", "eligibility", "exclusions", "benefits", "documents_required",
            "application_process", "target_audience")


# --------------------------------------------------------------------------- #
# Whole-file scoring
# --------------------------------------------------------------------------- #
def register_dynamic(results: dict) -> dict:
    attrs = {}
    for r in results["results"]:
        for d in r.get("dynamic_attributes_created", []) or []:
            try:
                attrs[d["id"]] = A.attr_from_definition(d)
            except Exception:
                pass
    return attrs


def score(gt: dict, results: dict, supplement: Optional[dict] = None, *, legacy: Optional[bool] = None) -> dict:
    version = results.get("meta", {}).get("extraction_version", "")
    if legacy is None:
        legacy = version == "ym-req-v2"
    supp = (supplement or {}).get("schemes", {})
    attrs_by_id = register_dynamic(results)
    created_in = {}
    for r_ in results["results"]:
        for d in (r_.get("dynamic_attributes_created") or []):
            created_in.setdefault(d["id"], r_["scheme_code"])
    for a in attrs_by_id.values():          # make them visible to logic.compare
        try:
            A.REGISTRY.add_dynamic(a)
        except Exception:
            pass
    res_by = {r["scheme_code"]: r for r in results["results"]}
    per_cond, per_scheme = {}, {}
    req_total = req_traced = 0
    req_correct = set()
    incomplete_marked_complete = []
    for s in gt["schemes"]:
        code = s["scheme_code"]
        r = res_by.get(code)
        ssupp = supp.get(code, {})
        csupp = ssupp.get("conditions", {})
        if r is None:
            for c in s["ground_truth"]:
                per_cond[c["condition_id"]] = {"label": "missed", "detail": "scheme not extracted"}
            per_scheme[code] = {"status": "missing"}
            continue
        reqs = dict(r.get("requirements") or {})
        if (r.get("notes") or {}).get("beneficiary_type") == "organisation" and "ORG" not in reqs:
            # combine() adds the shared "applying for an organisation?" requirement at evaluation time
            reqs["ORG"] = {"id": "ORG", "description": "Applying for an organisation", "attribute": "applies_as_organisation",
                           "operator": "is_true", "value": None, "mandatory": True, "evidence": "", "source": "ai",
                           "condition_text": "registered organisation"}
            r = {**r, "requirements": reqs, "logic": {"op": "all", "items": [r.get("logic") or {"op": "all", "items": []},
                                                                           "ORG"]}}
        full = " \n ".join(str(s.get(k) or "") for k in SECTIONS)
        for rid, rq in reqs.items():
            req_total += 1
            if rq.get("attribute") == "ORG" or rid == "ORG" or rq.get("source") in ("structured", "geo_scheme"):
                req_traced += 1
                continue
            if evidence_supported(rq.get("evidence", "") or rq.get("condition_text", ""), full):
                req_traced += 1
        cs = {}
        SCHEME_CONDS[:] = list(s["ground_truth"])
        SCHEME_SIBLINGS.clear()
        _lg = ssupp.get("logic") or s.get("logic")
        if _lg:
            SCHEME_SIBLINGS.update(gt_any_siblings(_lg))
        for c in s["ground_truth"]:
            sc = score_condition(c, reqs, attrs_by_id, legacy, csupp.get(c["condition_id"]), created_in, code,
                                 r.get("documents") or [])
            cs[c["condition_id"]] = sc
            per_cond[c["condition_id"]] = {**sc, "scheme": code, "category": c["category"],
                                           "mandatory": c.get("mandatory", True), "polarity": c["polarity"],
                                           "dynamic": c.get("dynamic_attribute_required", False),
                                           "fallback": c.get("fallback_appropriate", False),
                                           "source_text": c["source_text"]}
            if sc["label"] in ("correct", "fallback_ok") and sc.get("best"):
                req_correct.add((code, sc["best"]))
        notes = r.get("notes") or {}
        marked_complete = r.get("combined_complete", r.get("complete"))
        if notes.get("complete") is False and marked_complete:
            incomplete_marked_complete.append(code)
        mand = [c for c in s["ground_truth"] if c.get("mandatory", True)]
        ok_all = all(cs[c["condition_id"]]["label"] in ("correct", "fallback_ok", "document_listed") for c in mand)
        logic_gt = ssupp.get("logic") or s.get("logic")
        lg = score_logic(s, logic_gt, cs, r, legacy, csupp) if logic_gt else None
        lgs = score_logic(s, logic_gt, cs, r, legacy, csupp, structural=True) if logic_gt else None
        questions = r.get("questions_generated") or []
        q_reasons = {q_r for q in questions for q_r in (q.get("reasons") or [])}
        per_scheme[code] = {"complete_coverage": ok_all, "logic": lg, "logic_structural": lgs, "status": r.get("status"),
                            "notes_complete": notes.get("complete"), "marked_complete": marked_complete,
                            "requirements": len(reqs), "questions": len(questions),
                            "q_reasons": sorted(q_reasons)}
    # question coverage: a mandatory GT condition is covered when it is correctly represented and its
    # requirement produces a question (or it is explicitly unresolved = a condition question)
    covered = 0
    mand_ids = [cid for cid, v in per_cond.items() if v.get("mandatory", True)]
    for cid in mand_ids:
        v = per_cond[cid]
        if v["label"] == "document_listed":
            covered += 1            # shown in the document readiness list
            continue
        if (res_by.get(v.get("scheme")) or {}).get("status") == "incomplete":
            covered += 1            # explicit unresolved-review handling: the scheme is "review required"
            continue
        if v["label"] not in ("correct", "fallback_ok"):
            continue
        code = v.get("scheme")
        r = res_by.get(code) or {}
        rq = (r.get("requirements") or {}).get(v.get("best"), {})
        reasons = set(per_scheme.get(code, {}).get("q_reasons", []))
        if is_condition_question(rq) or any(norm(rq.get("description", "")) == norm(x) for x in reasons):
            covered += 1
    labels = [v["label"] for v in per_cond.values()]

    def frac(n, d):
        return {"numerator": n, "denominator": d, "rate": round(n / d, 4) if d else None}

    good = ("correct", "fallback_ok", "document_listed")
    mand = [v for v in per_cond.values() if v.get("mandatory", True)]
    neg = [v for v in per_cond.values() if v.get("polarity") == "negative"]
    dyn = [v for v in per_cond.values() if v.get("dynamic")]
    subj = [v for v in per_cond.values() if v.get("fallback")]
    matched = [v for v in per_cond.values() if v["label"] not in ("missed",)]
    logic_rows = [p["logic"] for p in per_scheme.values() if p.get("logic")]
    logic_struct = [p["logic_structural"] for p in per_scheme.values() if p.get("logic_structural")]
    metrics = {
        "conditions": len(per_cond),
        "label_counts": {k: labels.count(k) for k in sorted(set(labels), key=lambda x: (RANK + ["missed"]).index(x))},
        "mandatory_recall": frac(sum(1 for v in mand if v["label"] in good), len(mand)),
        "semantic_correctness_of_extracted": frac(sum(1 for v in matched if v["label"] in good), len(matched)),
        "per_scheme_complete_coverage": frac(sum(1 for p in per_scheme.values() if p.get("complete_coverage")),
                                             len(per_scheme)),
        "logic_correctness": frac(sum(1 for x in logic_rows if x["correct"]), len(logic_rows)) if logic_rows else None,
        "logic_structural_correctness": frac(sum(1 for x in logic_struct if x["correct"]), len(logic_struct))
        if logic_struct else None,
        "negative_conditions": frac(sum(1 for v in neg if v["label"] in good), len(neg)),
        "custom_attributes": frac(sum(1 for v in dyn if v["label"] in good), len(dyn)),
        "subjective_handling": frac(sum(1 for v in subj if v["label"] == "fallback_ok"), len(subj)),
        "question_coverage_or_unresolved": frac(covered, len(mand_ids)),
        "evidence_traceability": frac(req_traced, req_total),
        "requirement_precision": frac(len(req_correct), req_total),
        "incomplete_marked_complete": incomplete_marked_complete,
        "total_extracted_requirements": req_total,
    }
    return {"metrics": metrics, "conditions": per_cond, "schemes": per_scheme, "legacy_semantics": legacy,
            "extraction_version": version}
