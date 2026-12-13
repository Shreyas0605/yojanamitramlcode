from __future__ import annotations
import re

def parse_values(text: str, attribute_key: str | None = None) -> dict:
    s=text or ""; low=s.lower(); op=None; value=None; unit=None; period=None; raw=None
    if re.search(r"\bmonthly\b",low): period="month"
    elif re.search(r"\b(?:annual|annually|per annum|yearly)\b",low): period="year"
    # Numeric ranges with an explicit domain.
    m=re.search(r"(?:age(?:d)?\s*(?:between|from)?\s*|between\s+)(\d{1,3})\s*(?:years?|yrs?)?\s*(?:to|and|[-–])\s*(\d{1,3})\s*(?:years?|yrs?)?",s,re.I)
    if m:
        op="between_inclusive"; value=[int(m.group(1)),int(m.group(2))]; unit="years"; raw=m.group(0)
    if value is None:
        m=re.search(r"\b(?:at least|minimum(?: of)?|not less than|no less than)\s*₹?\s*(\d[\d,.]*)\s*(crores?|cr|lakhs?|lacs?|thousand|million|years?|yrs?|acres?|hectares?|percent|%)?",s,re.I)
        if m: op="gte"; raw=m.group(0); value=_number(m.group(1)); unit=_unit(m.group(2),s)
    if value is None:
        m=re.search(r"\b(?:up to|maximum(?: of)?|not exceed|does not exceed|no more than|at most|below|less than|under)\s*₹?\s*(\d[\d,.]*)\s*(crores?|cr|lakhs?|lacs?|thousand|million|years?|yrs?|acres?|hectares?|percent|%)?",s,re.I)
        if m: op="lte" if re.search(r"up to|maximum|not exceed|does not exceed|no more than|at most",m.group(0),re.I) else "lt"; raw=m.group(0); value=_number(m.group(1)); unit=_unit(m.group(2),s)
    if value is None and attribute_key in {"age","is_senior_citizen"}:
        m=re.search(r"\b(?:aged?|age)\s*(?:of\s*)?(\d{1,3})\s*(?:years?|yrs?)?\b",s,re.I)
        if m: op="mentioned"; raw=m.group(0); value=int(m.group(1)); unit="years"
    if value is None:
        m=re.search(r"\b(\d[\d,.]*)\s*(crores?|cr|lakhs?|lacs?|thousand|million|years?|yrs?|acres?|hectares?|percent|%)\b",s,re.I)
        if m and any(x in low for x in ("income","experience","age","land","acre","hectare","disability","minimum","maximum","at least","at most")):
            op=op or "mentioned"; raw=m.group(0); value=_number(m.group(1)); unit=_unit(m.group(2),s)
    negated=bool(re.search(r"\b(?:not|never|no|cannot|ineligible|prohibited|excluded|mustn't|shall not)\b",re.sub(r"\bnot\s+(?:exceed|more than|less than|above|below)\b","",low)))
    if value is not None and op is None: op="mentioned"
    return {"operator":op,"value":value,"unit":unit,"time_period":period,"raw_value":raw,"negated":negated}

def _number(s):
    try: return float(s.replace(",","")) if "." in s else int(s.replace(",",""))
    except Exception: return None

def _unit(token,text):
    t=(token or "").lower()
    if t in {"year","years","yr","yrs"}: return "years"
    if t in {"acre","acres","hectare","hectares"}: return t
    if t in {"percent","%"}: return "percent"
    if t: return "currency" if t in {"crore","crores","cr","lakh","lakhs","lac","lacs","thousand","million"} else t
    if "₹" in text or re.search(r"\brs\.?\s*\d",text,re.I): return "INR"
    return None
