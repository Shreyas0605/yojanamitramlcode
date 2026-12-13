from __future__ import annotations
import re
from .types import SourceClass

_PRIORITY=re.compile(r"\b(?:priority|preference|preferential treatment|preference shall be given)\b",re.I)
_RELAX=re.compile(r"\b(?:relax(?:ation|ed)?|except|unless|provided that|subject to|however|notwithstanding|may apply up to)\b",re.I)
_EXCLUDE=re.compile(r"\b(?:not eligible|ineligible|cannot apply|not allowed to apply|shall not be eligible|not be eligible|not eligible for|disqualified|debarred|must not have|should not have|not be receiving|not receiving|defaulter|already availed.{0,100}(?:not eligible|cannot apply|ineligible))\b",re.I)
_APPLY=re.compile(r"\b(?:visit|approach|contact|apply online|submit (?:the )?(?:application|form)|fill (?:in )?(?:the )?form|upload (?:the )?(?:document|certificate|form)|send (?:the )?application|apply through)\b",re.I)
_POST=re.compile(r"\b(?:after approval|after selection|upon selection|after sanction|post[- ]approval|selected beneficiary|during the benefit period|must submit.*after)\b",re.I)
_DOC=re.compile(r"\b(?:upload|submit|attach|provide|produce|enclose).{0,65}\b(?:certificate|proof|document|passbook|marksheet|license|licence|identity card|record)\b|\b(?:supporting document|documentary evidence)\b",re.I)
_BENEFIT=re.compile(r"\b(?:will receive|shall receive|provides? (?:a )?(?:grant|subsidy|pension|scholarship|benefit|assistance)|benefit amount|financial assistance of|subsidy of|up to ₹|amount of ₹|monthly installment|loan amount)\b",re.I)
_CONDITIONAL=re.compile(r"\b(?:if|only if|provided that|subject to|in case|when|where|upon condition that)\b",re.I)
_GATE=re.compile(r"\b(?:eligible|eligibility|applicant|beneficiary|candidate|must|shall|required|requirement|should|only those|only applicants|age limit|income limit|belong to|belongs to|resident of|domicile|registered as|member of|possess|holds?|owns?|cultivat\w+|enrolled|completed|experience|not be|not have|without)\b",re.I)
_HEADER=re.compile(r"^(?:eligibility(?: criteria)?|criteria|note\s*\d*:?|beneficiary allocation:?|other terms and conditions:?|documents required:?)$",re.I)

def classify_statement(text: str, source_field: str) -> tuple[SourceClass,str]:
    s=(text or "").strip(); field=(source_field or "").lower(); low=s.lower()
    if not s or _HEADER.fullmatch(s): return SourceClass.AMBIGUOUS,"empty or heading-only statement"
    if _PRIORITY.search(s): return SourceClass.PRIORITY,"explicit priority/preference relation"
    if _POST.search(s): return SourceClass.POST_APPROVAL_OBLIGATION,"post-selection timing"
    if _APPLY.search(s) and not re.search(r"\b(?:eligible|eligibility|disqualif|not eligible|condition for applying)\b",low):
        return SourceClass.APPLICATION_PROCEDURE,"application action verb without an eligibility predicate"
    if _DOC.search(s) and not re.search(r"\b(?:eligibility|eligible only if|must possess|must hold|must have valid)\b",low):
        return SourceClass.SUPPORTING_DOCUMENT,"document/evidence action rather than applicant gate"
    if field=="documents_required": return SourceClass.SUPPORTING_DOCUMENT,"source field is documents required"
    if field=="application_process" and not re.search(r"\b(?:eligib|not eligible|disqualif|must be registered|must hold|must possess)\b",low):
        return SourceClass.APPLICATION_PROCEDURE,"source field is application process and text is procedural"
    if field=="benefits" and not re.search(r"\b(?:eligible|eligibility|only if|must be|must have|not eligible)\b",low):
        return SourceClass.BENEFIT_CALCULATION if re.search(r"\b(?:amount|percent|percentage|calculated|rate|installment|₹|rs\.?\s*\d)\b",low) else SourceClass.BENEFIT,"benefit source field"
    if _RELAX.search(s) and (field in {"eligibility","exclusions"} or _GATE.search(s)):
        return SourceClass.EXCEPTION_RELAXATION,"explicit exception, relaxation, or conditional qualifier"
    if _EXCLUDE.search(s) and (field in {"eligibility","exclusions"} or _GATE.search(s)):
        return SourceClass.EXCLUSION,"explicit disqualifier or negative eligibility predicate"
    if field=="exclusions":
        return SourceClass.EXCLUSION,"source field explicitly lists exclusions"
    if _CONDITIONAL.search(s) and _GATE.search(s):
        return SourceClass.CONDITIONAL_ELIGIBILITY,"condition has a gate predicate and conditional marker"
    if field=="eligibility" and (re.search(r"\b(?:anyone|everybody|all persons) can apply\b",low) or _GATE.search(s)):
        return SourceClass.MANDATORY_ELIGIBILITY,"eligibility source contains a beneficiary gate predicate"
    if field in {"description","target_audience"} and _GATE.search(s) and re.search(r"\b(?:eligible|eligibility|only|must|shall|required|resident of|belong to)\b",low):
        return SourceClass.CONDITIONAL_ELIGIBILITY if _CONDITIONAL.search(s) else SourceClass.MANDATORY_ELIGIBILITY,"explicit eligibility predicate in descriptive field"
    if field=="benefits": return SourceClass.BENEFIT,"benefit source field without explicit eligibility gate"
    if _GATE.search(s): return SourceClass.AMBIGUOUS,"eligibility-like wording without enough contextual evidence"
    return SourceClass.GENERAL_DESCRIPTION,"no eligibility gate or exclusion identified"
