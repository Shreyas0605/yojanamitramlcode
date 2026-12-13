"""Small auditable Boolean/exception parser. Uncertain scopes are flagged."""
from __future__ import annotations
import re

CONNECTORS = [
    (r"\bonly\s+if\b", "ONLY_IF"),
    (r"\bprovided\s+that\b", "PROVIDED_THAT"),
    (r"\bsubject\s+to\b", "SUBJECT_TO"),
    (r"\bif\b", "IF"),
    (r"\bunless\b", "UNLESS"),
    (r"\bexcept(?:\s+that|\s+for)?\b", "EXCEPT"),
    (r"\beither\b", "EITHER"),
    (r"\bneither\b", "NEITHER"),
    (r"\bnor\b", "NOR"),
    (r"\bor\b", "OR"),
    (r"\band\b", "AND"),
    (r"\bhowever\b", "HOWEVER"),
]
_COMPILED_CONNECTORS = [(re.compile(pattern, re.I), op) for pattern, op in CONNECTORS]

def parse_logic(text: str) -> dict:
    s = str(text or "").strip()
    if not s:
        return {"op": "unknown", "text": s, "review_required": True}
    matches = []
    depth = 0
    quote = None
    for i, ch in enumerate(s):
        if quote:
            if ch == quote: quote = None
            continue
        if ch in "\"'": quote = ch; continue
        if ch in "([{": depth += 1; continue
        if ch in ")]}" : depth = max(0, depth - 1); continue
        if depth: continue
        for pattern, op in _COMPILED_CONNECTORS:
            # Match against the original string at position i so word
            # boundaries cannot become false boundaries at a sliced suffix.
            m = pattern.match(s, i)
            if m:
                if op == "AND":
                    before=s[:i].lower().rstrip()
                    after=s[m.end():].lower().lstrip()
                    # The word "and" is part of numeric age ranges / bounds,
                    # not a Boolean conjunction.
                    if re.search(r"\bbetween\s+\d+(?:\.\d+)?\s*(?:years?|yrs?)?$",before) and re.match(r"\d",after):
                        continue
                    if re.search(r"\b\d+(?:\.\d+)?\s*(?:years?|yrs?)?$",before) and re.match(r"(?:above|over|older)\b",after):
                        continue
                matches.append((i, m.end(), op)); break
    if not matches:
        logical_text=re.sub(r"\b(?:not\s+(?:exceed|more than|less than|above|below)|no\s+(?:more than|less than))\b", "", s, flags=re.I)
        neg = bool(re.search(r"\b(not|never|no|neither|ineligible|prohibited|excluded|cannot|mustn't|shall not)\b", logical_text, re.I))
        return {"op": "not" if neg else "atom", "text": s, "review_required": False}
    # Preserve connector sequence rather than silently assume English list conjunction semantics.
    parts, ops, pos = [], [], 0
    for a, b, op in matches:
        part = s[pos:a].strip(" ,:;-")
        if part: parts.append(part)
        ops.append(op)
        pos = b
    tail = s[pos:].strip(" ,:;-")
    if tail: parts.append(tail)
    if not parts:
        return {"op": "unknown", "text": s, "review_required": True}
    unique = set(ops)
    if unique <= {"EITHER", "OR"} and "OR" in unique: op="either_or"
    elif unique <= {"NEITHER", "NOR"} and "NOR" in unique: op="neither_nor"
    else: op = next(iter(unique)) if len(unique) == 1 else "mixed_connectors"
    if op == "EXCEPT": op = "exception"
    if op == "UNLESS": op = "unless"
    if op in {"PROVIDED_THAT", "SUBJECT_TO", "HOWEVER", "IF", "ONLY_IF"}: op = "conditional"
    if op == "EITHER": op = "either_or"
    if op == "NEITHER": op = "neither_nor"
    review = op == "mixed_connectors"
    return {"op": op, "children": parts, "connectors": ops, "review_required": review,
            "source_text": s}\n