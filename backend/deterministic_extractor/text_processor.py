"""Conservative source cleaning and sentence segmentation."""
from __future__ import annotations
import html
import json
import re

_TAGS = re.compile(r"<\s*(br|/p|/div|/li|/h[1-6]|/tr|/ul|/ol)[^>]*>", re.I)
_ANY_TAG = re.compile(r"<[^>]+>")
_MD_LINK = re.compile(r"\[([^\]]+)\]\((?:[^()]|\([^)]*\))*\)")
_BULLET = re.compile(r"(?m)^\s*(?:[-*•▪◦]|\d+[.)])\s*")
_WS = re.compile(r"[ \t\u00a0]+")

def clean_text(value) -> str:
    if value is None:
        return ""
    # Catalogue fields are usually strings, but several records store arrays or
    # JSON-encoded arrays. Preserve each array item as a distinct statement.
    if isinstance(value, (list, tuple)):
        s = "\n".join(clean_text(item) for item in value if item is not None)
    elif isinstance(value, dict):
        s = "\n".join(f"{clean_text(k)}: {clean_text(v)}" for k, v in value.items())
    else:
        raw = str(value)
        if raw.lstrip().startswith("["):
            try:
                parsed = json.loads(raw)
                if isinstance(parsed, list):
                    return clean_text(parsed)
            except (ValueError, TypeError):
                pass
        s = raw
    s = html.unescape(s).replace("\r\n", "\n").replace("\r", "\n")
    s = _TAGS.sub("\n", s)
    s = _MD_LINK.sub(r"\1", s)
    s = _ANY_TAG.sub(" ", s)
    s = re.sub(r"(?m)^\s*>\s?", "", s)
    s = re.sub(r"(?:\*\*|__|~~|`|\*)", "", s)
    s = _BULLET.sub("\n", s)
    s = _WS.sub(" ", s)
    s = re.sub(r"\n{2,}", "\n", s)
    return s.strip()

def sentences(value):
    """Yield (text, start, end) spans, retaining source offsets in cleaned text.

    Splitting is deliberately conservative around common titles, decimals, and currency.
    Semicolon/newline-separated clauses remain separate source statements.
    """
    s = clean_text(value)
    if not s:
        return []
    out = []
    start = 0
    for m in re.finditer(r"(?:[.!?;]+(?=\s|$)|\n+)", s):
        end = m.start()
        text = s[start:end].strip()
        left = len(s[start:end]) - len(s[start:end].lstrip())
        if text and not _abbreviation_boundary(s, end):
            out.append((text, start + left, end))
            start = m.end()
    tail = s[start:].strip()
    if tail:
        left = len(s[start:]) - len(s[start:].lstrip())
        out.append((tail, start + left, len(s.rstrip())))
    return out

def _abbreviation_boundary(s, end):
    prefix = s[max(0, end - 8):end].lower()
    return bool(re.search(r"\b(?:mr|mrs|ms|dr|prof|no|e\.g|i\.e|vs|st|sr|jr)\.$", prefix)) or bool(
        re.search(r"\d\.$", prefix) and end < len(s) and s[end:end+1].isdigit())\n