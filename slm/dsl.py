"""
The model's output language (YM-DSL) — a compact, tokenizer-friendly notation for eligibility logic.

    expr  := ALL ( expr ; expr ... ) | ANY ( expr ; expr ... ) | IF ( expr ) THEN ( expr )
           | attr op value | COND | REVIEW | NONE | GROUP_ANY | GROUP_ALL
    op    := = | != | >= | <= | > | < | IN | NOTIN        (IN/NOTIN take one or more values)
    value := number | enum value | yes | no

COND   = a subjective / hard-to-verify condition: kept verbatim (asked in the scheme's own words).
REVIEW = the text cannot be interpreted safely (missing threshold, vague rule): the scheme becomes
         "review required" — never eligible.
NONE   = the unit states no eligibility condition.
GROUP_ANY / GROUP_ALL = a list introduction ("any one of the following:"): the next list items form a group.

This module has no dependency on the app: parse, canonicalise, evaluate, negate, convert to the
ymcore requirement-set format used by the existing engine and benchmark scorer.
"""
from __future__ import annotations

import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
CATALOGUE = {a["id"]: a for a in json.load(open(os.path.join(HERE, "data", "catalogue.json"), encoding="utf-8"))}
OPS = ("=", "!=", ">=", "<=", ">", "<", "IN", "NOTIN")
SPECIAL = ("COND", "REVIEW", "NONE", "GROUP_ANY", "GROUP_ALL")
NUMERIC_TYPES = ("int", "float")


class ParseError(ValueError):
    pass


# --------------------------------------------------------------------------- parse / format
def parse(s: str):
    """DSL string -> tree. Leaves: ("cond", attr, op, value) / ("special", name). Nodes: ("all"|"any", [..]),
    ("if", cond_tree, then_tree)."""
    toks = s.replace("(", " ( ").replace(")", " ) ").replace(";", " ; ").split()
    pos = 0

    def peek():
        return toks[pos] if pos < len(toks) else None

    def take(expect=None):
        nonlocal pos
        if pos >= len(toks):
            raise ParseError("unexpected end")
        t = toks[pos]
        if expect is not None and t != expect:
            raise ParseError(f"expected {expect!r}, got {t!r}")
        pos += 1
        return t

    def expr():
        t = peek()
        if t in ("ALL", "ANY"):
            take()
            take("(")
            items = [expr()]
            while peek() == ";":
                take()
                items.append(expr())
            take(")")
            return (t.lower(), items)
        if t == "IF":
            take()
            take("(")
            c = expr()
            take(")")
            take("THEN")
            take("(")
            e = expr()
            take(")")
            return ("if", c, e)
        if t in SPECIAL:
            take()
            return ("special", t)
        attr = take()
        if attr not in CATALOGUE:
            raise ParseError(f"unknown attribute {attr!r}")
        op = take()
        if op not in OPS:
            raise ParseError(f"bad operator {op!r}")
        if op in ("IN", "NOTIN"):
            vals = []
            while peek() not in (None, ";", ")"):
                vals.append(_value(attr, take()))
            if not vals:
                raise ParseError("IN without values")
            return ("cond", attr, op, tuple(vals))
        return ("cond", attr, op, _value(attr, take()))

    tree = expr()
    if pos != len(toks):
        raise ParseError(f"trailing tokens: {' '.join(toks[pos:])}")
    return tree


def _value(attr, tok):
    a = CATALOGUE[attr]
    if a["type"] == "bool":
        if tok not in ("yes", "no"):
            raise ParseError(f"{attr} needs yes/no, got {tok!r}")
        return tok == "yes"
    if a["type"] in NUMERIC_TYPES:
        try:
            v = float(tok)
        except ValueError:
            raise ParseError(f"{attr} needs a number, got {tok!r}")
        return int(v) if v.is_integer() else v
    allowed = {o["value"] for o in a["options"]}
    if tok not in allowed:
        raise ParseError(f"{tok!r} is not a value of {attr}")
    return tok


def fmt(tree) -> str:
    k = tree[0]
    if k in ("all", "any"):
        return f"{k.upper()} ( " + " ; ".join(fmt(x) for x in tree[1]) + " )"
    if k == "if":
        return f"IF ( {fmt(tree[1])} ) THEN ( {fmt(tree[2])} )"
    if k == "special":
        return tree[1]
    _, attr, op, v = tree
    if op in ("IN", "NOTIN"):
        return f"{attr} {op} " + " ".join(_vstr(x) for x in v)
    return f"{attr} {op} {_vstr(v)}"


def _vstr(v):
    if v is True:
        return "yes"
    if v is False:
        return "no"
    if isinstance(v, float) and v.is_integer():
        return str(int(v))                       # "7", not "7.0": the same digits as in the text
    return str(v)


def canon(tree):
    """Order-independent normal form: flatten nested same-type groups, sort children, sort IN values,
    unwrap single-child groups, dedupe."""
    k = tree[0]
    if k in ("all", "any"):
        kids = []
        for x in tree[1]:
            c = canon(x)
            kids.extend(c[1] if c[0] == k else [c])
        uniq = sorted({fmt(c): c for c in kids}.items())
        kids = [c for _, c in uniq]
        return kids[0] if len(kids) == 1 else (k, kids)
    if k == "if":
        return ("if", canon(tree[1]), canon(tree[2]))
    if k == "cond" and tree[2] in ("IN", "NOTIN"):
        vals = tuple(sorted(set(tree[3]), key=str))
        if len(vals) == 1:
            return ("cond", tree[1], "=" if tree[2] == "IN" else "!=", vals[0])
        return ("cond", tree[1], tree[2], vals)
    return tree


def same(a: str, b: str) -> bool:
    try:
        return fmt(canon(parse(a))) == fmt(canon(parse(b)))
    except ParseError:
        return False


# --------------------------------------------------------------------------- semantics
def negate(tree):
    """Logical negation (De Morgan), used for exclusion phrasing ("X are not eligible")."""
    k = tree[0]
    if k == "all":
        return ("any", [negate(x) for x in tree[1]])
    if k == "any":
        return ("all", [negate(x) for x in tree[1]])
    if k == "if":                       # not(c -> e)  ==  c and not e
        return ("all", [tree[1], negate(tree[2])])
    if k == "special":
        return tree
    _, attr, op, v = tree
    if CATALOGUE[attr]["type"] == "bool" and op == "=":
        return ("cond", attr, "=", not v)
    flip = {"=": "!=", "!=": "=", ">=": "<", "<=": ">", ">": "<=", "<": ">=", "IN": "NOTIN", "NOTIN": "IN"}
    return ("cond", attr, flip[op], v)


def leaves(tree):
    k = tree[0]
    if k in ("all", "any"):
        return [y for x in tree[1] for y in leaves(x)]
    if k == "if":
        return leaves(tree[1]) + leaves(tree[2])
    return [tree]


def evaluate(tree, profile: dict, cond_value=True):
    """Two-valued evaluation on a complete profile. COND takes `cond_value`; REVIEW -> None (undecidable)."""
    k = tree[0]
    if k in ("all", "any"):
        vals = [evaluate(x, profile, cond_value) for x in tree[1]]
        if None in vals:
            return None
        return all(vals) if k == "all" else any(vals)
    if k == "if":
        c = evaluate(tree[1], profile, cond_value)
        if c is None:
            return None
        return True if not c else evaluate(tree[2], profile, cond_value)
    if k == "special":
        return {"COND": cond_value, "REVIEW": None, "NONE": True}.get(tree[1], True)
    _, attr, op, v = tree
    x = profile.get(attr)
    if op == "=":
        return x == v
    if op == "!=":
        return x != v
    if op == "IN":
        return x in v
    if op == "NOTIN":
        return x not in v
    return {">=": x >= v, "<=": x <= v, ">": x > v, "<": x < v}[op]


# --------------------------------------------------------------------------- to the ymcore format
_OPMAP = {"=": "eq", "!=": "neq", ">=": "gte", "<=": "lte", ">": "gt", "<": "lt", "IN": "in", "NOTIN": "not_in"}


def to_requirement(rid, leaf, unit, applies_when=None):
    """One DSL leaf -> a requirement dict in the exact shape ymcore stores (attribute/operator/value...)."""
    text = unit["text"]
    base = {"id": rid, "condition_text": text, "category": "other", "kind": "inclusion", "negate": False,
            "subject": "applicant", "mandatory": True, "applies_when": applies_when, "evidence": text,
            "units": [unit["id"]], "section": unit.get("section", "eligibility"), "source": "slm",
            "structured_ids": [], "user_answerable": True, "acquirable": False, "askable": True}
    if leaf[0] == "special":            # COND: verbatim condition question
        return dict(base, description=text, attribute="__condition__", operator="is_true", value=None,
                    nature="subjective", condition=True, exclusion_form=unit.get("section") == "exclusions")
    _, attr, op, v = leaf
    if CATALOGUE[attr]["type"] == "bool":
        operator, value = ("is_true" if v else "is_false"), None
    else:
        operator, value = _OPMAP[op], (list(v) if isinstance(v, tuple) else v)
    return dict(base, description=f"{CATALOGUE[attr]['label']} {op} {_vstr(v) if not isinstance(v, tuple) else ', '.join(v)}",
                attribute=attr, operator=operator, value=value, nature="objective")


def _cond_to_when(leaf):
    _, attr, op, v = leaf
    if CATALOGUE[attr]["type"] == "bool":
        return {"attribute": attr, "operator": "is_true" if v else "is_false", "value": None}
    return {"attribute": attr, "operator": _OPMAP[op], "value": list(v) if isinstance(v, tuple) else v}


def _merge_ranges(kids):
    """ALL(attr >= a ; attr <= b) -> one 'between' requirement [a, b] (the engine's own range operator)."""
    lo = {k[1]: k for k in kids if k[0] == "cond" and k[2] == ">=" and CATALOGUE[k[1]]["type"] in NUMERIC_TYPES}
    hi = {k[1]: k for k in kids if k[0] == "cond" and k[2] == "<=" and CATALOGUE[k[1]]["type"] in NUMERIC_TYPES}
    out, used = [], set()
    for k in kids:
        a = k[1] if k[0] == "cond" else None
        if a in lo and a in hi and a not in used and k in (lo[a], hi[a]):
            out.append(("range", a, lo[a][3], hi[a][3]))
            used.add(a)
        elif not (a in used and k in (lo.get(a), hi.get(a))):
            out.append(k)
    return out


def to_logic(tree, unit, reqs: dict, problems: list, applies_when=None):
    """DSL tree of one unit -> ymcore logic node; appends requirement dicts to `reqs`."""
    k = tree[0]
    if k == "range":
        rid = f"R{len(reqs) + 1}"
        r = to_requirement(rid, ("cond", tree[1], ">=", tree[2]), unit, applies_when)
        r.update(operator="between", value=[tree[2], tree[3]],
                 description=f"{CATALOGUE[tree[1]]['label']} between {_vstr(tree[2])} and {_vstr(tree[3])}")
        reqs[rid] = r
        return rid
    if k in ("all", "any"):
        kids = _merge_ranges(tree[1]) if k == "all" else tree[1]
        items = [to_logic(x, unit, reqs, problems, applies_when) for x in kids]
        items = [i for i in items if i is not None]
        return {"op": k, "items": items} if items else None
    if k == "if":
        if tree[1][0] != "cond":
            problems.append(f"{unit['id']}: compound applicability condition")
            return None
        return to_logic(tree[2], unit, reqs, problems, _cond_to_when(tree[1]))
    if k == "special":
        if tree[1] == "COND":
            rid = f"R{len(reqs) + 1}"
            reqs[rid] = to_requirement(rid, tree, unit, applies_when)
            return rid
        if tree[1] == "REVIEW":
            problems.append(f"{unit['id']}: the model could not interpret this condition safely")
        return None
    rid = f"R{len(reqs) + 1}"
    reqs[rid] = to_requirement(rid, tree, unit, applies_when)
    return rid
