"""
Layer 1 + 2: ingestion and basic NLP preprocessing. NO semantic decisions are made here.

Every section is kept verbatim (`raw`). Cleaning (HTML tags, entities, whitespace) builds a character map from
the cleaned text back to the raw text, so every statement and every quoted piece of evidence has exact
`source_start` / `source_end` offsets into the ORIGINAL section text.
"""
from __future__ import annotations

import gzip
import hashlib
import html
import json
import re
from dataclasses import asdict, dataclass, field

SECTIONS = ("description", "target_audience", "eligibility", "exclusions", "benefits", "documents_required",
            "application_process")
ENTITY = re.compile(r"&(#\d+|#x[0-9a-fA-F]+|[a-zA-Z]+);|&(\d{2,3});")   # incl. broken '&39;' seen in the catalogue
TAG = re.compile(r"<[^>]{0,200}>")
BLOCK_TAG = re.compile(r"(?i)^<\s*/?\s*(p|br|li|ul|ol|div|tr|h[1-6])\b")
ITEM = re.compile(r"^\s*(?:\(?[0-9]{1,2}[.)]|\(?[a-zA-Z][.)]|\(?[ivxIVX]{1,4}[.)]|[-•*·▪●])\s+")
CUE = re.compile(r"(?i)\b(must|should|shall|eligib|not eligible|ineligible|only|age|years?|income|lakh|resident|domicile|"
                 r"belong|category|caste|sc|st|obc|woman|women|female|widow|farmer|land|acre|hectare|student|class|degree|"
                 r"member|registered|licen[cs]e|experience|unless|except|provided that|either|any one|preference|priority|"
                 r"relax|exempt|disab|bpl|employ)")


@dataclass
class Statement:
    id: str
    section: str
    text: str                 # cleaned
    source_start: int         # offsets into the RAW section text
    source_end: int
    raw: str                  # the raw span
    duplicate_of: str | None = None
    relevance_hint: bool = False


@dataclass
class Scheme:
    scheme_id: int
    name: str
    sections: dict            # section -> raw text (verbatim)
    statements: list = field(default_factory=list)
    extra: dict = field(default_factory=dict)   # other catalogue fields (legacy structured columns), untouched

    def to_dict(self):
        d = asdict(self)
        d["statements"] = [asdict(s) if not isinstance(s, dict) else s for s in self.statements]
        return d


def clean_with_map(raw: str) -> tuple[str, list[int]]:
    """Clean text + map[i] = raw offset of cleaned char i (len(map) == len(clean)+1, last = len(raw))."""
    out, mp = [], []
    i, n = 0, len(raw)
    while i < n:
        ch = raw[i]
        if ch == "<":
            m = TAG.match(raw, i)
            if m:
                if BLOCK_TAG.match(m.group(0)):
                    out.append("\n")
                    mp.append(i)
                i = m.end()
                continue
        if ch == "&":
            m = ENTITY.match(raw, i)
            if m:
                ent = m.group(0)
                dec = html.unescape(ent) if m.group(1) else chr(int(m.group(2)))
                for c in dec:
                    out.append(c)
                    mp.append(i)
                i = m.end()
                continue
        out.append(ch)
        mp.append(i)
        i += 1
    # collapse runs of spaces/tabs (keep newlines as statement boundaries)
    text, m2 = [], []
    prev_space = False
    for c, o in zip(out, mp):
        if c in " \t\r ":
            if prev_space:
                continue
            c, prev_space = " ", True
        else:
            prev_space = False
        text.append(c)
        m2.append(o)
    m2.append(len(raw))
    return "".join(text), m2


def _split_spans(text: str) -> list[tuple[int, int]]:
    """Statement spans in cleaned text: lines (list items stay separate), then sentences inside long lines."""
    spans = []
    for lm in re.finditer(r"[^\n]+", text):
        a, b = lm.start(), lm.end()
        line = text[a:b]
        if not line.strip():
            continue
        # sentence boundaries: '. ' / '? ' / '! ' / '; ' followed by an upper-case letter, digit, '(' or quote,
        # but not after common abbreviations (Rs. No. etc.)
        cuts = [0]
        for sm in re.finditer(r"(?<=[.?!;])\s+(?=[A-Z0-9(\"'“])", line):
            before = line[max(0, sm.start() - 4):sm.start()].lower()
            if re.search(r"\b(rs|no|nos|sr|dr|mr|mrs|ms|st|vs|etc|i\.e|e\.g|govt|dept|approx|viz)\.$", before):
                continue
            cuts.append(sm.end())
        cuts.append(len(line))
        for s, e in zip(cuts, cuts[1:]):
            seg = line[s:e]
            lead = len(seg) - len(seg.lstrip())
            trail = len(seg.rstrip())
            if seg.strip():
                spans.append((a + s + lead, a + s + trail))
    # a bare list marker on its own line ("1.", "(a)", "-") belongs to the statement that follows it
    merged, i = [], 0
    while i < len(spans):
        s, e = spans[i]
        if BARE_MARKER.fullmatch(text[s:e].strip()) and i + 1 < len(spans):
            merged.append((s, spans[i + 1][1]))
            i += 2
            continue
        merged.append((s, e))
        i += 1
    return merged


BARE_MARKER = re.compile(r"\(?[0-9]{1,2}[.)]|\(?[a-zA-Z][.)]|\(?[ivxIVX]{1,4}[.)]|[-•*·▪●]")


def norm_key(s: str) -> str:
    s = ITEM.sub("", s)
    return " ".join(re.sub(r"[^a-z0-9]+", " ", s.lower()).split())


def preprocess(record: dict) -> Scheme:
    sections = {sec: (record.get(sec) or "") for sec in SECTIONS if (record.get(sec) or "").strip()}
    extra = {k: v for k, v in record.items() if k not in SECTIONS and k not in ("id", "name")}
    sch = Scheme(scheme_id=record["id"], name=record.get("name") or "", sections=sections, extra=extra)
    seen, n = {}, 0
    for sec in SECTIONS:
        raw = sections.get(sec)
        if not raw:
            continue
        clean, mp = clean_with_map(raw)
        for a, b in _split_spans(clean):
            n += 1
            text = " ".join(clean[a:b].split())
            st = Statement(id=f"S{n}", section=sec, text=text, source_start=mp[a], source_end=mp[b] if b < len(mp) else len(raw),
                           raw=raw[mp[a]:(mp[b] if b < len(mp) else len(raw))], relevance_hint=bool(CUE.search(text)))
            k = norm_key(text)
            if k and k in seen:
                st.duplicate_of = seen[k]
            elif k:
                seen[k] = st.id
            sch.statements.append(st)
    return sch


def locate(sch: Scheme, statement_ids: list, quote: str):
    """Find an evidence quote inside the cited statements (whitespace/case tolerant).
    Returns (statement_id, section, raw_start, raw_end) or None. Offsets are into the RAW section text."""
    q = " ".join((quote or "").split()).lower()
    if not q:
        return None
    by_id = {s.id: s for s in sch.statements}
    for sid in statement_ids or []:
        s = by_id.get(sid)
        if s is None:
            continue
        clean, mp = clean_with_map(sch.sections[s.section])
        # search in the statement's own region of the cleaned section text
        lo = next((i for i, o in enumerate(mp) if o >= s.source_start), 0)
        hi = next((i for i, o in enumerate(mp) if o >= s.source_end), len(clean))
        region = clean[lo:hi]
        norm_region, back = [], []
        prev = False
        for i, c in enumerate(region):
            if c.isspace():
                if prev:
                    continue
                c, prev = " ", True
            else:
                prev = False
            norm_region.append(c.lower())
            back.append(i)
        hay = "".join(norm_region)
        at = hay.find(q)
        if at < 0:
            continue
        a = lo + back[at]
        b = lo + back[at + len(q) - 1] + 1
        return s.id, s.section, mp[a], mp[b] if b < len(mp) else len(sch.sections[s.section])
    return None


def load_catalogue(path: str) -> tuple[list, str]:
    raw = gzip.open(path, "rb").read()
    return json.loads(raw)["schemes"], hashlib.sha256(raw).hexdigest()
