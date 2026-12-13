"""Existing attribute loading and conservative custom-attribute proposals."""
from __future__ import annotations
import json, re, sqlite3
from pathlib import Path

CUSTOM = {
    "valid_driving_licence": ("Valid driving licence", "Whether the applicant holds a valid driving licence", "bool", "documents"),
    "traditional_trade_engagement": ("Engagement in a specified traditional trade", "Whether the person is currently engaged in the scheme-specified traditional trade", "bool", "occupation"),
    "prior_similar_scheme_loan": ("Prior similar scheme loan", "Whether the applicant received a similar government loan within the stated look-back period", "bool", "finance"),
    "first_postgraduate_degree": ("First postgraduate degree", "Whether the current course is the applicant's first postgraduate degree", "bool", "education"),
    "full_time_enrolment": ("Full-time enrolment", "Whether the applicant is enrolled in a full-time course", "bool", "education"),
    "family_member_government_employee": ("Government employee in family", "Whether a member of the scheme-defined family is a government employee", "bool", "family"),
    "family_benefit_count": ("Family benefit count", "Number of family members who already received the specified scheme benefit", "int", "family"),
    "has_course_admission_offer": ("Course admission or offer", "Whether the applicant has admission or an offer for the specified course", "bool", "education"),
    "institution_accredited": ("Institution accreditation", "Whether the institution is recognized/accredited by the required authority", "bool", "education"),
    "primary_family_income_source": ("Primary family income source", "Whether applicant earnings are the primary source of family income", "bool", "economic"),
    "long_distance_commute": ("Long-distance commute", "Whether the applicant commutes a long distance for work or livelihood", "bool", "location"),
    "land_cultivation_status": ("Land cultivation status", "Whether the applicant cultivates the land (distinct from ownership or lease)", "bool", "land"),
    "land_lease_status": ("Agricultural land lease status", "Whether the applicant leases agricultural land", "bool", "land"),
    "registered_tenant_farmer": ("Registered tenant farmer", "Whether the applicant is registered as a tenant farmer", "bool", "land"),
    "certificate_holding": ("Scheme-specific certificate holding", "Whether the applicant holds the specifically named certificate", "bool", "documents"),
    "professional_experience_years": ("Professional experience", "Years of qualifying professional experience", "float", "occupation"),
    "membership_status": ("Required membership", "Whether the applicant is a member of the specified organization", "bool", "social"),
    "previous_benefit_received": ("Previous benefit receipt", "Whether applicant previously received benefits under the specified scheme", "bool", "other"),
    "business_registration_status": ("Business registration", "Whether the business/enterprise is registered with the specified authority", "bool", "business"),
    "family_relationship_requirement": ("Scheme-defined family relationship", "Whether the applicant meets the scheme-specific relationship/family definition", "text", "family"),
}
_INDIAN_STATE_RE = r"\b(?:Andhra Pradesh|Arunachal Pradesh|Assam|Bihar|Chhattisgarh|Goa|Gujarat|Haryana|Himachal Pradesh|Jharkhand|Karnataka|Kerala|Madhya Pradesh|Maharashtra|Manipur|Meghalaya|Mizoram|Nagaland|Odisha|Punjab|Rajasthan|Sikkim|Tamil Nadu|Telangana|Tripura|Uttar Pradesh|Uttarakhand|West Bengal|Delhi|Jammu and Kashmir|Ladakh|Puducherry)\b"

def load_existing(root: Path):
    attrs = {}
    # The application registry is authoritative and is imported read-only.
    try:
        import sys
        sys.path.insert(0, str(root))
        from ymcore.attributes import STATIC, ALIASES
        for a in STATIC.values():
            attrs[a.id] = {**a.public(), "status": "existing_standard", "synonyms": sorted({s for o in a.options for s in o.synonyms})}
        for alias, canonical in ALIASES.items():
            if canonical in attrs:
                attrs[canonical].setdefault("aliases", []).append(alias)
    except Exception as e:
        attrs = _load_profile_registry(root, e)
    dbp = root / "instance" / "yojanamitra.db"
    if dbp.exists():
        try:
            con = sqlite3.connect(f"file:{dbp.as_posix()}?mode=ro", uri=True)
            con.row_factory = sqlite3.Row
            for row in con.execute("SELECT * FROM ym_attribute_definition"):
                d = dict(row); key = d.get("id")
                if not key: continue
                try: options = json.loads(d.get("options_json") or "[]")
                except Exception: options = []
                if d.get("merged_into"):
                    continue
                attrs.setdefault(key, {"id": key, "label": d.get("label") or key,
                    "description": d.get("help") or "", "type": d.get("data_type") or "bool",
                    "options": options, "category": d.get("category") or "other",
                    "status": "existing_custom", "created_from_scheme_id": d.get("created_from_scheme_id"),
                    "usage_count": d.get("usage_count", 0),
                    "allowed_values": options or None,"range":None,
                    "synonyms":sorted({str(v) for option in options if isinstance(option,dict) for v in option.get("synonyms",[])}),
                    "verification_method":"Existing YojanaMitra attribute metadata; not independently reverified",
                    "related_attributes":[],"distinction_notes":"Existing registered custom attribute; source semantics should be checked before reuse.",
                    "source_schemes":[d.get("created_from_scheme_id")] if d.get("created_from_scheme_id") is not None else [],
                    "confidence_or_status":"existing_custom","human_review_required":False,"source_references":[]})
            con.close()
        except Exception:
            pass
    return attrs

def _load_profile_registry(root, cause):
    p = root / "profile_field_registry.json"
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        entries = data if isinstance(data, list) else data.get("fields", data.get("attributes", []))
        return {x.get("id", x.get("key")): {**x, "status": "existing_standard"} for x in entries if x.get("id", x.get("key"))}
    except Exception:
        return {}

def detect_attribute(text: str, existing: dict):
    s = text.lower()
    # Ordered, evidence-bound patterns. Return only an attribute mapping when a phrase is explicit.
    patterns = [
        (r"\b(age|aged|years? old|date of birth)\b", "age"),
        (r"\b(?:widow|widowed|single woman|unmarried woman)\b", "marital_status"),
        (r"\b(?:income[- ]tax payers?|pays? income tax|taxpayers?)\b", "is_income_tax_payer"),
        (r"\b(?:government employee|government servant|public servant)\b.{0,30}\b(?:family|member)\b|\b(?:family|member)\b.{0,30}\b(?:government employee|government servant|public servant)\b", "govt_employee_in_family"),
        (r"\b(?:income|earnings?)\s+certificate\b", "has_income_certificate"),
        (r"\b(?:caste|sc|st|obc|community)\s+certificate\b", "has_caste_certificate"),
        (r"\b(?:registered\s+)?tenant farmers?\b", "is_tenant_farmer"),
        (r"\b(?:leases?|leased|lease of)\b.{0,50}\b(?:agricultural )?land\b|\b(?:agricultural )?land\b.{0,50}\b(?:leases?|leased)\b", "land_lease_status"),
        (r"\bcurrently enrolled in (?:a )?vocational training\b", "x_enrolled_vocational_training"),
        (r"\bcompleted (?:a )?vocational training\b", "x_completed_vocational_training"),
        (r"\b(?:vocational|iti) certificate\b", None),
        (r"\bmonthly\b.{0,80}\b(?:family|household)\b.{0,30}\b(?:income|earnings?)\b|\bmonthly\b.{0,30}\b(?:income|earnings?)\b.{0,30}\b(?:family|household)\b|\b(?:family|household)\b.{0,60}\bmonthly\b.{0,30}\b(?:income|earnings?)\b", "x_monthly_family_income"),
        (r"\bmonthly\b.{0,35}\b(?:income|earnings?)\b|\b(?:income|earnings?)\b.{0,35}\bmonthly\b", "x_monthly_income"),
        (r"\b(?:annual|family|household|per annum).{0,35}\b(income|earnings?)\b|\b(?:income|earnings?)\b.{0,35}(?:₹|rs\.?\s*\d|inr\s*\d|\d[\d,]*\s*(?:lakh|lakhs|crore|crores))", "annual_family_income" if re.search(r"family|household",s) else "annual_income"),
        (r"\b(woman|women|female|girl|man|men|male|transgender)\b", "gender"),
        (r"\b(scheduled caste|\bsc\b|scheduled tribe|\bst\b|obc|backward class|denotified|nomadic|minority|ews|economically weaker section)\b", "social_category"),
        (r"\b(rural|urban|semi[- ]urban)\b", "residence_area"),
        (r"\b(?:state of residence|domicile|domiciled|resident of the state|state/ut|state or ut)\b|" + _INDIAN_STATE_RE, "state"),
        (r"\b(?:citizenship|national of)\b|(?<!senior )\bcitizens?\b", "is_citizen"),
        (r"\bdistrict\b", "district"),
        (r"\b(?:bpl|below poverty line|antyodaya)\b", "is_bpl"),
        (r"\b(?:ews|economically weaker section)\b", "is_ews"),
        (r"\bpregnant\b", "is_pregnant"),
        (r"\blactating mother|lactating mothers\b", "is_lactating_mother"),
        (r"\bfarmers?\b", "is_farmer"),
        (r"\bstreet vendors?\b", "is_street_vendor"),
        (r"\bartisans?\b", "is_artisan"),
        (r"\bconstruction workers?\b", "is_construction_worker"),
        (r"\bunemployed\b", "is_unemployed"),
        (r"\bsenior citizens?\b", "is_senior_citizen"),
        (r"\bretired (?:defence|defense|armed forces) personnel\b", "is_ex_serviceman_or_dependent"),
        (r"\b(?:persons?|people) with disabilities\b|\bpersons? with disability\b", "is_disabled"),
        (r"\bhead of (?:the )?family\b", "is_head_of_family"),
        (r"\bstudents?\b", "is_student"),
        (r"\b(occupation|employed|employment|workers?|profession|self-employed|self employed|personnel|retired)\b", "occupation"),
        (r"\b(education|educational|degree|diploma|class \d|class [ivx]+|standard|graduates?|postgraduates?|phds?|courses?|enrolled|qualifying examination|marks|pre-school|preschool)\b", "education_level"),
        (r"\b(disab|pwd|physically challenged|differently abled)\w*\b", "is_disabled"),
        (r"\b(owns?\b.{0,60}\b(?:land|acres?)|agricultural land|cultivable land|landholding|land holder|landless|acres? of land|landholder)\b", "owns_agricultural_land"),
        (r"\b(bank account|savings account|post office account)\b", "has_bank_account"),
        (r"\b(aadhaar|aadhar)\b", "has_aadhaar"),
        (r"\bfunctional household tap connection\b", "x_has_functional_household_tap_connection"),
        (r"\bfirst child\b", "x_first_child"),
        (r"\bincome[- ]generating activity\b", "x_income_generating_activity"),
        (r"\bnotified crops?\b", "x_grows_notified_crop"),
        (r"\b(?:buyers?|purchasers?) of (?:electric vehicles?|evs?)\b", "x_buys_electric_vehicle"),
        (r"\b(certificate|certified|registration certificate)\b", None),
        (r"\b(licen[cs]e|learner'?s licence|llr)\b", "valid_driving_licence"),
        (r"\b(loan|credit facility|borrowed)\b", "prior_similar_scheme_loan"),
        (r"\b(previous|previously|earlier|already received|availed|benefit under)\b.{0,50}\b(scheme|benefit|scholarship)\b", "previous_benefit_received"),
        (r"\b(?:family member|member of the applicant's family|member per family|one member per family)\b", "family_relationship_requirement"),
        (r"\b(?:spouse|husband|wife|family member|family members|household)\b", "family_relationship_requirement"),
        (r"\b(?:self[- ]help groups?|\bshg\b)\b", "is_shg_member"),
        (r"\b(?:professional|qualifying) experience\b", "professional_experience_years"),
        (r"\b(?:remote|hilly|mountainous) areas?\b", "residence_area"),
        (r"\b(full[- ]time|part[- ]time|regular mode|distance mode)\b", "full_time_enrolment"),
        (r"\b(first postgraduate|first pg|already acquired.*postgraduate)\b", "first_postgraduate_degree"),
        (r"\b(husband|wife|minor children|family member|family members|household)\b", "family_relationship_requirement"),
        (r"\b(registered.*enterprise|business registration|registered business)\b", "business_registration_status"),
        (r"\b(membership|member of.{0,50}(?:society|association|cooperative|co-operative|union|organization)|belongs to.*society|co-operative society)\b", "membership_status"),
        (r"\b(accredited|recognized institution|recognised institution)\b", "institution_accredited"),
        (r"\b(admission|admitted|unconditional offer)\b", "has_course_admission_offer"),
        (r"\b(commut\w+.*long distance|long distance.*commut\w+)\b", "long_distance_commute"),
        (r"\b(primary source of (?:family )?income)\b", "primary_family_income_source"),
        (r"\b(cultivat\w+|tenant farmer|lease[sd]? agricultural land)\b", "land_cultivation_status"),
        (r"\b(\d+\s+years? of experience|experience of \d+ years?)\b", "professional_experience_years"),
    ]
    mappings=[]
    for pattern, key in patterns:
        if re.search(pattern, s, re.I):
            if key and key in existing:
                candidate={"attribute_key": key, "status": "mapped_existing", "match": re.search(pattern,s,re.I).group(0)}
            if key:
                if not (key in existing):
                    candidate={"attribute_key": key, "status": "mapped_existing_standard_key", "match": re.search(pattern,s,re.I).group(0)}
            else:
                # For certificates, retain the credential type instead of merging
                # every certificate into one generic attribute.
                m = re.search(r"(?:valid|recognized|recognised|certificate|certified)?\s*([a-z][a-z0-9 -]{1,60} certificate)", s, re.I)
                if m:
                    candidate=_proposal("certificate_holding", m.group(1))
                    equivalent={"x_income_certificate":"has_income_certificate","x_caste_certificate":"has_caste_certificate"}.get(candidate.get("attribute_key"))
                    if equivalent in existing:
                        candidate={"attribute_key":equivalent,"status":"mapped_existing","match":m.group(1)}
                else:
                    continue
            if not any(x.get("attribute_key")==candidate.get("attribute_key") for x in mappings):
                mappings.append(candidate)
    if not mappings:
        return {"attribute_key": None, "status": "unmapped_needs_review", "match": None, "additional_attributes": []}
    primary=mappings[0]
    primary["additional_attributes"]=mappings[1:]
    return primary

def _proposal(key, phrase):
    normalized = re.sub(r"[^a-z0-9]+", "_", str(phrase).lower()).strip("_")
    if "iti" in normalized:
        key = "iti_certificate" if "certificate" in normalized else "iti_qualification"
    elif "vocational" in normalized and "certificate" in normalized:
        key = "vocational_certificate"
    elif "caste" in normalized:
        key = "caste_certificate"
    elif "income" in normalized:
        key = "income_certificate"
    return {"attribute_key": "x_" + key, "status": "proposed_pending_review", "match": phrase}

def propose_from_condition(text: str, mapped: dict):
    key = mapped.get("attribute_key")
    if mapped.get("status", "").startswith("proposed"):
        return key, key[2:].replace("_", " ").title(), CUSTOM.get(key[2:], ("", "", "text", "other"))[1]
    if key:
        return key, None, None
    s = text.lower()
    for pattern, canonical in [
        (r"\b(artisan|craftsperson|traditional trade|trade concerned)\b", "traditional_trade_engagement"),
        (r"\b(first postgraduate|first pg|already acquired.*postgraduate)\b", "first_postgraduate_degree"),
        (r"\b(full[- ]time|regular mode|distance mode)\b", "full_time_enrolment"),
        (r"\b(government employee.*family|family.*government employee)\b", "family_member_government_employee"),
        (r"\b(siblings?|children of the same parents|family.*already.*benefit)\b", "family_benefit_count"),
        (r"\b(unconditional offer|admitted to.*course)\b", "has_course_admission_offer"),
        (r"\b(accredited|recognized institution|recognised institution)\b", "institution_accredited"),
        (r"\b(primary source of.*income)\b", "primary_family_income_source"),
        (r"\b(long distance.*commut|commut.*long distance)\b", "long_distance_commute"),
        (r"\b(tenant farmer|lease[sd]? agricultural land)\b", "registered_tenant_farmer"),
        (r"\b(owns?|ownership of).{0,25}\b(land|property|house)\b", "land_cultivation_status"),
        (r"\b(member of|membership in).{0,50}\b(society|association|cooperative|union)\b", "membership_status"),
        (r"\b(previously|already|earlier).{0,40}\b(scheme|benefit|loan|scholarship)\b", "previous_benefit_received"),
    ]:
        if re.search(pattern, s, re.I):
            canonical_key = "x_" + canonical
            label, desc, dtype, category = CUSTOM[canonical]
            return canonical_key, label, desc
    return None, None, None\n