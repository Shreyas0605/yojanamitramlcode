"""Candidate classification and atom extraction using transparent phrase/rule patterns."""
from __future__ import annotations
import re
from .config import ELIGIBILITY_CUES, NON_ELIGIBILITY_CUES, PRIORITY_CUES, EXCEPTION_CUES
from .logic_parser import parse_logic

_NEG = re.compile(r"\b(?:not|never|no|neither|ineligible|prohibited|excluded|cannot|mustn't|shall not|isn't|aren't)\b", re.I)
_AGE = re.compile(r"\b(?:age(?:d)?\s*(?:of|between|from)?\s*)?(\d{1,3}(?:\.\d+)?)\s*(?:years?(?:\s+of\s+age)?|yrs?)(?:\s*(?:to|and|[-–])\s*(\d{1,3}(?:\.\d+)?)\s*(?:years?|yrs?)?)?", re.I)
_MONEY = re.compile(r"(?P<currency>₹|rs\.?\s*|inr\s*)?\s*(?P<n>\d[\d,]*(?:\.\d+)?)\s*(?P<scale>crore|crores|cr|lakh|lakhs|lac|lacs|thousand|million|k)?", re.I)
_STATE_NAMES = ("Andhra Pradesh","Arunachal Pradesh","Assam","Bihar","Chhattisgarh","Goa","Gujarat","Haryana","Himachal Pradesh","Jharkhand","Karnataka","Kerala","Madhya Pradesh","Maharashtra","Manipur","Meghalaya","Mizoram","Nagaland","Odisha","Punjab","Rajasthan","Sikkim","Tamil Nadu","Telangana","Tripura","Uttar Pradesh","Uttarakhand","West Bengal","Delhi","Jammu and Kashmir","Ladakh","Puducherry")
_CATEGORY_TERMS = ("Scheduled Castes", "Scheduled Caste", "Scheduled Tribes", "Scheduled Tribe", "SC/ST", "SC", "ST", "OBC", "EWS", "Economically Weaker Section", "Denotified Nomadic Tribes", "minority")
_GENDER_TERMS = ("women", "woman", "female", "girl child", "men", "male", "transgender")
_OCC_TERMS = ("farmer", "agricultural labourer", "agricultural laborer", "artisan", "craftsperson", "fisherman", "weaver", "street vendor", "construction worker", "government employee", "self-employed", "unorganised sector", "unorganized sector")
_EDU_TERMS = ("Ph.D", "PhD", "M.D", "M.S", "postgraduate", "post-graduate", "master's degree", "bachelor's degree", "graduate", "diploma", "ITI", "class 8", "class VIII", "10th pass", "12th pass")
_DOC_TERMS = ("certificate", "passbook", "Aadhaar", "Aadhar", "PAN card", "land records", "marksheet", "mark sheet", "license", "licence", "UDID")

def classify_sentence(text: str, source_field: str) -> tuple[str, str]:
    s = text.strip(); low = s.lower()
    if not s: return "non_eligibility_information", "empty"
    if any(cue in low for cue in PRIORITY_CUES) or re.search(r"\b(priority|preference|preferential)\b", low):
        return "priority_condition", "explicit priority language"
    if any(cue in low for cue in EXCEPTION_CUES) and source_field in {"eligibility", "exclusions"}:
        return "exception", "exception/relaxation cue"
    if any(x in low for x in ("must submit", "must provide", "certificate required", "proof of", "supporting document")):
        return "supporting_document_or_evidence", "documentary proof language rather than a beneficiary qualification"
    if source_field == "exclusions":
        if _has_condition_cue(low): return "exclusion", "exclusions source field"
        return "ambiguous_requiring_review", "exclusion field lacks clear subject/condition"
    if source_field == "eligibility":
        logical_text=re.sub(r"\b(?:not\s+(?:exceed|more than|less than|above|below)|no\s+(?:more than|less than))\b", "", low)
        if re.search(r"\b(?:not eligible|ineligible|not allowed|prohibited|excluded|cannot|must not|shall not|no\s+(?:applicant|member|person|household))\b", logical_text):
            return "exclusion", "explicit negative eligibility predicate"
        if _has_condition_cue(low): return "eligibility_condition", "eligibility source field and condition cue"
        if re.search(r"\b(?:and society|and community|general public)\b", low):
            return "ambiguous_requiring_review", "group description is too broad or incomplete"
        if re.match(r"^(?:all\s+)?(?:(?:sc|st|obc|ews)(?:\s*/\s*(?:sc|st|obc|ews))*\s+)?(?:citizens?|residents?|applicants?|students?|school children|farmers?|women|men|girl child|girl students?|street vendors?|artisans?|retired|senior citizens?|persons with disabilities|households?|unemployed|youth|pregnant women|lactating mothers|buyers? of|talented sports persons|pre-school)\b", low):
            return "eligibility_condition_candidate", "nominal beneficiary group; verify scope and qualifiers"
        return "ambiguous_requiring_review", "eligibility field sentence lacks clear condition cue"
    # Eligibility facts can appear in descriptions/benefits/documents/application text, but avoid treating process as a gate.
    if any(x in low for x in ("must submit", "must provide", "certificate required", "proof of", "supporting document")):
        return "supporting_document_or_evidence", "evidence/document language"
    if re.search(r"\b(after (?:approval|selection|sanction)|selected candidate|upon approval|during the tenure|post[- ]selection)\b", low):
        return "post_approval_or_selection_obligation", "post-selection timing cue"
    if any(cue in low for cue in NON_ELIGIBILITY_CUES) and not _has_condition_cue(low):
        return "non_eligibility_information", "benefit/process phrase"
    if _has_condition_cue(low):
        return "eligibility_condition_candidate", "condition cue in non-eligibility source"
    if any(re.search(r"\b" + re.escape(term.lower()) + r"\b", low) for term in _STATE_NAMES + _CATEGORY_TERMS + _GENDER_TERMS + _OCC_TERMS + _EDU_TERMS + _DOC_TERMS):
        return "ambiguous_requiring_review", "eligibility-like entity without explicit relation"
    return "non_eligibility_information", "no eligibility cue"

def _has_condition_cue(low):
    return any(cue in low for cue in ELIGIBILITY_CUES) or bool(re.search(r"\b(?:aged?|age)\s+\d|\b(?:income|earnings?)\b.{0,50}(?:not exceed|less than|below|up to|maximum|limit|₹|rs\.?\s*\d|\d)", low))

def split_atoms(text: str):
    """Split only conjunctions that appear to enumerate separate clauses; retain parent logic."""
    logic = parse_logic(text)
    if logic.get("op") in {"AND", "OR", "either_or", "exception", "unless", "conditional", "neither_nor", "mixed_connectors"}:
        children = logic.get("children") or []
        if len(children) >= 2:
            return children, logic
    return [text.strip()], logic

def extract_operator_value(text: str):
    s = text.strip(); low = s.lower()
    op = None; value = None; unit = None; period=None; confidence = "none"
    if re.search(r"\bmonthly\b",low): period="monthly"
    elif re.search(r"\b(?:annual|annually|per annum|yearly)\b",low): period="annual"
    # Age range / bounds; parse ranges before a lone numeric threshold.
    if re.search(r"\b(?:age|aged|years? old|years? of age)\b", low):
        m = re.search(r"\b(?:aged?\s*)?(?:between\s+)?(\d{1,3})\s*(?:years?|yrs?)?\s*(?:to|and|[-–])\s*(\d{1,3})\s*(?:years?|yrs?)\b", s, re.I)
        if not m:
            m = re.search(r"\b(?:age|aged)\s*(?:of\s*)?(\d{1,3})\s*(?:to|[-–])\s*(\d{1,3})\b", s, re.I)
        if m:
            a, b = float(m.group(1)), float(m.group(2))
            if a.is_integer(): a = int(a)
            if b.is_integer(): b = int(b)
            unit = "years"
            op, value, confidence = "between_inclusive_unspecified", [a,b], "high"
        else:
            m = _AGE.search(s)
            if m:
                a = float(m.group(1))
                if a.is_integer(): a = int(a)
                unit = "years"
                if re.search(r"\b(?:under|below|less than|younger than)\b", low): op, value, confidence = "lt", a, "high"
                elif re.search(r"\b(?:over|above|older than|more than)\b", low): op, value, confidence = "gt", a, "high"
                elif re.search(r"\b(?:at least|minimum|not less than|no less than|and above|or above)\b", low): op, value, confidence = "gte", a, "high"
                elif re.search(r"\b(?:up to|maximum|not exceed|at most|no more than)\b", low): op, value, confidence = "lte", a, "high"
                else: op, value, confidence = "mentioned", a, "medium"
    if value is None and re.search(r"\b(?:income|earnings?|pension|loan|cost|marks?|percentage|score|acres?|hectares?|land)\b", low):
        matches = list(_MONEY.finditer(s))
        # Prefer numeric token near a financial/unit mention.
        for m in matches:
            raw_num = m.group("n")
            if not raw_num: continue
            start = m.start(); after = s[m.end():m.end()+20].lower(); before=s[max(0,start-30):start].lower()
            if not (m.group("currency") or m.group("scale") or re.search(r"\b(?:income|earnings?|pension|loan|cost|marks?|percentage|score|acres?|hectares?)\b", before+after)): continue
            try: num=float(raw_num.replace(",",""))
            except ValueError: continue
            scale=(m.group("scale") or "").lower()
            num *= 10_000_000 if scale in ("crore","crores","cr") else 100_000 if scale in ("lakh","lakhs","lac","lacs") else 1000 if scale in ("thousand","k") else 1_000_000 if scale=="million" else 1
            nearby=(before+" "+after)
            if re.search(r"\b(?:percent|percentage)\b|%",nearby): unit="percent"
            elif re.search(r"\b(?:acres?|hectares?)\b",nearby): unit="area:"+re.search(r"\b(?:acres?|hectares?)\b",nearby).group(0).lower()
            elif re.search(r"\byears?\b",nearby): unit="years"
            else: unit="currency" if m.group("currency") or scale else None
            value=num
            if re.search(r"\b(?:not exceed|less than or equal|at most|no more than|up to|maximum|<=)\b", low): op="lte"
            elif re.search(r"\b(?:more than|exceed|greater than|above|>)\b", low): op="gt"
            elif re.search(r"\b(?:at least|minimum|not less than|no less than|>=)\b", low): op="gte"
            elif re.search(r"\b(?:less than|below|under|<)\b", low): op="lt"
            else: op="mentioned"
            confidence="high" if op!="mentioned" else "medium"
            break
    # Evidence-bound non-currency quantities that the money parser must not
    # reinterpret as rupees (experience years, land area, disability percent).
    if value is None:
        m = re.search(r"\b(?:at least|minimum of|minimum)\s+(\d+(?:\.\d+)?)\s+years?\s+(?:of\s+)?(?:professional\s+)?experience\b", s, re.I)
        if m:
            value=float(m.group(1)); unit="years_experience"; op="gte"; confidence="high"
    if value is None:
        m = re.search(r"\b(?:at least|minimum of|minimum)\s+(\d+(?:\.\d+)?)\s+(acres?|hectares?)\b", s, re.I)
        if m:
            value=float(m.group(1)); unit=m.group(2).lower(); op="gte"; confidence="high"
    if value is None:
        m = re.search(r"\b(?:at least|minimum of|minimum)\s+(\d+(?:\.\d+)?)\s*(?:percent|%)\b", s, re.I)
        if m:
            value=float(m.group(1)); unit="percent"; op="gte"; confidence="high"
    logical_negation = re.sub(r"\b(?:not\s+(?:exceed|more than|less than|above|below)|no\s+(?:more than|less than))\b", "", s, flags=re.I)
    negated = bool(_NEG.search(logical_negation))
    if op is None and negated: op="is_false"; confidence="medium"
    return {"operator": op, "value": value, "unit": unit, "period":period,"negated": negated, "confidence": confidence}

def classify_kind(text: str, source_field: str, status: str):
    low = text.lower()
    if status == "priority_condition": return "priority"
    if status == "exception" or re.search(r"\b(except|unless|provided that|subject to|relaxation)\b", low): return "exception"
    if status == "supporting_document_or_evidence": return "supporting_document"
    logical_text=re.sub(r"\b(?:not\s+(?:exceed|more than|less than|above|below)|no\s+(?:more than|less than))\b", "", low)
    if status == "exclusion" or re.search(r"\b(not eligible|ineligible|excluded|shall not|must not|cannot|prohibited|not allowed|no\s+(?:applicant|member|person|household))\b", logical_text): return "exclusion"
    return "inclusion"\n