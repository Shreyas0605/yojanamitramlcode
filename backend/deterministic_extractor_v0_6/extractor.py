from __future__ import annotations
import hashlib, re
from .attribute_discovery import discover_attributes
from .classification import classify_statement
from .logic import atomic_clauses, parse_logic
from .text_processor import sentences
from .types import ConditionKind, SourceClass, ReviewStatus, AttributeStatus
from .value_parser import parse_values

CONDITION_CLASSES={SourceClass.MANDATORY_ELIGIBILITY.value,SourceClass.CONDITIONAL_ELIGIBILITY.value,
 SourceClass.EXCLUSION.value,SourceClass.EXCEPTION_RELAXATION.value,SourceClass.PRIORITY.value,SourceClass.AMBIGUOUS.value}

def _kind(source_class: str) -> str:
    if source_class==SourceClass.EXCLUSION.value: return ConditionKind.EXCLUSION.value
    if source_class==SourceClass.EXCEPTION_RELAXATION.value: return ConditionKind.EXCEPTION.value
    if source_class==SourceClass.PRIORITY.value: return ConditionKind.PRIORITY.value
    return ConditionKind.ELIGIBILITY.value

def _condition_id(sid,field,start,index,text):
    raw=f"{sid}|{field}|{start}|{index}|{text.casefold()}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]

def _attribute_value(attr,text):
    key=attr["attribute_key"]; s=text.casefold()
    if key in {"state","x_state_residence"}:
        m=re.search(r"\b(?:resident|domicile|native|state of)\s+(?:of\s+)?([A-Z][A-Za-z &-]+?)(?:[.,;]|\s+(?:state|for|and|who|aged|age)\b|$)",text)
        if m: return m.group(1).strip()
    if key=="social_category":
        vals=[]
        for term in ("Scheduled Caste","Scheduled Tribe","SC","ST","OBC","Most Backward Classes","General","EWS","minority"):
            if re.search(r"\b"+re.escape(term)+r"\b",text,re.I) and term not in vals: vals.append(term)
        if vals: return vals
    if key=="gender":
        vals=[v for v in ("women","woman","female","men","male","transgender") if re.search(r"\b"+v+r"\b",s)]
        if vals: return vals
    return None

def extract_scheme(record: dict, existing: dict) -> dict:
    sid=record.get("id")
    if sid is None: raise ValueError("scheme record missing id")
    name=record.get("name") or f"Scheme {sid}"
    statement_rows=[]; conditions=[]; unresolved=[]; seen={}; status_by_field={}
    fields=("eligibility","exclusions","description","benefits","documents_required","application_process","target_audience")
    for field in fields:
        for sent_idx,(text,start,end) in enumerate(sentences(record.get(field))):
            source_class,reason=classify_statement(text,field)
            statement_id=_condition_id(sid,field,start,0,text)
            statement={"statement_id":statement_id,"scheme_id":sid,"source_field":field,"sentence_index":sent_idx,
                "char_start":start,"char_end":end,"source_text":text,"source_classification":source_class.value,
                "classification_reason":reason,"condition_ids":[],"processing_status":"classified_no_condition"}
            norm=re.sub(r"\W+"," ",text.casefold()).strip()
            if norm in seen:
                statement["processing_status"]="duplicate_statement"
                statement["duplicate_of_statement_id"]=seen[norm]
                statement_rows.append(statement); continue
            seen[norm]=statement_id
            if source_class.value not in CONDITION_CLASSES:
                statement_rows.append(statement); continue
            parent_logic=parse_logic(text)
            clauses=atomic_clauses(text,lambda t: bool(discover_attributes(t,existing)))
            if not clauses: clauses=[text]
            review_logic=parent_logic.get("review_required",False)
            for atom_index,atom in enumerate(clauses):
                attrs=discover_attributes(atom,existing)
                kind=_kind(source_class.value)
                review_reasons=[]
                if source_class==SourceClass.AMBIGUOUS: review_reasons.append("source classification ambiguous")
                if review_logic: review_reasons.append("mixed or uncertain connector scope")
                if not attrs: review_reasons.append("no attribute mapping discovered")
                if any(a.get("status")==AttributeStatus.PROPOSED_PENDING_REVIEW.value for a in attrs): review_reasons.append("custom attribute proposal requires review")
                parsed=parse_values(atom,attrs[0]["attribute_key"] if attrs else None)
                cid=_condition_id(sid,field,start,atom_index,atom)
                c={"condition_id":cid,"scheme_id":sid,"scheme_name":name,"source_field":field,
                    "source_sentence_index":sent_idx,"source_char_start":start,"source_char_end":end,
                    "source_sentence":text,"condition_text":atom,"source_classification":source_class.value,
                    "condition_kind":kind,"attributes":attrs,"operator":parsed["operator"],"value":parsed["value"],
                    "unit":parsed["unit"],"time_period":parsed["time_period"],"raw_value":parsed["raw_value"],
                    "negated":parsed["negated"],"subject_scope":attrs[0].get("subject_scope") if attrs else "applicant",
                    "logic_group":{"id":statement_id,"expression":parent_logic,"clause_index":atom_index,"clause_count":len(clauses)},
                    "extraction_method":"deterministic_contextual_rules_v0_6","review_status":ReviewStatus.REQUIRED.value if review_reasons else ReviewStatus.NOT_REQUIRED.value,
                    "review_required":bool(review_reasons),"review_reasons":review_reasons}
                conditions.append(c); statement["condition_ids"].append(cid)
                if c["review_required"]: unresolved.append({"scheme_id":sid,"scheme_name":name,"condition_id":cid,"source_field":field,"source_sentence":text,"condition_text":atom,"reason":"; ".join(review_reasons)})
            statement["processing_status"]="condition_extracted_needs_review" if any(conditions[-len(clauses):][i]["review_required"] for i in range(len(clauses))) else "condition_extracted"
            statement_rows.append(statement)
    structured={k:record.get(k) for k in ("min_age","max_age","min_income","max_income","allowed_genders","allowed_castes","allowed_states","allowed_occupations","allowed_education","allowed_marital_status","disability_requirement","disability_percentage_min","residence_requirement","land_type_requirement","orphan_requirement","tribal_requirement","minority_requirement","senior_citizen_requirement","widow_requirement","bank_account_required","aadhaar_required","allowed_ration_card_types","min_education_level","mutually_exclusive_with") if record.get(k) is not None}
    cls_counts={x.value:sum(r["source_classification"]==x.value for r in statement_rows) for x in SourceClass}
    kind_counts={x.value:sum(c["condition_kind"]==x.value for c in conditions) for x in ConditionKind}
    summary={"scheme_id":sid,"scheme_name":name,"statement_count":len(statement_rows),"condition_count":len(conditions),
        "source_classification_counts":cls_counts,"condition_kind_counts":kind_counts,"unresolved_condition_count":sum(c["review_required"] for c in conditions),
        "extraction_status":"completed_with_review" if unresolved else "completed"}
    return {"scheme_id":sid,"scheme_name":name,"conditions":conditions,"statement_audit":statement_rows,
        "unresolved":unresolved,"existing_structured_rule_snapshot":structured,"summary":summary}
