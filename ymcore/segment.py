"""
Full-text segmentation of a scheme into numbered source units.

Nothing is ever truncated. Every section is split into small units (numbered items,
sentences, list entries) with stable ids S1..Sn. Units that can contain an eligibility
condition are "candidates": the extractor must account for every candidate unit with an
explicit status, and every requirement must cite the unit(s) it came from. Long schemes
are split into chunks of whole units (never mid-unit) that are analysed separately.
"""
from __future__ import annotations

import hashlib
import html
import re
from dataclasses import dataclass
from typing import Iterable

# Order in which sections are presented to the model (and numbered).
SECTIONS = ("name", "target_audience", "description", "eligibility", "exclusions", "benefits",
            "documents_required", "application_process")
# Sections whose every unit may state a condition.
CONDITION_SECTIONS = {"eligibility", "exclusions", "target_audience"}
# Sections where only units with condition-like wording are candidates.
CUE = re.compile(
    r"\b(must|should|shall|eligib\w*|only|not|no|applicant\w*|beneficiar\w*|candidate\w*|age[ds]?|years? old|"
    r"income|earning|resident|residing|domicile|citizen\w*|categor\w*|caste|sc|st|obc|ews|bpl|widow\w*|"
    r"disab\w*|wom[ae]n|girls?|farmers?|students?|minimum|maximum|at least|below|above|exceed\w*|between|"
    r"upto|up to|holding|own\w*|possess\w*|registered|member\w*|valid|required|requirement\w*|condition\w*|"
    r"criteria|criterion|qualif\w*|excluded|exclusion|ineligible|not eligible|limit\w*|should have|must have|"
    r"fisher\w*|fishermen|weaver\w*|artisan\w*|craftsm\w*|labou?rer\w*|workers?|vendors?|entrepreneur\w*|youth|"
    r"girls?|boys?|children|elderly|senior citizens?|pensioners?|tribal\w*|minorit\w*|landless|households?|"
    r"famil\w+|organi[sz]ations?|ngos?|fpos?|cooperative\w*|societ\w+|shgs?|meant for|intended for|aimed at|"
    r"aims to|for the benefit of|targeted at|benefit\w*|support\w*)\b",
    re.IGNORECASE)
STATUSES = ("requirement", "benefit", "process", "document", "background", "not_a_condition")

_ABBREV = re.compile(r"\b(rs|no|nos|sr|dr|mr|mrs|ms|govt|dept|st|vs|viz|etc|e\.g|i\.e|approx|min|max|yrs|"
                     r"sl|art|sec|para|ref|u\.s|inc|ltd|pvt|co|jr|smt|shri|sri|kum)\.$", re.IGNORECASE)
_ITEM_START = re.compile(r"^\s*(?:\(?[0-9]{1,2}[.)]|\(?[a-z][.)]|\(?[ivx]{1,4}[.)]|[•●▪◦\-–*])\s+", re.IGNORECASE)


@dataclass(frozen=True)
class Unit:
    id: str
    section: str
    text: str
    candidate: bool


def html_to_text(s) -> str:
    """Strip HTML but keep list/paragraph boundaries as newlines (they separate conditions)."""
    if not s:
        return ""
    s = str(s)
    s = re.sub(r"(?i)<\s*(br|/p|/li|/div|/tr|/h[1-6])\s*/?>", "\n", s)
    s = re.sub(r"(?i)<\s*li[^>]*>", "\n• ", s)
    s = re.sub(r"<[^>]+>", " ", s)
    # every HTML entity (&#39; &quot; &rsquo; ...): scheme texts copied from portals contain them, and a
    # model quoting "applicant's" must match the source "applicant&#39;s"
    s = html.unescape(html.unescape(s)).replace("\xa0", " ")
    s = re.sub(r"[ \t\r\f\v]+", " ", s)
    s = re.sub(r"\n\s*", "\n", s)
    return s.strip()


def clean(s) -> str:
    """Single-line cleaned text (the form used for hashing and evidence checks)."""
    return re.sub(r"\s+", " ", html_to_text(s)).strip()


def scheme_sections(scheme) -> dict:
    """Every section in full — no limits."""
    return {f: html_to_text(getattr(scheme, f, "") or "") for f in SECTIONS}


def _split_sentences(line: str) -> list:
    """Split a line into sentences without breaking 'Rs. 3,00,000', 'e.g.', decimals or 'No. 5'."""
    out, start = [], 0
    for m in re.finditer(r"[.;!?](?=\s+[\"'(\[]?[A-Z0-9₹])", line):
        piece = line[start:m.end()]
        if _ABBREV.search(piece.rstrip()) or re.search(r"\d\.$", piece) and re.match(r"\s*\d", line[m.end():]):
            continue
        out.append(piece.strip())
        start = m.end()
    tail = line[start:].strip()
    if tail:
        out.append(tail)
    return out


def _pieces(text: str) -> list:
    pieces = []
    for line in text.split("\n"):
        line = line.strip()
        if not line:
            continue
        for p in _split_sentences(line):
            pieces.append(p)
    # A list number glued to the end of the previous sentence ("... PSU job. 19.") belongs to the next item.
    moved, carry = [], ""
    marker = r"\(?(?:\d{1,2}|[a-z]|[ivx]{1,4})[.)]"
    for p in pieces:
        if carry:
            p = carry + " " + p
            carry = ""
        if re.fullmatch(marker, p.strip(), re.IGNORECASE):
            carry = p.strip()
            continue
        m = re.search(r"([.;:!?])\s+(" + marker + r")$", p, re.IGNORECASE)
        if m:
            carry = m.group(2)
            p = p[:m.start(2)].strip()
        moved.append(p)
    if carry:
        moved.append(carry)
    pieces = moved
    # Fold dangling fragments ("and", "or", a lone heading of 1-2 words) into a neighbour.
    merged: list = []
    for p in pieces:
        words = len(p.split())
        if merged and (words <= 2 or re.match(r"^(and|or|but|provided|except)\b", p, re.IGNORECASE)):
            merged[-1] = merged[-1] + " " + p
        else:
            merged.append(p)
    # Very long pieces (no punctuation) are split at semicolons/commas near 600 chars.
    out = []
    for p in merged:
        while len(p) > 900:
            cut = max(p.rfind("; ", 0, 700), p.rfind(", ", 0, 700))
            if cut < 200:
                cut = p.rfind(" ", 0, 700)
            out.append(p[:cut + 1].strip())
            p = p[cut + 1:].strip()
        if p:
            out.append(p)
    return out


def segment(sections: dict) -> list:
    units, n = [], 0
    for sec in SECTIONS:
        text = sections.get(sec) or ""
        if not text.strip():
            continue
        if sec == "name":
            n += 1
            units.append(Unit(f"S{n}", sec, clean(text), False))
            continue
        for p in _pieces(text):
            n += 1
            body = _ITEM_START.sub("", p).strip() or p
            cand = sec in CONDITION_SECTIONS or bool(CUE.search(body))
            units.append(Unit(f"S{n}", sec, p, cand))
    return units


def chunks(units: list, budget_chars: int = 14000) -> list:
    """Split units into chunks of whole units. A unit that continues the previous one
    ("Alternatively...", "Or ...", "However...", "Provided that...") never starts a chunk."""
    total = sum(len(u.text) for u in units)
    if total <= budget_chars:
        return [list(units)]
    out, cur, size = [], [], 0
    cont = re.compile(r"^\s*(alternatively|or\b|however|provided|except|unless|in case|in addition|also|"
                      r"further|such|these|this|the above|and\b)", re.IGNORECASE)
    for u in units:
        if cur and size + len(u.text) > budget_chars and not cont.match(u.text):
            out.append(cur)
            cur, size = [], 0
        cur.append(u)
        size += len(u.text)
    if cur:
        out.append(cur)
    return out


def render_units(units: Iterable[Unit]) -> str:
    lines, last = [], None
    for u in units:
        if u.section != last:
            lines.append(f"## {u.section.replace('_', ' ').upper()}")
            last = u.section
        mark = "*" if u.candidate else " "
        lines.append(f"[{u.id}]{mark} {u.text}")
    return "\n".join(lines)


def full_text(sections: dict) -> str:
    return " \n ".join(clean(sections.get(s) or "") for s in SECTIONS if sections.get(s))


def text_fingerprint(sections: dict) -> str:
    h = hashlib.sha256()
    for s in SECTIONS:
        h.update(f"{s}={clean(sections.get(s) or '')}\n".encode())
    return h.hexdigest()
