from __future__ import annotations
import html, json, re

_BREAK = re.compile(r"<\s*(?:br|/p|/div|/li|/h[1-6]|/tr|/ul|/ol)[^>]*>", re.I)
_TAG = re.compile(r"<[^>]+>")
_LINK = re.compile(r"\[([^\]]+)\]\((?:[^()]|\([^)]*\))*\)")
_UNIT_DOTS = {"ha", "ac", "yr", "yrs", "no", "dr", "mr", "mrs", "ms", "prof", "e.g", "i.e", "vs"}

def clean_text(value) -> str:
    if value is None: return ""
    if isinstance(value, (list, tuple)): raw = "\n".join(clean_text(v) for v in value if v is not None)
    elif isinstance(value, dict): raw = "\n".join(f"{clean_text(k)}: {clean_text(v)}" for k,v in value.items())
    else:
        raw = str(value)
        if raw.lstrip().startswith("["):
            try:
                parsed=json.loads(raw)
                if isinstance(parsed,list): return clean_text(parsed)
            except (ValueError,TypeError): pass
    s=html.unescape(raw).replace("\r\n","\n").replace("\r","\n")
    s=_BREAK.sub("\n",s); s=_LINK.sub(r"\1",s); s=_TAG.sub(" ",s)
    s=re.sub(r"(?m)^\s*>\s?", "", s)
    s=re.sub(r"(?:\*\*|__|~~|`|\*)", "", s)
    s=re.sub(r"(?m)^\s*(?:[-*•▪◦]|\d+[.)])\s*", "", s)
    s=re.sub(r"[ \t\u00a0]+"," ",s); s=re.sub(r"\n{2,}","\n",s)
    return s.strip()

def _is_abbreviation_boundary(text: str, end: int) -> bool:
    prefix=text[max(0,end-12):end].lower().rstrip()
    match=re.search(r"([a-z.]+)\.$",prefix)
    if match and match.group(1) in _UNIT_DOTS: return True
    if re.search(r"\d\.$",prefix) and end < len(text) and text[end:end+1].isdigit(): return True
    return False

def sentences(value):
    s=clean_text(value)
    if not s: return []
    out=[]; start=0
    for m in re.finditer(r"(?:[.!?;]+(?=\s|$)|\n+)",s):
        if _is_abbreviation_boundary(s,m.start()): continue
        raw=s[start:m.start()]; stripped=raw.strip()
        if stripped:
            left=len(raw)-len(raw.lstrip()); out.append((stripped,start+left,m.start()))
        start=m.end()
    raw=s[start:]; tail=raw.strip()
    if tail:
        left=len(raw)-len(raw.lstrip()); out.append((tail,start+left,len(s.rstrip())))
    return out
