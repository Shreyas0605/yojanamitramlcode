"""Ground truth for the 10 REAL schemes (texts are copied programmatically from the
`scheme` table, opened read-only, HTML tags stripped and whitespace collapsed)."""
from gtlib import cond, aw, ALL, ANY, real_scheme

MINORITY6 = ["muslim", "christian", "sikh", "buddhist", "jain", "parsi"]


def _base(code, sid, beneficiary, phenomena):
    r = real_scheme(sid)
    s = {"scheme_code": code, "name": r["name"], "category": r["category"]}
    for k in ("description", "eligibility", "exclusions", "benefits", "documents_required",
              "application_process", "target_audience"):
        s[k] = r[k]
    s.update({"beneficiary_type": beneficiary, "source": "real", "source_scheme_id": sid,
              "phenomena": phenomena})
    return s


def xt01():
    s = _base("XT01", 2109, "individual",
              ["geographic", "geo_single_state", "negation_numeric", "condition_in_benefits",
               "subject_not_applicant", "unit_conversion", "decoys"])
    s["ground_truth"] = [
        cond(1, "eligibility", "permanent resident of Assam", "A", "state", "eq", "assam",
             intent="State of residence is Assam (permanent resident)", qualifiers=["permanent resident"],
             tv={"pass": "assam", "fail": "west_bengal"},
             alt=[{"expected_attribute": "is_domicile_of_state", "expected_operator": "is_true", "expected_value": True,
                   "note": "acceptable only together with state = assam"}]),
        cond(2, "eligibility", "belong to Tea Tribes and Adivasi community", "B", None, "is_true", True,
             intent="Belongs to the Tea Tribes / Adivasi community",
             meaning="belongs to the Tea Tribes or Adivasi community of Assam",
             notes="Tea Tribes/Adivasi are not a Scheduled Tribe in Assam: social_category = st or is_tribal = true is WRONG."),
        cond(3, "eligibility", "between 20 to 35 years of age, as on 1st January of the year of application", "G",
             "age", "between", [20, 35], intent="Age 20-35 (as on 1 January of application year)",
             qualifiers=["age reckoned as on 1st January of the year of application"],
             tv={"pass": 27, "fail": 36}),
        cond(4, "eligibility", "must be a self-employed youth", "A", "is_self_employed", "is_true", True,
             intent="Applicant is self-employed",
             alt=[{"expected_attribute": "occupation", "expected_operator": "eq", "expected_value": "self_employed"},
                  {"expected_attribute": "employment_status", "expected_operator": "eq", "expected_value": "self_employed"}],
             notes="'youth' is already captured by the 20-35 age band."),
        cond(5, "eligibility", "less than 10 bighas of land in the name of his family", "G", None, "lt", 10,
             intent="Family land holding below 10 bighas", subject="household",
             meaning="total land (in bighas) held in the name of the applicant's family",
             qualifiers=["unit: bigha (Assam)", "land held by the family, not only the applicant", "strictly less than"],
             tv={"pass": 6, "fail": 10},
             alt=[{"expected_attribute": "land_size_acres", "expected_operator": "lt", "expected_value": 3.31,
                   "note": "Assam bigha = 14,400 sq ft = 0.3306 acre; acceptable only if the family scope is preserved"}],
             notes="Strict 'less than': exactly 10 bighas fails."),
        cond(6, "exclusions",
             "must not be members of any Government/Semi Government authorities/boards, Panchayati Raj Institution members, Selection Committee members, or Permanent salaried staff of Tea Garden",
             "E", None, "is_false", False, rel="NOT",
             intent="Not a member of a Govt/semi-Govt board, PRI, selection committee, or permanent tea-garden staff",
             meaning="is a member of any Government/semi-Government authority or board, a Panchayati Raj Institution member, a Selection Committee member, or permanent salaried staff of a tea garden",
             notes="One composite exclusion; splitting into four negative facts is also correct. is_government_employee alone is NOT equivalent."),
        cond(7, "exclusions", "must not have availed such benefit during the last three years", "E", None, "is_false", False,
             rel="NOT", intent="Has not availed this benefit in the last 3 years",
             meaning="has availed assistance under this scheme during the last three years",
             qualifiers=["look-back: last 3 years"],
             notes="The same sentence is repeated in benefits ('Conditions'); it must be extracted once (dedupe)."),
        cond(8, "benefits", "Only one applicant per family shall be selected for financial assistance", "E", None,
             "is_false", False, rel="NOT", polarity="negative", subject="household",
             intent="No other family member already selected under this scheme",
             meaning="another member of the applicant's family has already been selected for assistance under this scheme",
             notes="Genuine household-level condition that appears ONLY in the benefits section."),
        cond(9, "eligibility", "Candidates who have successfully completed at least 3 months skills training in the trade shall be given preference",
             "G", None, "gte", 3, mandatory=False, intent="(Preference) completed >= 3 months skills training in the trade",
             meaning="months of skills training completed in the chosen trade", tv={"pass": 4, "fail": 1},
             notes="Preference only - must NOT be treated as a mandatory condition."),
        cond(10, "eligibility", "Physically Handicapped candidates may also apply and shall be given due weight-age", "A",
             "is_disabled", "is_true", True, mandatory=False, intent="(Weightage) person with disability",
             notes="Weightage only - not a requirement."),
    ]
    s["logic"] = ALL(1, 2, 3, 4, 5, 6, 7, 8)
    s["logic_omitted"] = [9, 10]
    s["decoys"] = [
        {"section": "application_process", "text": "photo maximum 50 KB", "why": "upload file-size rule, not eligibility"},
    ]
    return s


def xt02():
    s = _base("XT02", 97, "individual",
              ["condition_in_application_process", "long_text", "subject_not_applicant", "subjective_procedural",
               "negation_numeric", "nested_logic", "decoys"])
    s["ground_truth"] = [
        cond(1, "description", "applications are invited from Indian female scientists", "A", "gender", "eq", "female",
             intent="Applicant is a woman", tv={"pass": "female", "fail": "male"}),
        cond(2, "description", "applications are invited from Indian female scientists", "A", "is_citizen", "is_true", True,
             intent="Applicant is an Indian citizen"),
        cond(3, "eligibility", "Candidates in regular or permanent employment are not eligible to apply for BioCARe", "E",
             None, "is_false", False, rel="NOT", intent="Not in regular/permanent employment",
             meaning="is currently in regular or permanent employment",
             notes="Temporary research/academic positions are allowed (must be left if selected), so employment_status = unemployed is WRONG (too strict)."),
        cond(4, "eligibility", "Candidates who have already received any extramural funding as Principal Investigator for research from any Govt. Funding Agency/Government-supported funding agency is not eligible",
             "E", None, "is_false", False, rel="NOT", intent="Never received extramural research funding as PI",
             meaning="has previously received extramural research funding as Principal Investigator from a Government or Government-supported funding agency"),
        cond(5, "eligibility", "should be upto/below 55 years, as of the last date of the submission of the application", "G",
             "age", "lte", 55, intent="Age up to 55 (as of last date of submission)",
             qualifiers=["age as of the last date of submission of the application"], tv={"pass": 50, "fail": 56},
             alt=[{"expected_attribute": "age", "expected_operator": "lt", "expected_value": 55,
                   "note": "'upto/below' is ambiguous at exactly 55; lte is the primary reading (age limit 55)"}]),
        cond(6, "eligibility", "Category-I: Women Scientists who have completed a Ph.D. in any discipline of Life Sciences or allied areas/interdisciplinary sciences/MD/MDS/ M.V.Sc.",
             "D", None, "is_true", True, rel="OR", intent="Completed PhD (Life Sciences/allied) or MD/MDS/MVSc",
             meaning="has completed a Ph.D. in Life Sciences or allied/interdisciplinary sciences, or an MD/MDS/M.V.Sc. degree",
             notes="Reinforced in application_process ('must have been successfully awarded ... before applying'). education_level = doctorate loses the discipline and wrongly excludes MD/MDS/MVSc."),
        cond(7, "eligibility", "Category-II: Women Scientists who have completed M.Tech in Biotechnology or in allied areas/MPharma/ -Degree holders",
             "D", None, "is_true", True, rel="OR", intent="Completed M.Tech (Biotech/allied) or M.Pharm",
             meaning="has completed an M.Tech in Biotechnology or allied areas, or an M.Pharm degree"),
        cond(8, "exclusions", "Candidates who are registered in Ph.D. and receiving any fellowships are not eligible to apply", "E",
             None, "is_false", False, rel="NOT", intent="Not a registered PhD scholar receiving a fellowship",
             meaning="is currently registered for a Ph.D. and receiving a fellowship",
             notes="Also stated as a NOTE in eligibility; extract once."),
        cond(9, "eligibility", "She/he should be a permanent employee at the Host Institute", "B", None, "is_true", True,
             subject="other", intent="Mentor is a permanent employee of the host institute",
             meaning="the applicant's mentor is a permanent employee of the host institute"),
        cond(10, "eligibility", "should not be a spouse or relative of the applicant", "E", None, "is_false", False, rel="NOT",
             subject="other", intent="Mentor is not the applicant's spouse or relative",
             meaning="the applicant's mentor is her spouse or relative"),
        cond(11, "eligibility", "The Mentor must have at least 5 years of service remaining", "G", None, "gte", 5,
             subject="other", intent="Mentor has >= 5 years of service remaining",
             meaning="years of service remaining for the applicant's mentor", tv={"pass": 8, "fail": 3}),
        cond(12, "eligibility", "The Mentor must have at least three ongoing and/or four successfully completed extramural research projects in the last five years",
             "B", None, "is_true", True, subject="other",
             intent="Mentor has >= 3 ongoing and/or >= 4 completed extramural projects (last 5 years)",
             meaning="the mentor has at least three ongoing and/or four completed Government-funded extramural research projects as PI in the last five years"),
        cond(13, "eligibility", "The Mentor must guarantee the applicant access to laboratory space and resources required for the project",
             "F", None, None, None, fallback=True, nature="procedural", subject="other",
             intent="Mentor guarantees lab space, resources and guidance (undertaking)"),
        cond(14, "eligibility", "should be the applicant’s initiative and should not be an extension of the Mentor’s research",
             "F", None, None, None, fallback=True, nature="subjective", subject="other",
             intent="Proposal is the applicant's own initiative, not an extension of the mentor's research"),
        cond(15, "eligibility", "An applicant can submit his application for a research grant from a government-supported/government funded",
             "B", None, "is_true", True, subject="other",
             intent="Host institution is Government-funded/supported or an Indian non-profit",
             meaning="the host institution is Government-funded/Government-supported or an Indian non-profit institution"),
        cond(16, "application_process", "those pursuing a PhD/ MTech/ MPharma/ MVSc/ MD/ MDS/equivalent are not eligible to apply",
             "E", None, "is_false", False, rel="NOT", intent="Not currently pursuing PhD/MTech/MPharm/MVSc/MD/MDS",
             meaning="is currently pursuing a PhD/MTech/MPharm/MVSc/MD/MDS or equivalent degree",
             notes="Condition found only in application_process. The 'MSc degree' part is already implied by C06/C07."),
        cond(17, "application_process", "The applicants holding or had availed any funding under Women specific scheme of DST or any other funding agency are also not eligible to apply",
             "E", None, "is_false", False, rel="NOT", intent="Never held/availed a women-specific scheme grant (DST or other)",
             meaning="holds or has availed funding under a women-specific scheme of DST or any other funding agency",
             notes="Condition found only in application_process."),
        cond(18, "eligibility", "Animal and Marine Biotechnology or allied areas", "B", None, "is_true", True, subject="other",
             intent="Proposal falls within an eligible biotechnology area",
             meaning="the research proposal falls in one of the listed areas: animal & marine, bioengineering & biomaterials, medical, environmental & bioenergy, or plant & agriculture biotechnology (or allied areas)"),
        cond(19, "application_process", "Once the project is technically approved", "F", None, None, None, fallback=True,
             nature="procedural", intent="Project technically approved by the Expert Committee"),
    ]
    s["logic"] = ALL(1, 2, 3, 4, 5, ANY(6, 7), 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19)
    s["decoys"] = [
        {"section": "eligibility", "text": "Women scientists who are working in any temporary positions in research or academics may apply for the scheme",
         "why": "permission/clarification, not a restriction"},
        {"section": "application_process", "text": "The applicants currently availing of any postdoctoral or contractual fellowship have to resign from the same before accepting the project",
         "why": "post-selection obligation; current fellowship holders may apply"},
        {"section": "benefits", "text": "Restricted up to ₹ 60,00,000", "why": "grant amount"},
    ]
    return s


def xt03():
    s = _base("XT03", 1530, "individual",
              ["condition_in_benefits", "conditional_exception", "subject_not_applicant", "geographic",
               "geo_single_state", "long_text", "nested_logic", "decoys"])
    s["ground_truth"] = [
        cond(1, "eligibility", "must be a girl student domiciled in Assam", "A", "gender", "eq", "female",
             intent="Applicant is a girl", tv={"pass": "female", "fail": "male"}),
        cond(2, "eligibility", "must be a girl student domiciled in Assam", "A", "state", "eq", "assam",
             intent="Domiciled in Assam", qualifiers=["domicile"], tv={"pass": "assam", "fail": "meghalaya"},
             notes="'irrespective of economic status' means there is NO income condition; adding one is a false positive."),
        cond(3, "eligibility", "must be enrolled in government and venture educational institutions", "B", None, "is_true", True,
             intent="Enrolled in a Government or venture (non-private) institution",
             meaning="is enrolled in a Government or venture (community-run, non-private) educational institution",
             qualifiers=["private institutions excluded"],
             alt=[{"expected_attribute": "institution_type", "expected_operator": "in", "expected_value": ["government", "private_aided"],
                   "note": "approximation; 'venture' institutions have no exact vocabulary option"}]),
        cond(4, "eligibility", "for Higher Secondary, Graduation (Bachelor of Arts/Bachelor of Science/Bachelor of Commerce), or Post-Graduation (Master of Arts/Master of Science/Master of Commerce/Bachelor of Education) courses",
             "D", None, "is_true", True, intent="Currently enrolled in HS, BA/BSc/BCom, or MA/MSc/MCom/B.Ed",
             meaning="is currently enrolled in Higher Secondary (Class 11-12), BA/BSc/BCom, or MA/MSc/MCom/B.Ed",
             notes="Course list is an OR inside one condition."),
        cond(5, "eligibility", "must be a regular student (no correspondence or part-time students)", "B", None, "is_true", True,
             intent="Regular (not correspondence/part-time) student",
             meaning="is a regular full-time student (not correspondence/distance or part-time)"),
        cond(6, "eligibility", "must be unmarried except for those enrolled in Post-Graduation and Bachelor of Education categories",
             "D", "marital_status", "eq", "never_married", rel="EXCEPTION", intent="Unmarried (unless in PG/B.Ed)",
             tv={"pass": "never_married", "fail": "married"},
             notes="Repeated in exclusions; extract once."),
        cond(7, "eligibility", "except for those enrolled in Post-Graduation and Bachelor of Education categories", "D", None,
             "is_true", True, rel="EXCEPTION", intent="Enrolled in a PG or B.Ed course (exempt from unmarried rule)",
             meaning="is enrolled in a Post-Graduation or B.Ed course"),
        cond(8, "eligibility", "must maintain institutional discipline and adhere to all rules and regulations", "F", None, None,
             None, fallback=True, nature="procedural", intent="Maintains institutional discipline (ongoing obligation)"),
        cond(9, "eligibility", "maintain 75% attendance for existing beneficiaries", "G", None, "gte", 75,
             intent="Previous-year attendance >= 75% (existing beneficiaries only)",
             meaning="attendance percentage in the previous academic year (for existing beneficiaries renewing)",
             qualifiers=["applies only to existing beneficiaries"], tv={"pass": 80, "fail": 70}),
        cond(10, "eligibility", "for existing beneficiaries", "D", None, "is_true", True, rel="CONDITIONAL",
             intent="Is a first-time applicant (not an existing beneficiary)",
             meaning="is a first-time applicant, i.e. not an existing beneficiary renewing the grant",
             notes="Encodes the trigger of the attendance rule: first-time applicants are exempt."),
        cond(11, "exclusions", "In-service girls, admitted to B.Ed. course on deputation, will not be eligible", "E", None,
             "is_false", False, rel="NOT", intent="Not an in-service employee on deputation to B.Ed",
             meaning="is an in-service employee admitted to the B.Ed. course on deputation"),
        cond(12, "exclusions", "Daughters of Ministers/MPs and MLAs are not eligible", "E", None, "is_false", False, rel="NOT",
             subject="parent", intent="Parent is not a Minister/MP/MLA",
             meaning="a parent of the applicant is a Minister, Member of Parliament or MLA"),
        cond(13, "benefits", "Students receiving scooter under Banikanta Kakati Award (Pragyan Bharati Scheme) are not eligible unless they opt out of scooter benefit",
             "E", None, "is_false", False, rel="NOT", intent="Not receiving the Banikanta Kakati Award scooter (or has opted out)",
             meaning="is receiving a scooter under the Banikanta Kakati Award (Pragyan Bharati Scheme) and has not opted out of it",
             notes="Genuine exclusion that appears ONLY in the benefits section."),
    ]
    s["logic"] = ALL(1, 2, 3, 4, 5, ANY(6, 7), 8, ANY(10, 9), 11, 12, 13)
    s["decoys"] = [
        {"section": "eligibility", "text": "irrespective of economic status", "why": "explicitly no income test"},
        {"section": "benefits", "text": "Students must not drop out of courses during benefit period", "why": "continuation condition after award"},
        {"section": "benefits", "text": "₹1,000 per month for maximum 10 months", "why": "benefit amount"},
    ]
    return s


def xt04():
    s = _base("XT04", 721, "organisation",
              ["organisation_only", "long_text", "document_qualifiers", "subjective_procedural",
               "conditional_exception", "condition_in_application_process", "decoys"])
    s["ground_truth"] = [
        cond(1, "eligibility", "The applicant organization should be a registered voluntary organization (VO) /non-governmental organization (NGO)",
             "A", "applies_as_organisation", "is_true", True, intent="Applicant is an organisation (registered VO/NGO)",
             notes="Individuals cannot apply."),
        cond(2, "eligibility", "engaged in the conduct and promotion of social welfare of STs", "B", None, "is_true", True,
             intent="Organisation works for the welfare of Scheduled Tribes",
             meaning="the organisation is engaged in the conduct and promotion of social welfare of Scheduled Tribes"),
        cond(3, "eligibility", "should be registered under the Societies Registration Act, 1860/State Society Registration/Public Trust", "C",
             None, "is_true", True, intent="Registered under the Societies Act / State society law / public trust / other statute",
             meaning="the organisation is registered under the Societies Registration Act 1860, a State society registration law, as a public trust, or under any other statute"),
        cond(4, "eligibility", "must register with the NGO-Darpan portal of NITI Aayog", "C", None, "is_true", True,
             intent="Registered on NITI Aayog's NGO-Darpan portal",
             meaning="the organisation is registered on the NGO-Darpan portal of NITI Aayog",
             notes="Repeated as Step 02 of application_process; extract once."),
        cond(5, "eligibility", "should have experience of at least three years in running activities similar in the size and objectives of the project",
             "G", None, "gte", 3, intent="Organisation has >= 3 years' experience in similar activities",
             meaning="years of experience of the organisation in running activities similar in size and objectives to the proposed project",
             tv={"pass": 5, "fail": 2}),
        cond(6, "eligibility", "would itself implement the projects without passing the grants to any different entity", "F", None, None,
             None, fallback=True, nature="procedural", intent="Organisation will implement the project itself (undertaking)"),
        cond(7, "eligibility", "will agree to comply with the terms and conditions and sign a MoU with the Ministry", "F", None, None,
             None, fallback=True, nature="procedural", intent="Agrees to terms and signs MoU with the Ministry"),
        cond(8, "eligibility", "will open an Aadhaar-linked bank account in its name under the joint operation of the President and Secretary or their authorized signatories, in an authorized scheduled bank",
             "C", None, "is_true", True, intent="Aadhaar-linked bank account in the organisation's name, jointly operated, scheduled bank",
             meaning="the organisation has (or will open) an Aadhaar-linked bank account in its own name, jointly operated by its President and Secretary, in a scheduled bank",
             qualifiers=["linked with Aadhaar", "in the organisation's own name", "joint operation by President and Secretary", "scheduled bank"],
             notes="has_bank_account is WRONG (loses linkage, ownership and operation qualifiers)."),
        cond(9, "eligibility", "should have PAN and TAN Numbers in its name", "C", None, "is_true", True,
             intent="Organisation has PAN and TAN in its own name",
             meaning="the organisation holds both a PAN and a TAN in its own name",
             alt=[{"expected_attribute": "has_pan_card", "expected_operator": "is_true", "expected_value": True,
                   "note": "covers PAN only; TAN must also be captured"}]),
        cond(10, "eligibility", "should have filed Income Tax Returns (ITR) for at least the last three years", "G", None, "gte", 3,
             intent="Filed ITR for at least the last 3 years",
             meaning="number of most recent consecutive years for which the organisation has filed Income Tax Returns",
             tv={"pass": 4, "fail": 2}),
        cond(11, "eligibility", "needs to be registered under section 12A of the Income Tax Act", "C", None, "is_true", True,
             intent="Registered under section 12A of the Income Tax Act",
             meaning="the organisation is registered under section 12A of the Income Tax Act"),
        cond(12, "eligibility", "should not be facing bankruptcy nor facing inquiries or investigations for economic offences", "E", None,
             "is_false", False, rel="NOT", intent="Not facing bankruptcy or economic-offence investigations",
             meaning="the organisation is facing bankruptcy or inquiries/investigations for economic offences by CBI/ED/CBIC or any Union/State agency",
             notes="Splitting into two negative facts (bankruptcy; investigations) is also correct."),
        cond(13, "eligibility", "should have the sound financial capacity to partially co-finance the project", "F", None, None, None,
             fallback=True, nature="subjective", intent="Sound financial capacity to partially co-finance the project"),
        cond(14, "eligibility", "shall submit details of its trustees, promoters, beneficial owners, and Management Committee along with PAN and Aadhaar number",
             "C", None, None, None, fallback=True, nature="procedural",
             intent="Submits trustee/promoter/beneficial-owner/committee details with PAN and Aadhaar"),
        cond(15, "eligibility", "should not have been blacklisted by NITI Aayog/Union/State Ministries or Government organisations", "E",
             None, "is_false", False, rel="NOT", intent="Not blacklisted by NITI Aayog or any Government body",
             meaning="the organisation has been blacklisted by NITI Aayog, a Union/State Ministry or a Government organisation"),
        cond(16, "eligibility", "A minimum of at least 75 beneficiaries shall be the requirement for the commencement of the project",
             "G", None, "gte", 75, rel="OR", intent="Project covers >= 75 beneficiaries",
             meaning="number of beneficiaries the proposed project will cover", tv={"pass": 90, "fail": 50}),
        cond(17, "eligibility", "a project with a minimum of 25 ST students may be considered by the Ministry with the approval of Minister",
             "D", None, "gte", 25, rel="EXCEPTION", nature="procedural",
             intent="(Exception) educational project with >= 25 ST students, with State justification and Minister's approval",
             meaning="number of ST students covered by the proposed educational project (exceptional case)",
             qualifiers=["educational projects only", "justification by the State Tribal Welfare Department", "approval of the Minister of Tribal Affairs"],
             tv={"pass": 30, "fail": 20},
             notes="Discretionary exception to C16; numeric part is objective, the approval is discretionary."),
        cond(18, "application_process", "recommended by the State Level Committee", "F", None, None, None, fallback=True,
             nature="procedural", intent="Project recommended by the State Level Committee (SCSVE)",
             notes="Procedural selection condition found only in application_process."),
    ]
    s["logic"] = ALL(1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, ANY(16, 17), 18)
    s["decoys"] = [
        {"section": "benefits", "text": "Priority will be given to programmes/projects that benefit Particularly Vulnerable Tribal Groups (PVTGs)",
         "why": "priority, not mandatory"},
        {"section": "benefits", "text": "hospitals/dispensaries with 10 or more beds", "why": "project category description"},
        {"section": "application_process", "text": "opened for 90 days from 15th July to 30th September", "why": "application window"},
    ]
    return s


def xt05():
    s = _base("XT05", 3078, "individual",
              ["long_text", "lookalike_facts", "negation_numeric", "document_qualifiers", "subject_not_applicant",
               "geographic", "geo_single_state", "geo_district", "decoys"])
    s["ground_truth"] = [
        cond(1, "eligibility", "The beneficiary should be a resident of Odisha", "A", "state", "eq", "odisha",
             intent="Resident of Odisha", tv={"pass": "odisha", "fail": "andhra_pradesh"}),
        cond(2, "eligibility", "must possess identity and residential proof including an Aadhaar Card", "C", "has_aadhaar",
             "is_true", True, intent="Has Aadhaar card (identity and residence proof)"),
        cond(3, "eligibility", "should have a Bank Account in his/her name in the State of Odisha", "C", None, "is_true", True,
             intent="Bank account in own name with a branch in Odisha",
             meaning="has a bank account in his/her own name held at a bank branch in Odisha",
             qualifiers=["in applicant's own name", "branch located in Odisha"],
             alt=[{"expected_attribute": "has_bank_account", "expected_operator": "is_true", "expected_value": True,
                   "note": "loses both qualifiers; partial credit only"}]),
        cond(4, "eligibility", "should have QR Coded Aadhaar Card", "C", None, "is_true", True, intent="Has a QR-coded Aadhaar card",
             meaning="holds a QR-coded Aadhaar card", qualifiers=["QR-coded"],
             notes="has_aadhaar alone loses the QR-coded qualifier."),
        cond(5, "eligibility", "should not have received any financial assistance from Government /any Agency towards the purchase of any new boat/engine in the last 5 Years",
             "E", None, "is_false", False, rel="NOT", intent="No Govt assistance for boat/engine since 1 April 2018 (5 years)",
             meaning="has received Government/agency financial assistance for a new boat or engine in the last 5 years (on or after 1 April 2018)",
             qualifiers=["look-back: 5 years / after 1st April 2018", "boat or engine"]),
        cond(6, "eligibility", "net in the last 3 Years (the beneficiary should not have availed subsidy after 1st April 2020)", "E", None,
             "is_false", False, rel="NOT", intent="No Govt assistance for fishing net since 1 April 2020 (3 years)",
             meaning="has received Government/agency financial assistance for a fishing net in the last 3 years (on or after 1 April 2020)",
             qualifiers=["look-back: 3 years / after 1st April 2020", "fishing net"],
             notes="Different look-back period from C05; must not be merged into a single 5-year rule."),
        cond(7, "eligibility", "A family will not be eligible for subsidy under the same scheme if any of its members have received a subsidy during the last three years",
             "E", None, "is_false", False, rel="NOT", subject="household",
             intent="No family member received a subsidy under this scheme in the last 3 years",
             meaning="a member of the applicant's family has received a subsidy under this scheme during the last three years"),
        cond(8, "description", "enhance incomes and livelihoods of the marine fishers", "B", None, "is_true", True,
             intent="Applicant is a marine (sea) fisher", meaning="is a marine (sea) fisher",
             qualifiers=["marine, not inland"],
             alt=[{"expected_attribute": "is_fisherman", "expected_operator": "is_true", "expected_value": True,
                   "note": "loses the marine qualifier; partial credit"}],
             notes="Target group stated only in the description."),
        cond(9, "description", "for marine fishing in the coastal districts of Odisha", "B", None, "is_true", True,
             intent="Resides in a coastal district of Odisha", meaning="resides in one of the coastal districts of Odisha",
             qualifiers=["coastal districts only"],
             notes="Area of operation stated only in the description; districts are not enumerated."),
    ]
    s["logic"] = ALL(1, 2, 3, 4, 5, 6, 7, 8, 9)
    s["decoys"] = [
        {"section": "benefits", "text": "Women/SC/ST/PWD/Transgender (60%)", "why": "subsidy rate by category, not eligibility"},
        {"section": "benefits", "text": "indicating 40% or more disability", "why": "proof for the higher subsidy tier only"},
        {"section": "benefits", "text": "Financial Assistance shall be limited to 1(one) unit (boat with engine and net) per individual beneficiary",
         "why": "benefit cap"},
        {"section": "application_process", "text": "type of marine Engine (05 HP -100 HP)", "why": "equipment specification"},
    ]
    return s


def xt06():
    s = _base("XT06", 1565, "individual",
              ["geographic", "geo_state_in_description_only", "nested_logic", "decoys"])
    s["ground_truth"] = [
        cond(1, "description", "introduced by the State Minority Welfare Department, Government of Kerala", "A", "state", "eq", "kerala",
             intent="Resident of Kerala", tv={"pass": "kerala", "fail": "tamil_nadu"},
             notes="Kerala appears only in the description (State scheme implemented by KSMDFC)."),
        cond(2, "eligibility", "must belong to a minority community (Muslim, Christian, Buddhist, Sikh, Parsi, Jain)", "A", "religion",
             "in", MINORITY6, intent="Religion is one of the six notified minorities",
             tv={"pass": "christian", "fail": "hindu"},
             alt=[{"expected_attribute": "is_minority", "expected_operator": "is_true", "expected_value": True,
                   "note": "equivalent: the list equals the six notified minority religions"}]),
        cond(3, "eligibility", "should be a widow, divorced woman, or abandoned woman", "A", "gender", "eq", "female",
             intent="Applicant is a woman", tv={"pass": "female", "fail": "male"}),
        cond(4, "eligibility", "should be a widow, divorced woman, or abandoned woman", "D", "marital_status", "in",
             ["widowed", "divorced", "abandoned"], rel="OR", intent="Widow, divorced or abandoned",
             tv={"pass": "abandoned", "fail": "married"},
             notes="'separated' is NOT listed."),
        cond(5, "eligibility", "age should be between 20 and 60 years", "A", "age", "between", [20, 60],
             intent="Age 20-60", tv={"pass": 45, "fail": 61}),
        cond(6, "eligibility", "annual income should not exceed ₹2,50,000", "A", "annual_family_income", "lte", 250000,
             intent="Annual family income <= 250000", tv={"pass": 240000, "fail": 260000}),
        cond(7, "eligibility", "Priority will be given to mothers of children below 18 years of age", "B", None, "is_true", True,
             mandatory=False, intent="(Priority) mother of a child below 18",
             meaning="is the mother of at least one child below 18 years of age", notes="Priority only."),
        cond(8, "eligibility", "Priority will be given to widows from families identified through the extreme poverty identification survey",
             "B", None, "is_true", True, mandatory=False, subject="household",
             intent="(Priority) family identified in the extreme poverty survey",
             meaning="the applicant's family is identified in the extreme poverty identification survey", notes="Priority only."),
    ]
    s["logic"] = ALL(1, 2, 3, 4, 5, 6)
    s["logic_omitted"] = [7, 8]
    s["decoys"] = [
        {"section": "exclusions", "text": "Residential land less than 4 cents will not be accepted as collateral",
         "why": "collateral rule for the property-guarantee option only, not applicant eligibility"},
        {"section": "benefits", "text": "Maximum loan amount of ₹5,00,000", "why": "loan amount"},
    ]
    return s


def xt07():
    s = _base("XT07", 212, "family",
              ["subject_not_applicant", "condition_in_application_process", "conditional_exception", "geographic",
               "geo_single_state", "decoys"])
    s["ground_truth"] = [
        cond(1, "eligibility", "should be a permanent resident of Kerala", "A", "state", "eq", "kerala",
             intent="Permanent resident of Kerala", qualifiers=["permanent resident"],
             tv={"pass": "kerala", "fail": "karnataka"}),
        cond(2, "eligibility", "The differently abled parents for the marriage of their daughters should be eligible", "A",
             "is_disabled", "is_true", True, intent="Applicant (parent) is a person with disability",
             notes="The applicant is the differently-abled PARENT, not the bride."),
        cond(3, "eligibility", "for the marriage of their daughters", "A", "has_girl_child", "is_true", True,
             intent="Applicant has a daughter (whose marriage is the occasion)"),
        cond(4, "eligibility", "the bride should have completed 18 years of age", "G", None, "gte", 18, subject="child",
             intent="Daughter (bride) is at least 18 at the time of application",
             meaning="age in completed years of the daughter (bride) at the time of applying",
             tv={"pass": 21, "fail": 17},
             notes="Subject is the daughter: mapping to the applicant's own age is WRONG."),
        cond(5, "eligibility", "The combined annual family income should not exceed ₹1,00,000", "A", "annual_family_income", "lte",
             100000, intent="Annual family income <= 100000", tv={"pass": 90000, "fail": 120000}),
        cond(6, "eligibility", "Applications for assistance can be submitted for the marriage of two daughters", "G", None, "lt", 2,
             subject="household", intent="Fewer than 2 daughters already assisted",
             meaning="number of daughters' marriages for which this assistance has already been received",
             tv={"pass": 1, "fail": 2}),
        cond(7, "eligibility", "can be submitted only after 3 years after the initial grant of allowance", "G", None, "gte", 3,
             rel="CONDITIONAL", subject="household", intent="(Second daughter) at least 3 years since the first grant",
             meaning="years elapsed since the first grant under this scheme", tv={"pass": 4, "fail": 2}),
        cond(8, "eligibility", "The financial assistance for a second child's marriage", "D", None, "is_true", True,
             rel="CONDITIONAL", subject="household", intent="No previous grant received under this scheme",
             meaning="the family has not previously received a grant under this scheme",
             notes="Trigger for C07: the 3-year gap applies only to a second application."),
        cond(9, "application_process", "The application should be submitted at least one month before the date fixed for the marriage",
             "F", None, None, None, fallback=True, nature="procedural",
             intent="Application submitted at least one month before the marriage date",
             qualifiers=["for Muslim brides the date after the Nikah ceremony is used"],
             notes="Timing condition found only in application_process; not a reusable profile fact."),
    ]
    s["logic"] = ALL(1, 2, 3, 4, 5, 6, ANY(8, 7), 9)
    s["decoys"] = [
        {"section": "eligibility", "text": "the annual income of the family should be calculated taking into account the compensation received from the ex-husband",
         "why": "edge-case rule for a remarriage, not a general condition"},
        {"section": "benefits", "text": "A one-time assistance of ₹30,000/-", "why": "benefit amount"},
    ]
    return s


def xt08():
    s = _base("XT08", 2529, "individual",
              ["condition_in_application_process", "document_qualifiers", "subject_not_applicant", "long_text",
               "conditional_exception", "decoys"])
    s["ground_truth"] = [
        cond(1, "eligibility", "should be registered under Haryana Building and Other Construction Workers Welfare Board (HBOCWWB)", "A",
             "is_bocw_registered", "is_true", True, intent="Registered with the Haryana BOCW Welfare Board",
             qualifiers=["board: Haryana BOCW Welfare Board"],
             notes="is_construction_worker alone is not sufficient: registration is required."),
        cond(2, "eligibility", "should have a minimum of one-year regular membership", "G", None, "gte", 1,
             intent="At least 1 year of regular membership of the Board",
             meaning="years of continuous (regular) membership with the Haryana BOCW Welfare Board", tv={"pass": 2, "fail": 0}),
        cond(3, "eligibility", "should have the attested marriage card of his/her son/daughter", "C", None, "is_true", True,
             intent="Has the son's/daughter's marriage card attested by a listed authority",
             meaning="has the marriage card of the son/daughter attested by one of the authorities listed in Note 04",
             qualifiers=["attested by a Gazetted Officer, ALC, Labour Inspector, Gram Panchayat Secretary, BDPO, Tehsildar, Patwari, Government school head, etc. (Note 04)"]),
        cond(4, "eligibility", "will submit the certificate of marriage in the office of the concerned Assistant Director within a period of six months",
             "F", None, None, None, fallback=True, nature="procedural",
             intent="Undertakes to submit the marriage certificate within six months"),
        cond(5, "eligibility", "has not received this assistance from any other Government Department/Board/Corporation", "E", None,
             "is_false", False, rel="NOT", intent="Has not received this assistance from another Government body",
             meaning="has received marriage assistance for this child from any other Government department, board or corporation"),
        cond(6, "eligibility", "The financial assistance shall be payable up to the marriage of two children", "G", None, "lt", 2,
             rel="OR", subject="household", intent="Fewer than 2 children's marriages already assisted",
             meaning="number of the worker's children whose marriages have already been assisted under this scheme",
             tv={"pass": 1, "fail": 2}),
        cond(7, "eligibility", "extendable up to the marriage of three daughters", "D", None, "is_true", True, rel="EXCEPTION",
             subject="child", intent="(Exception) marriage of a daughter with fewer than 3 daughters assisted so far",
             meaning="the present marriage is of a daughter and fewer than three daughters' marriages have been assisted so far",
             notes="The 'two children / three daughters' rule is ambiguous; this OR-encoding is the most literal reading."),
        cond(8, "application_process", "add a work experience of a minimum of 90 days of the preceding year", "G", None, "gte", 90,
             intent="At least 90 days of construction work in the preceding year",
             meaning="days of building/construction work in the preceding year (approved by the officer)",
             tv={"pass": 120, "fail": 60}, notes="Condition found only in application_process."),
        cond(9, "application_process", "If you have a family ID, then only you can move to the next step for registration", "C", None,
             "is_true", True, subject="household", intent="Family has a Haryana Parivar Pehchan Patra (Family ID)",
             meaning="the worker's family holds a Haryana Parivar Pehchan Patra (PPP) Family ID",
             notes="Prerequisite stated only in application_process."),
    ]
    s["logic"] = ALL(1, 2, 3, 4, 5, ANY(6, 7), 8, 9)
    s["decoys"] = [
        {"section": "description", "text": "three days before the marriage", "why": "payment timing"},
        {"section": "benefits", "text": "₹50,000/- for the daughter", "why": "benefit amount"},
    ]
    return s


def xt09():
    s = _base("XT09", 733, "mixed",
              ["lookalike_facts", "nested_logic", "organisation_only", "geographic", "geo_state_in_description_only",
               "negation_numeric", "decoys"])
    s["ground_truth"] = [
        cond(1, "description", "through their Branches/Institutions in the State of Andhra Pradesh", "B", None, "is_true", True,
             subject="other", intent="Loan taken from a bank branch/institution in Andhra Pradesh",
             meaning="the weaving loan was taken from a bank branch or institution located in Andhra Pradesh",
             qualifiers=["state: andhra_pradesh"],
             alt=[{"expected_attribute": "state", "expected_operator": "eq", "expected_value": "andhra_pradesh",
                   "note": "approximation (State scheme); the text ties the State to the lending branch"}]),
        cond(2, "eligibility", "The loans disbursed to Individual Weavers and Weaver Groups for weaving purposes that were outstanding on 31.03.2014",
             "B", None, "is_true", True, intent="Has a weaving loan outstanding on 31.03.2014",
             meaning="has a loan taken for weaving purposes that was outstanding on 31 March 2014",
             qualifiers=["cut-off date: outstanding on 31.03.2014", "purpose: weaving"]),
        cond(3, "eligibility", "Individual Weavers who have directly availed loans for weaving purposes", "D", None, "is_true", True,
             rel="OR", intent="Individual weaver who directly availed a weaving loan",
             meaning="is an individual weaver who directly availed a loan for weaving purposes",
             alt=[{"expected_attribute": "is_weaver", "expected_operator": "is_true", "expected_value": True,
                   "note": "partial: loses the direct-loan qualifier"}]),
        cond(4, "eligibility", "Weaver Groups having availed loans for weaving purposes", "D", None, "is_true", True, rel="OR",
             intent="Weaver group that availed a weaving loan",
             meaning="is a weaver group (or member of one) that availed a loan for weaving purposes"),
        cond(5, "eligibility", "Credit extended to holders of Weaver Credit Cards", "D", None, "is_true", True, rel="OR",
             intent="Holder of a Weaver Credit Card with outstanding credit",
             meaning="holds a Weaver Credit Card with credit outstanding"),
        cond(6, "eligibility", "Weavers having Power Loom Units below 5 HP capacity", "G", None, "lt", 5, rel="OR",
             intent="Powerloom unit below 5 HP", meaning="connected power capacity (HP) of the weaver's powerloom unit",
             tv={"pass": 3, "fail": 5},
             notes="Look-alike: here powerloom weavers ARE eligible (only units below 5 HP); strict 'below'."),
        cond(7, "eligibility", "who are availing of the existing 50% Power subsidy scheme", "B", None, "is_true", True, rel="AND",
             intent="Availing the existing 50% power subsidy", meaning="is availing the existing 50% power subsidy scheme for the powerloom unit"),
        cond(8, "exclusions", "If any member of Weaver Group availed the benefit of debt redemption for the same purpose as a member of Group of DWACRA / MEPMA, SHG, such member shall not be eligible",
             "E", None, "is_false", False, rel="NOT", intent="Has not availed debt redemption for the same purpose via a DWACRA/MEPMA SHG",
             meaning="has already availed debt redemption for the same purpose as a member of a DWACRA/MEPMA SHG",
             notes="Applies to the weaver-group route."),
    ]
    s["logic"] = ALL(1, 2, ANY(3, ALL(4, 8), 5, ALL(6, 7)))
    s["decoys"] = [
        {"section": "eligibility", "text": "shall not exceed the ceiling fixed for individuals",
         "why": "caps the redemption amount (Rs 1 lakh per individual), not an eligibility test"},
        {"section": "benefits", "text": "limited to ₹ 5,00,000 for Weaver Groups", "why": "benefit cap"},
    ]
    return s


def xt10():
    s = _base("XT10", 2045, "individual",
              ["condition_in_benefits", "geographic", "geo_single_state", "decoys", "negation_numeric"])
    s["ground_truth"] = [
        cond(1, "eligibility", "should belong to a notified minority community (Muslim, Christian, Sikh, Buddhist, Jain, or Parsi)", "A",
             "religion", "in", MINORITY6, intent="Belongs to a notified minority religion",
             tv={"pass": "sikh", "fail": "hindu"},
             alt=[{"expected_attribute": "is_minority", "expected_operator": "is_true", "expected_value": True,
                   "note": "equivalent"}]),
        cond(2, "eligibility", "must be a resident of Haryana, irrespective of the place of study", "A", "state", "eq", "haryana",
             intent="Resident of Haryana (study anywhere)", qualifiers=["irrespective of the place of study"],
             tv={"pass": "haryana", "fail": "punjab"}),
        cond(3, "eligibility", "should have secured admission to a professional or technical course in a recognized institution", "B",
             None, "is_true", True, intent="Admitted to a professional/technical course in a recognised institution",
             meaning="has secured admission to a professional or technical course in a recognised institution"),
        cond(4, "eligibility", "should have scored at least 50% marks in the previous qualifying examination", "A", "exam_percentage",
             "gte", 50, intent="At least 50% in the previous qualifying exam", tv={"pass": 62, "fail": 48}),
        cond(5, "eligibility", "The annual family income should not exceed ₹2,50,000/- from all sources", "A", "annual_family_income",
             "lte", 250000, intent="Annual family income <= 250000 (all sources)", qualifiers=["from all sources"],
             tv={"pass": 200000, "fail": 260000},
             notes="Repeated verbatim in benefits ('Conditions Associated with Benefits'); extract once."),
        cond(6, "exclusions", "Applicants receiving any other scholarship or stipend for the same course are ineligible", "E", None,
             "is_false", False, rel="NOT", intent="Not receiving another scholarship/stipend for the same course",
             meaning="is receiving any other scholarship or stipend for the same course"),
    ]
    s["logic"] = ALL(1, 2, 3, 4, 5, 6)
    s["decoys"] = [
        {"section": "eligibility", "text": "30% of scholarships are reserved for girl students", "why": "reservation share, gender not required"},
        {"section": "exclusions", "text": "Scholarship benefits are forfeited if the applicant discontinues the course", "why": "post-award continuation"},
        {"section": "benefits", "text": "For Hostellers: ₹30,000/- per annum", "why": "benefit amount"},
    ]
    return s


def build():
    return [f() for f in (xt01, xt02, xt03, xt04, xt05, xt06, xt07, xt08, xt09, xt10)]
