from __future__ import annotations
import re

_CONNECTORS=[
 (r"\bunless\b","UNLESS"),(r"\bexcept(?: that| for)?\b","EXCEPT"),
 (r"\bprovided that\b","PROVIDED_THAT"),(r"\bsubject to\b","SUBJECT_TO"),
 (r"\bonly if\b","ONLY_IF"),(r"\beither\b","EITHER"),(r"\bneither\b","NEITHER"),
 (r"\bor\b","OR"),(r"\band\b","AND"),(r"\bif\b","IF"),
]

def parse_logic(text: str) -> dict:
    s=(text or "").strip(); found=[]; depth=0; quote=None
    for i,ch in enumerate(s):
        if quote:
            if ch==quote: quote=None
            continue
        if ch in "\"'": quote=ch; continue
        if ch in "([{": depth+=1; continue
        if ch in ")]}": depth=max(0,depth-1); continue
        if depth: continue
        for pat,op in _CONNECTORS:
            m=re.match(pat,s[i:],re.I)
            if not m: continue
            # `and` is a range connector, not a Boolean operator.
            if op=="AND" and re.search(r"\b(?:between\s+)?\d+(?:\.\d+)?\s*(?:years?|yrs?)?$",s[:i],re.I) and re.match(r"\s*\d",s[i+m.end():]): continue
            found.append((i,i+m.end(),op)); break
    if not found:
        return {"op":"ATOM","children":[s] if s else [],"connectors":[],"review_required":False,"source_text":s}
    children=[]; connectors=[]; p=0
    for a,b,op in found:
        child=s[p:a].strip(" ,:;-\n")
        if child: children.append(child)
        connectors.append(op); p=b
    tail=s[p:].strip(" ,:;-\n")
    if tail: children.append(tail)
    unique=set(connectors)
    if unique<={"OR","EITHER"} and "OR" in unique: operation="OR"
    elif unique<={"AND"}: operation="AND"
    elif unique=={"UNLESS"}: operation="UNLESS"
    elif unique=={"EXCEPT"}: operation="EXCEPT"
    elif unique<={"EITHER","OR"}: operation="OR"
    elif unique<={"NEITHER","NOR"}: operation="NOR"
    elif unique<={"IF","ONLY_IF","PROVIDED_THAT","SUBJECT_TO"}: operation="CONDITIONAL"
    else: operation="MIXED"
    return {"op":operation,"children":children,"connectors":connectors,"review_required":operation=="MIXED","source_text":s}

def atomic_clauses(text: str, has_attribute) -> list[str]:
    """Split an AND list only when each side independently expresses an attribute."""
    s=(text or "").strip()
    parts=re.split(r"\s+and\s+",s,flags=re.I)
    if len(parts)>1 and all(has_attribute(x.strip(" ,;:")) for x in parts):
        return [x.strip(" ,;:") for x in parts if x.strip(" ,;:")]
    # Comma-separated predicates are split only if all segments have an attribute.
    parts=re.split(r",\s+(?=(?:and\s+)?(?:the applicant|applicant|beneficiary|candidate|he|she|they|must|shall|should|possess|hold|have|be\b|is\b|has\b|aged?\b|resident\b|owns?\b|registered\b))",s,flags=re.I)
    if len(parts)>1 and all(has_attribute(x.strip(" ,;:")) for x in parts):
        return [x.strip(" ,;:") for x in parts if x.strip(" ,;:")]
    return [s] if s else []
