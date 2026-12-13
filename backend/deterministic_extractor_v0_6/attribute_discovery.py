from __future__ import annotations
import json, re, sqlite3
from pathlib import Path
from .types import AttributeStatus

def load_existing(root: Path) -> dict:
    attrs={}
    try:
        import sys
        sys.path.insert(0,str(root))
        from ymcore.attributes import STATIC, ALIASES
        for a in STATIC.values():
            attrs[a.id]={**a.public(),"status":AttributeStatus.EXISTING_STANDARD.value,
                         "synonyms":sorted({s for o in a.options for s in o.synonyms})}
        for alias,canonical in ALIASES.items():
            if canonical in attrs: attrs[canonical].setdefault("aliases",[]).append(alias)
    except Exception:
        pass
    db=root/"instance"/"yojanamitra.db"
    if db.exists():
        try:
            con=sqlite3.connect(f"file:{db.as_posix()}?mode=ro",uri=True); con.row_factory=sqlite3.Row
            for row in con.execute("SELECT * FROM ym_attribute_definition"):
                d=dict(row); key=d.get("id")
                if not key or d.get("merged_into"): continue
                try: options=json.loads(d.get("options_json") or "[]")
                except Exception: options=[]
                attrs.setdefault(key,{"id":key,"label":d.get("label") or key,"description":d.get("help") or "",
                    "type":d.get("data_type") or "bool","options":options,"category":d.get("category") or "other",
                    "status":AttributeStatus.EXISTING_CUSTOM.value,"synonyms":[]})
            con.close()
        except Exception: pass
    return attrs

def _custom(key,label,definition,phrase,dtype="bool",unit=None,values=None,related=(),evidence=()):
    return {"key":"x_"+key,"label":label,"definition":definition,"data_type":dtype,"unit":unit,
        "allowed_values":values,"synonyms":[],"related_but_distinct":list(related),"verification_method":"scheme-specific source evidence; human review before approval",
        "evidence_types":list(evidence),"source_phrase":phrase,"status":AttributeStatus.PROPOSED_PENDING_REVIEW.value,
        "human_review_required":True}

def _make(key,phrase,existing,label=None,definition=None,kind="standard",**extra):
    if key in existing:
        item={"attribute_key":key,"status":existing[key].get("status",AttributeStatus.EXISTING_CUSTOM.value),"match":phrase}
        item.update(extra); return item
    if kind=="custom":
        c=_custom(extra.pop("custom_key",key),label or key.replace("_"," ").title(),definition or f"Applicant meets the scheme-specific requirement: {phrase}",phrase,**extra)
        return {"attribute_key":c["key"],"status":c["status"],"match":phrase,"proposal":c}
    return {"attribute_key":key,"status":AttributeStatus.UNMAPPED_REVIEW.value,"match":phrase,"reason":"candidate standard attribute is absent from the loaded registry"}

def discover_attributes(text: str, existing: dict) -> list[dict]:
    s=text or ""; low=s.lower(); found=[]
    def add(item):
        if item and not any(x["attribute_key"]==item["attribute_key"] for x in found): found.append(item)
    # Explicit distinctions precede broad vocabulary matches.
    rules=[
      (r"\b(?:registered\s+)?tenant farmer\b","is_tenant_farmer","Registered tenant farmer","Registered tenant farmer status", "standard"),
      (r"\b(?:lease|leases|leased|leasing)\b.{0,60}\b(?:agricultural )?land\b|\b(?:agricultural )?land\b.{0,50}\b(?:lease|leased)\b","","Agricultural land lease status","Whether the applicant holds agricultural land under lease, distinct from ownership, cultivation, or registered tenancy.","custom","land_lease_status"),
      (r"\b(?:cultivat\w+|sharecropper|share-cropper)\b.{0,70}\b(?:land|crop|farm|agricultur\w*)?\b|\b(?:land|farm)\b.{0,50}\bcultivat\w+\b","","Agricultural cultivation status","Whether the applicant actually cultivates land, distinct from owning, leasing, or tenant registration.","custom","land_cultivation_status"),
      (r"\b(?:own|owns|owned|ownership of)\b.{0,45}\b(?:agricultural )?land\b|\b(?:agricultural land ownership|land owner|landholder|landless)\b","owns_agricultural_land","Agricultural land ownership","Whether the applicant owns the required agricultural land.","standard"),
      (r"\b(?:irrigation source|irrigation access|irrigated land|irrigation facility)\b","","Irrigation access","Whether the applicant has access to the specified irrigation source or facility, distinct from land ownership.","custom","irrigation_access"),
      (r"\b(?:minimum|at least)\s+(\d+)\s*(?:\([^)]*\)\s*)?(?:livestock|animals|cattle|milch animals|goats|sheep|buffaloes|cows)\b|\b(?:own|owns|owned)\b.{0,30}\b(?:livestock|animals|cattle|goats|sheep)\b","","Owned livestock count","Number of specified animals owned by the applicant; retain species and threshold.","custom","owned_livestock_count","int"),
      (r"\b(?:currently )?enrolled in\s+(?:an?\s+)?(?:iti|vocational|skill development|training)\w*\b","","Current training enrolment","Whether the applicant is currently enrolled in a named training course; distinct from completion or certification.","custom","current_training_enrolment"),
      (r"\b(?:completed|has completed|successfully completed)\s+(?:an?\s+)?(?:iti|vocational|skill development|professional)\s+(?:course|training|programme|program)\b","","Completed training","Whether the applicant completed the named training; distinct from current enrolment or holding a credential.","custom","completed_training"),
      (r"\b(?:registered|registration)\s+(?:on|with|under|in)\s+(?:the )?(dbt|udyam|mca|dipp|ksum|samagra|pfms)[ -]?(?:portal|system|registry|registration)?\b","","Portal or authority registration","Registration with the named portal or authority, including the specific identifier where present.","custom","authority_registration","text"),
      (r"\b(?:udyam registration|registered under udyam)\b","","Udyam registration","Whether the enterprise has valid Udyam registration.","custom","udyam_registration"),
      (r"\b(?:member|membership)\b.{0,55}\b(?:cooperative|co-operative|cooperative society|society|association|union|federation)\b|\b(?:cooperative|co-operative)\b.{0,45}\bmember\b","","Membership in a named organization","Whether the applicant is a member of the specified organization; registered membership and general membership remain distinguishable.","custom","organization_membership","text"),
      (r"\b(?:registered|registration)\b.{0,50}\b(?:enterprise|business|company|startup|start-up)\b|\b(?:enterprise|business|company|startup|start-up)\b.{0,40}\bregistered\b","","Enterprise registration","Whether the business entity is registered; preserve legal form and registering authority.","custom","enterprise_registration","text"),
      (r"\b(?:owns?|owner of)\s+(?:a |the )?(?:business|enterprise|shop|unit|company)\b","","Business ownership","Applicant ownership of a business entity, distinct from operating or managing it.","custom","business_ownership"),
      (r"\b(?:operates?|runs?|manages?)\s+(?:a |the )?(?:business|enterprise|shop|unit|company)\b","","Business operation","Applicant operates or manages a business, distinct from owning it.","custom","business_operation"),
      (r"\b(?:default(?:er|ed|ing)?|loan default|credit default|overdue|outstanding dues|overdue dues)\b","","Financial default or overdue obligation","Whether applicant has defaulted or has an overdue financial obligation; distinct from having received or holding a loan.","custom","financial_default_status"),
      (r"\b(?:previously|already|earlier|prior)\s+(?:received|availed|been granted)\b.{0,60}\b(?:subsidy|subsidies|government benefit|scheme benefit)\b|\b(?:subsidy|scheme benefit)\b.{0,50}\b(?:previously|already|earlier|prior)\b","","Previous subsidy or scheme benefit receipt","Whether the applicant actually received the specified prior subsidy/benefit; distinct from prior application or loan receipt.","custom","prior_subsidy_receipt"),
      (r"\b(?:previously|already|prior|earlier)\s+(?:applied|submitted an application)\b.{0,60}\b(?:scheme|subsidy|benefit)\b","","Previous application","Whether the applicant previously applied; distinct from approval or benefit receipt.","custom","prior_application"),
      (r"\b(?:similar scheme|government scheme)\s+loan\b|\bloan\s+under\s+(?:a\s+)?(?:similar|previous)\s+scheme\b","","Similar scheme loan receipt","Whether the applicant received a loan under a similar scheme, distinct from any loan or default.","custom","similar_scheme_loan_receipt"),
      (r"\b(?:at least|minimum of|minimum)\s+(\d+(?:\.\d+)?)\s+years?\s+(?:of\s+)?(?:relevant |professional |trade )?experience\b|\bexperience of at least\s+(\d+(?:\.\d+)?)\s+years?\b","","Relevant experience duration","Years of experience in the explicitly named field or trade.","custom","relevant_experience_years","number","years"),
      (r"\b(?:registered|registration)\b.{0,45}\b(?:professional body|council|bar council|medical council|engineering council)\b","","Professional-body registration","Registration with the specified professional body, distinct from holding a professional qualification or licence.","custom","professional_body_registration","text"),
      (r"\b(?:fishing|commercial|driving|professional)\s+(?:license|licence)\b","","Specific license or permit","Applicant holds the specifically named license; license type, authority, and validity remain explicit.","custom","named_license","text"),
      (r"\b(?:disability|medical|orthopedic|orthopaedic|caste|income|domicile|iti|vocational|startup|start-up|fishing)\s+certificate\b|\bcertificate (?:issued|recognized|recognised) by\b","","Specific certificate or credential","The named certificate/credential and issuer remain part of the custom definition; not a generic certificate boolean.","custom","named_certificate","text"),
      (r"\b(?:at least|minimum of|minimum)\s+(\d+(?:\.\d+)?)\s*(?:percent|%)\s+(?:disabil|benchmark disability)","disability_percentage_min","Minimum disability percentage","Required disability percentage threshold.","standard"),
      (r"\b(?:persons? with disabilities|persons? with disability|disabled|disability)\b","is_disabled","Disability status","Applicant disability status, distinct from certification and percentage threshold.","standard"),
      (r"\b(?:age|aged)\b|\b\d{1,3}\s*(?:to|[-–])\s*\d{1,3}\s*years?\b","age","Age","Age or age threshold.","standard"),
      (r"\bmonthly\b.{0,60}\b(?:family|household)\b.{0,30}\bincome\b|\b(?:family|household)\b.{0,60}\bmonthly\b.{0,30}\bincome\b","","Monthly family income","Monthly family or household income; do not collapse into annual income.","custom","monthly_family_income","number","INR/month"),
      (r"\bmonthly\b.{0,35}\bincome\b|\bincome\b.{0,35}\bmonthly\b","","Monthly income","Monthly income; keep its period explicit.","custom","monthly_income","number","INR/month"),
      (r"\b(?:annual|yearly|per annum|family income|household income|income should not exceed|income of)\b","annual_family_income","Annual income","Income threshold; applicant/family scope is retained in condition metadata.","standard"),
      (r"\b(?:recognized|recognised)\s+(?:professional |vocational |technical )?(?:degree|diploma|qualification|certificate)\b","","Recognized qualification","Qualification with recognition requirement; preserve credential type and recognized issuing institution.","custom","recognized_qualification","text"),
      (r"\b(?:at least|minimum of|minimum)\s+(?:five|six|seven|eight|nine|ten|\d+)\s*(?:\(\d+\)\s*)?(?:animals|livestock|cattle|milch animals|cows|buffaloes|goats|sheep)\b","","Owned livestock count","Number and species of livestock owned by the applicant.","custom","owned_livestock_count","int"),
      (r"\b(?:scheduled caste|scheduled tribe|\bsc\b|\bst\b|\bobc\b|backward class|general caste|minority|ews)\b","social_category","Social category","Applicant category requirement.","standard"),
      (r"\b(?:resident of|domicile of|native of|permanent resident of|state of)\s+[A-Z][A-Za-z &-]+","state","State residence","Residence or domicile in a named state.","standard"),
      (r"\b(?:farmer|agricultural labourer|agricultural laborer|artisan|craftsperson|street vendor|construction worker|student|unemployed|fisherman)\b","occupation","Occupation or beneficiary group","Occupation or named beneficiary group.","standard"),
    ]
    for rule in rules:
        pattern,key,label,definition,kind,*tail=rule
        m=re.search(pattern,s,re.I)
        if not m: continue
        phrase=m.group(0)
        dtype=tail[1] if len(tail)>1 else (tail[0] if tail and tail[0] in {"bool","int","number","text"} else "bool")
        unit=tail[2] if len(tail)>2 else None
        if kind=="custom":
            xkey=tail[0] if tail and tail[0] not in {"bool","int","number","text"} else re.sub(r"[^a-z0-9]+","_",phrase.lower()).strip("_")
            if tail and tail[0] in {"bool","int","number","text"}: xkey=re.sub(r"[^a-z0-9]+","_",label.lower()).strip("_")
            if xkey=="named_certificate":
                cm=re.search(r"([a-z][a-z0-9 -]{1,45}?)\s+certificate\b",phrase,re.I)
                credential=(cm.group(1) if cm else phrase).lower()
                credential=re.sub(r"\b(?:a|an|the|valid|recognized|recognised)\b","",credential)
                xkey=re.sub(r"[^a-z0-9]+","_",credential).strip("_")+"_certificate"
            if xkey=="named_license":
                lm=re.search(r"([a-z][a-z0-9 -]{1,45}?)\s+(?:licen[cs]e)\b",phrase,re.I)
                license_type=(lm.group(1) if lm else phrase).lower()
                license_type=re.sub(r"\b(?:a|an|the|valid)\b","",license_type)
                xkey=re.sub(r"[^a-z0-9]+","_",license_type).strip("_")+"_license"
            prop=_custom(xkey,label,definition,phrase,dtype=dtype,unit=unit)
            if xkey.endswith("_certificate"):
                prop["credential_name"]=xkey.removesuffix("_certificate").replace("_"," ")
                authority=re.search(r"\b(?:issued|recognized|recognised|certified)\s+by\s+([^,.;]+)",s,re.I)
                prop["issuing_authority"]=authority.group(1).strip() if authority else None
                prop["validity_requirement"]="validity language preserved in source phrase" if re.search(r"\bvalid\b",s,re.I) else None
            if xkey.endswith("_license"):
                prop["credential_name"]=xkey.removesuffix("_license").replace("_"," ")+" license"
                authority=re.search(r"\b(?:issued|recognized|recognised)\s+by\s+([^,.;]+)",s,re.I)
                prop["issuing_authority"]=authority.group(1).strip() if authority else None
            item={"attribute_key":prop["key"],"status":prop["status"],"match":phrase,"proposal":prop}
        else:
            item=_make(key,phrase,existing,label,definition)
        add(item)
    # Explicit fallback discovery: preserve an unknown predicate/object phrase as a distinct pending concept.
    if not found and re.search(r"\b(?:must|shall|should|required to|needs to|is required to)\b",low):
        m=re.search(r"\b(?:must|shall|should|required to|needs to|is required to)\s+(?:have|hold|possess|maintain|complete|obtain|be|remain|belong to|register(?:ed)?|operate|own)\s+(.{3,90})",s,re.I)
        if m:
            obj=re.sub(r"[.;,]+$","",m.group(1)).strip()
            obj=re.split(r"\b(?:unless|except|provided that|if)\b",obj,flags=re.I)[0].strip()
            slug=re.sub(r"[^a-z0-9]+","_",obj.lower()).strip("_")[:72].strip("_")
            if slug and slug not in {"eligible","the scheme","benefit"}:
                prop=_custom(slug,"Scheme-specific requirement: "+obj,f"Applicant must satisfy the source-stated predicate over {obj}.",obj,dtype="text")
                add({"attribute_key":prop["key"],"status":prop["status"],"match":obj,"proposal":prop,"discovery_method":"predicate_object_fallback"})
    # Subject scope is recorded independently from attribute identity.
    subject=None
    if re.search(r"\b(?:family|household|spouse|husband|wife|minor children|member of family)\b",low): subject="family_or_household"
    elif re.search(r"\b(?:group|shg|self-help group|cooperative|enterprise|company|trust|institution)\b",low): subject="group_or_entity"
    else: subject="applicant"
    for item in found: item["subject_scope"]=subject
    return found
