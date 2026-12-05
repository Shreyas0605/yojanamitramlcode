"""Curated, evidence-scoped semantic repairs for the first-250-scheme scope.

Every repair below was checked against the verbatim source statement, the extracted
requirement, the attribute definition and the executable logic. Repairs are applied by
build_validation.py *before* the logic tree is built, so the regenerated artifacts and the
engine tests are derived from the repaired model rather than edited afterwards.

Nothing in this module writes to the database; attribute definitions are registered by
custom_registry.py. Source statements are never modified.
"""
from __future__ import annotations

# --------------------------------------------------------------------------- #
# New / dedicated attribute definitions (registered by build via NEW_DEFS)
# --------------------------------------------------------------------------- #
REPAIR_ATTR_DEFS = {
    "x_previously_completed_pmkvy_same_job_role": {
        "label": "Previously completed PMKVY certification for the same job role",
        "data_type": "bool",
        "question": "Have you previously completed and received PMKVY certification for the same "
                    "job role / Qualification Pack?",
    },
    "x_registered_on_skill_india_digital": {
        "label": "Registered on the Skill India Digital portal",
        "data_type": "bool",
        "question": "Are you registered on the official Skill India Digital (SID) portal?",
    },
    "x_qualified_nmms_state_exam": {
        "label": "Qualified the State Level NMMS examination",
        "data_type": "bool",
        "question": "Have you successfully qualified the State Level National Means-cum-Merit "
                    "Scholarship (NMMS) examination?",
    },
    "x_studies_in_qualifying_free_residential_school": {
        "label": "Studies in a state-run residential school with free boarding, lodging and education",
        "data_type": "bool",
        "question": "Are you studying in a residential school run by a State Government institution "
                    "where boarding, lodging and education are provided free of cost?",
    },
    "x_enrolled_in_kendriya_or_navodaya_vidyalaya": {
        "label": "Enrolled in a Kendriya Vidyalaya or Jawahar Navodaya Vidyalaya",
        "data_type": "bool",
        "question": "Are you enrolled in a Kendriya Vidyalaya (KV) or Jawahar Navodaya Vidyalaya (JNV)?",
    },
    "x_age_relaxation_5y_applicable": {
        "label": "Eligible for the 5-year age relaxation (SC/ST/OBC/PH or woman)",
        "data_type": "bool",
        "question": "Are you a SC/ST/OBC/PH candidate or a woman, and therefore eligible for the "
                    "5-year upper-age relaxation?",
    },
    "x_deserving_age_relaxation_candidate": {
        "label": "Deserving candidate for the 3-year age relaxation",
        "data_type": "bool",
        "question": "Has your sponsoring Director requested a 3-year age relaxation based on earlier "
                    "work, publications or awards (deserving-candidate relaxation)?",
    },
    "x_proposed_research_continues_phd_work": {
        "label": "Proposed research continues the PhD/MD/MS work",
        "data_type": "bool",
        "question": "Is your proposed post-doctoral research work a continuation of your PhD/MD/MS research?",
    },
    "x_years_since_phd_awarded": {
        "label": "Years since PhD/MD/MS degree was awarded",
        "data_type": "float",
        "unit": "years",
        "question": "How many years have passed since your PhD/MD/MS degree was awarded (or provisional "
                    "degree received)?",
    },
    "x_age_relaxation_5y_scstph": {
        "label": "Eligible for the 5-year age relaxation (SC/ST/PH)",
        "data_type": "bool",
        "question": "Are you an SC/ST candidate or a person with disability (PH), and therefore eligible "
                    "for the 5-year upper-age relaxation?",
    },
    "x_years_postdoc_experience_abroad": {
        "label": "Years of post-doctoral research experience abroad",
        "data_type": "float",
        "unit": "years",
        "question": "How many years of post-doctoral research experience do you have in premier research "
                    "laboratories abroad?",
    },
    "x_holds_phd_md_or_equivalent_degree": {
        "label": "Holds a PhD, MD or equivalent degree",
        "data_type": "bool",
        "question": "Do you possess a PhD, MD or equivalent degree?",
    },
    "x_institution_in_kerala": {
        "label": "Fellowship host institution is in Kerala",
        "data_type": "bool",
        "question": "Will the fellowship be tenable at a reputed institution in Kerala?",
    },
    "x_final_semester_completing_degree_by_exam_date": {
        "label": "Final-semester candidate completing degree by the examination date",
        "data_type": "bool",
        "question": "Are you appearing in the final semester and will you complete your postgraduate "
                    "degree in all respects by the date of the examination?",
    },
    "x_pursuing_phd_at_same_au_as_masters": {
        "label": "Pursuing PhD at the same Agricultural University where the Master's was completed",
        "data_type": "bool",
        "question": "Will you pursue your PhD at the same Agricultural University where you completed "
                    "your Master's degree?",
    },
    "x_qualified_icar_aieea_entrance_exam": {
        "label": "Qualified the ICAR AIEEA entrance examination",
        "data_type": "bool",
        "question": "Have you qualified the ICAR All India Entrance Examination for Admission (AIEEA)?",
    },
    "x_degree_from_recognized_university": {
        "label": "Degree from a recognised university",
        "data_type": "bool",
        "question": "Is your degree from a recognised university in India or abroad?",
    },
    "x_scst_ph_age_relaxation_applicable": {
        "label": "Eligible for the SC/ST/PH age relaxation",
        "data_type": "bool",
        "question": "Are you an SC/ST candidate or a person with disability (PH), and therefore eligible "
                    "for the age relaxation?",
    },
    "x_is_inservice_au_candidate": {
        "label": "In-service Agricultural University candidate",
        "data_type": "bool",
        "question": "Are you an in-service candidate of an Agricultural University (AU)?",
    },
    "x_monthly_total_pay": {
        "label": "Monthly total pay (Basic Pay + Grade Pay)",
        "data_type": "int",
        "unit": "₹ per month",
        "min": 0,
        "question": "What is your monthly total pay (Basic Pay + Grade Pay), in rupees?",
    },
    "x_holds_other_department_fellowship_within_10y": {
        "label": "Held another Department fellowship within the last 10 years",
        "data_type": "bool",
        "question": "Have you held or availed any other fellowship offered by the Department (in another "
                    "category) within the last 10 years?",
    },
    "x_received_same_category_fellowship_before": {
        "label": "Previously received this fellowship in the same category",
        "data_type": "bool",
        "question": "Have you previously been awarded this fellowship in the same category?",
    },
    "x_bocw_membership_active": {
        "label": "Construction-board membership is active",
        "data_type": "bool",
        "question": "Is your membership of the Building & Other Construction Workers welfare board "
                    "currently active?",
    },
    "x_receiving_free_treatment_in_govt_hospital": {
        "label": "Already receiving free treatment in a government hospital",
        "data_type": "bool",
        "question": "Are you already receiving free treatment in a government hospital?",
    },
    "x_in_regular_job_public_or_private": {
        "label": "In a regular job in the public or private sector",
        "data_type": "bool",
        "question": "Are you currently in a regular job in the public or private sector?",
    },
    "x_registered_on_serviceplus_portal": {
        "label": "Registered on the ServicePlus portal",
        "data_type": "bool",
        "question": "Are you registered on the ServicePlus portal (serviceonline.gov.in)?",
    },
    "x_already_applied_internship_this_fy": {
        "label": "Already applied for this internship in the current financial year",
        "data_type": "bool",
        "question": "Have you already applied for this internship once during the current financial year?",
    },
    "x_made_recommendation_pleading": {
        "label": "Made a recommendation/pleading in support of the entry",
        "data_type": "bool",
        "question": "Have you (or anyone on your behalf) conveyed any recommendation or pleading about "
                    "your entry?",
    },
    "x_years_since_degree_completion": {
        "label": "Years since eligible course completion",
        "data_type": "float",
        "unit": "years",
        "question": "How many years ago did you complete your eligible course?",
    },
    "x_undertaken_remarkable_intervention": {
        "label": "Undertook a remarkable intervention with social impact",
        "data_type": "bool",
        "question": "Has your team undertaken a remarkable intervention in the award sub-themes and made "
                    "an impact in society?",
    },
    "x_work_undertaken_in_last_two_years": {
        "label": "Work undertaken in the last two years",
        "data_type": "bool",
        "question": "Has your team's showcased work been undertaken in the last two years from the date "
                    "of the award announcement?",
    },
    "x_team_has_min_two_women_members": {
        "label": "Team has at least two women members",
        "data_type": "bool",
        "question": "Does your team (maximum size 5) include at least two women members?",
    },
    "x_i_am_first_or_second_child_of_worker": {
        "label": "One of the first two children of the worker",
        "data_type": "bool",
        "question": "Are you one of the first two children of the registered worker?",
    },
    "x_months_since_bocw_membership": {
        "label": "Months since BOCW beneficiary membership",
        "data_type": "int",
        "unit": "months",
        "min": 0,
        "question": "For how many months has the worker been a beneficiary member of the BOCW welfare board?",
    },
    "x_member_of_echs": {
        "label": "Member of the Ex-Servicemen Contributory Health Scheme",
        "data_type": "bool",
        "question": "Are you a member of the Ex-Servicemen Contributory Health Scheme (ECHS)?",
    },
    "x_years_service_remaining": {
        "label": "Years of service remaining",
        "data_type": "float",
        "unit": "years",
        "question": "How many years of service remain in your parent organisation as of the award date?",
    },
    "x_has_national_food_security_card": {
        "label": "Holds a National Food Security Scheme card",
        "data_type": "bool",
        "question": "Do you hold a card issued under the National Food Security Scheme?",
    },
    "x_kanyashree_income_relaxation_eligible": {
        "label": "Eligible for the Kanyashree income-limit relaxation",
        "data_type": "bool",
        "question": "Are you specially-abled (40%+ disability), living in a Juvenile Justice Act Home, or "
                    "an orphan (lost both parents) - qualifying for the income relaxation?",
    },
    "x_research_area_within_eligible_areas": {
        "label": "Research area within BioCARe eligible areas",
        "data_type": "bool",
        "question": "Is your proposed research within one of BioCARe's eligible areas (animal/marine, "
                    "bioengineering/biomaterials, medical, environmental/bioenergy, or plant/agriculture "
                    "biotechnology)?",
    },
    "x_is_non_resident_indian": {
        "label": "Non-Resident Indian (NRI)",
        "data_type": "bool",
        "question": "Are you a Non-Resident Indian (NRI)?",
    },
    "x_is_large_scale_commercial_enterprise": {
        "label": "Large-scale commercial enterprise",
        "data_type": "bool",
        "question": "Is the applicant a large-scale commercial enterprise (as opposed to a small or "
                    "household enterprise)?",
    },
    "x_consecutive_years_state_senior_team": {
        "label": "Consecutive years in the state senior team",
        "data_type": "int",
        "unit": "years",
        "min": 0,
        "question": "For how many consecutive years have you been a member of the state senior team?",
    },
    "x_pdf_guide_scientist_c_or_above": {
        "label": "PDF Guide is at least Scientist-C grade",
        "data_type": "bool",
        "question": "Does your PDF Guide hold the minimum designation of Scientist-C grade?",
    },
    "x_lwf_paid_regularly_last_year": {
        "label": "Labour Welfare Fund paid regularly for the last one year",
        "data_type": "bool",
        "question": "Has your organisation/unit paid your Labour Welfare Fund regularly for the last "
                    "one year?",
    },
    "x_years_resident_in_west_bengal": {
        "label": "Years of residence in West Bengal",
        "data_type": "float",
        "unit": "years",
        "min": 0,
        "question": "For how many years have you been a resident of West Bengal?",
    },
}

# --------------------------------------------------------------------------- #
# Requirement-level patches: PATCH[scheme_id][rule_id] = {field: value, ...}
# --------------------------------------------------------------------------- #
PATCH = {
    11: {
        "R5": {"attribute": "x_previously_completed_pmkvy_same_job_role", "operator": "is_true",
               "value": None, "kind": "exclusion", "negate": True,
               "reason": "Previous PMKVY certification for the same job role is a distinct fact from a "
                         "Tagore National Fellowship; the old mapping could never establish the condition.",
               "status": "implemented_and_tested"},
        "R6": {"attribute": "x_registered_on_skill_india_digital", "operator": "is_true", "value": None,
               "reason": "Registration on Skill India Digital is a different portal from Madhukranti; the "
                         "old mapping did not establish the required fact.",
               "status": "implemented_and_tested"},
    },
    18: {
        "R5": {"attribute": "x_qualified_nmms_state_exam", "operator": "is_true", "value": None,
               "reason": "NIKSHAY portal registration does not establish qualification in the NMMS "
                         "examination.",
               "status": "implemented_and_tested"},
        "R7": {"attribute": "x_enrolled_in_kendriya_or_navodaya_vidyalaya", "operator": "is_true",
               "value": None, "kind": "exclusion", "negate": True,
               "reason": "The exclusion applies to KV/JNV students, not to all government-school students; "
                         "the old `institution_type in [government]` negated rule would reject every "
                         "government-school applicant.",
               "status": "implemented_and_tested"},
        "R8": {"attribute": "x_studies_in_qualifying_free_residential_school", "operator": "is_true",
               "value": None, "kind": "exclusion", "negate": True,
               "reason": "Attendance at a free residential school is not a State Animal Husbandry "
                         "Department identity; the old attribute could never establish the exclusion.",
               "status": "implemented_and_tested"},
    },
    92: {
        "R2": {"attribute": "x_monthly_total_pay", "operator": "gte", "value": 18000, "subject": "applicant",
               "reason": "The source threshold is monthly total pay (Basic Pay + Grade Pay), not annual "
                         "personal income; converting to an annual figure changed the measured quantity.",
               "status": "implemented_and_tested"},
        "R3": {"attribute": "x_monthly_total_pay", "operator": "gte", "value": 15000,
               "evidence": "b) Police personnel in the ranks of Inspector/ Sub-Inspector/ Sergeant or "
                           "Assistant Sub-Inspector, Constable, and equivalent ranks of West Bengal Police "
                           "and Kolkata Police whose total pay (Basic Pay + Grade Pay) is \u20b915,000/- "
                           "(Rupees fifteen thousand) or more can apply for \u201cB\u201d category of "
                           "dwelling units having flat area (approximate) 926 sq. ft. per unit.",
               "reason": "B-category threshold is ₹15,000 monthly total pay; was stored as ₹1,80,000 annual "
                         "income with A-category-adjacent evidence.",
               "status": "implemented_and_tested"},
        "R4": {"attribute": "x_monthly_total_pay", "operator": "gte", "value": 8840,
               "evidence": "Police personnel in the ranks of Assistant Sub-Inspector, Constable and "
                           "equivalent ranks of West Bengal Police and Kolkata Police whose total pay "
                           "(Basic Pay + Grade Pay) is ₹ 8,840/- (Rupees eight thousand eight hundred "
                           "forty) or more can apply for \u201cC\u201d category of dwelling units.",
               "reason": "C-category threshold is ₹8,840 monthly total pay; was stored as ₹1,06,080 annual "
                         "income and linked to the A-category statement.",
               "status": "implemented_and_tested"},
    },
    97: {
        "R3": {"evidence": "Candidates in regular or permanent employment are not eligible to apply for "
                           "BioCARe.",
               "reason": "The exclusion statement is part (a) only; part (b) is a separate inclusion "
                         "requirement (R4).",
               "status": "implemented_and_tested"},
        "R4": {"kind": "inclusion", "negate": False,
               "evidence": "Women scientists who are working in any temporary positions in research or "
                           "academics may apply for the scheme but they have to leave their earlier "
                           "assignment if a project is approved for them under BioCARe program.",
               "reason": "Leaving a temporary position if the project is approved is a commitment to "
                         "comply, not an exclusion; polarity kept as inclusion and documented.",
               "status": "implemented_and_tested"},
        "R8": {"evidence": "Category-II: Women Scientists who have completed M.Tech in Biotechnology or "
                           "in allied areas/MPharma/ -Degree holders",
               "reason": "The qualification evidence was conflated with the R9 Ph.D.-fellowship exclusion "
                         "note; the note is now attached to R9 only.",
               "status": "implemented_and_tested"},
    },
    106: {
        "R4": {"attribute": "x_bocw_membership_active", "operator": "is_true", "value": None,
               "reason": "An active board membership is not the same fact as receiving a board pension.",
               "status": "implemented_and_tested"},
    },
    109: {
        "R4": {"attribute": "x_bocw_membership_active", "operator": "is_true", "value": None,
               "reason": "R4 duplicated the registration requirement; the source states that membership "
                         "must be active, a distinct fact.",
               "status": "implemented_and_tested"},
    },
    130: {
        "R11": {"attribute": "x_kanyashree_income_relaxation_eligible", "operator": "is_true",
                "value": None, "kind": "inclusion", "negate": False,
                "reason": "The relaxation is an alternative eligibility pathway to the income limit, not "
                          "an exclusion.",
                "status": "implemented_and_tested"},
    },
    150: {
        "R2_RELAX": None,
        "R4": {"attribute": "x_final_semester_completing_degree_by_exam_date", "operator": "is_true",
               "value": None, "mandatory": True,
               "reason": "The final-semester alternative is a dedicated fact; the old boolean name "
                         "('within six months') did not match the source.",
               "status": "implemented_not_fully_verified"},
        "R5": {"attribute": "x_pursuing_phd_at_same_au_as_masters", "operator": "is_true", "value": None,
               "kind": "exclusion", "negate": True,
               "evidence": "The fellowship would be granted only when the candidate gets eventually "
                           "admitted and pursues a Ph.D. degree in an Agricultural University(AU) other "
                           "than the Agricultural University(AU) from where the candidate has completed "
                           "M.Sc./M.V.Sc./ M.E./M.Tech. degree.",
               "reason": "The exclusion is about the same-AU relationship, not about studying at a "
                         "government-recognised institute.",
               "status": "implemented_and_tested"},
        "R7": {"attribute": "age", "operator": "lte", "value": 35,
               "applies_when": {"attribute": "x_scst_ph_age_relaxation_applicable", "operator": "is_true",
                                "value": None},
               "evidence": "For SC/ST & PH categories, the upper age limit will be relaxed by 5 years.",
               "relaxation": {"base_requirement": "R6", "relaxation_years": 5,
                              "applies_to": "SC/ST/PH", "interaction": "not_additive"},
               "reason": "A relaxation was extracted but never changed the executable age threshold; now "
                         "modelled as a conditional alternative pathway.",
               "status": "implemented_and_tested"},
        "R8": {"attribute": "age", "operator": "lte", "value": 33,
               "applies_when": {"attribute": "social_category", "operator": "in", "value": ["obc"]},
               "evidence": "For OBC the upper age limit will be relaxed by 3 years.",
               "relaxation": {"base_requirement": "R6", "relaxation_years": 3, "applies_to": "OBC",
                              "interaction": "not_additive"},
               "reason": "OBC relaxation recorded against the SC/ST/PH sentence; now corrected to the OBC "
                         "threshold and statement.",
               "status": "implemented_and_tested"},
        "R9": {"attribute": "age", "operator": "lte", "value": 45,
               "applies_when": {"attribute": "x_is_inservice_au_candidate", "operator": "is_true",
                                "value": None},
               "relaxation": {"base_requirement": "R6", "relaxation_years": None,
                              "applies_to": "in-service AU candidates", "interaction": "alternative_limit"},
               "reason": "In-service AU candidates have their own age limit of 45 and must not be forced "
                         "through the general 30-year limit.",
               "status": "implemented_and_tested"},
        "R10": {"attribute": "x_qualified_icar_aieea_entrance_exam", "operator": "is_true", "value": None,
                "reason": "Merit in the All India Competitive Entrance Examination is not a 'valid "
                          "institution ID'.",
                "status": "implemented_and_tested"},
        "R3": {"attribute": "x_degree_from_recognized_university", "operator": "is_true", "value": None,
               "reason": "The fact is a completed degree from a recognised university, not 'studying in' "
                         "one.",
               "status": "implemented_and_tested"},
    },
    181: {
        "R6": {"attribute": "x_years_service_remaining", "operator": "gte", "value": 5,
               "reason": "The requirement is remaining service years, not years of outstanding welfare-fund "
                         "contributions.",
               "status": "implemented_and_tested"},
    },
    185: {
        "R3": {"attribute": "x_years_since_phd_awarded", "operator": "lte", "value": 3,
               "reason": "The source requires the PhD/MD/MS within three years; the old attribute encoded "
                         "'six months'.",
               "status": "implemented_and_tested"},
        "R5": {"attribute": "age", "operator": "lte", "value": 37, "mandatory": True,
               "applies_when": {"attribute": "x_age_relaxation_5y_applicable", "operator": "is_true",
                                "value": None},
               "relaxation": {"base_requirement": "R4", "relaxation_years": 5,
                              "applies_to": "SC/ST/OBC/PH and women", "interaction": "not_additive"},
               "reason": "The 5-year relaxation was marked non-mandatory and omitted from the tree, so "
                         "eligible relaxed candidates were rejected by the base limit.",
               "status": "implemented_and_tested"},
        "R6": {"attribute": "age", "operator": "lte", "value": 35, "mandatory": True,
               "applies_when": {"attribute": "x_deserving_age_relaxation_candidate", "operator": "is_true",
                                "value": None},
               "relaxation": {"base_requirement": "R4", "relaxation_years": 3,
                              "applies_to": "deserving candidates", "interaction": "not_additive"},
               "reason": "The 3-year discretionary relaxation was marked non-mandatory and omitted from "
                         "the tree.",
               "status": "implemented_and_tested"},
        "R7": {"attribute": "x_proposed_research_continues_phd_work", "operator": "is_true", "value": None,
               "reason": "Research-continuation is a dedicated fact, not 'pursuing an eligible course'.",
               "status": "implemented_and_tested"},
    },
    192: {
        # R3/R4/R5 are fund-allocation earmarks, moved out of eligibility (see DROP).
    },
    193: {
        "R1": {"attribute": "education_level", "operator": "gte", "value": "postgraduate",
               "reason": "An equality test on 'postgraduate' wrongly rejects PhD holders; the category "
                         "requires post-graduation or above.",
               "status": "implemented_and_tested"},
        "R4": {"evidence": "Any individual who has completed a PhD shall be eligible to undertake "
                           "research in the post-doctoral category.",
               "reason": "The post-doctoral (PhD) requirement was associated with the junior-category "
                         "postgraduate sentence: the fuzzy sentence locator accepted the shared "
                         "boilerplate before reaching the verbatim PhD sentence. Evidence pinned to the "
                         "post-doctoral statement; the locator now prefers exact matches.",
               "status": "implemented_and_tested"},
        "R5": {"attribute": "x_received_same_category_fellowship_before", "operator": "is_true",
               "value": None,
               "reason": "The lifetime-once rule is category-specific, not generic scheme assistance.",
               "status": "implemented_and_tested"},
        "R6": {"attribute": "x_holds_other_department_fellowship_within_10y", "operator": "is_true",
               "value": None,
               "reason": "The 10-year bar on another Department fellowship is not a 'blacklisting' fact.",
               "status": "implemented_and_tested"},
    },
    195: {
        "R6": {"attribute": "x_receiving_free_treatment_in_govt_hospital", "operator": "is_true",
               "value": None,
               "reason": "Receiving free government-hospital treatment is not registration in a health "
                         "programme.",
               "status": "implemented_and_tested"},
    },
    199: {
        "R3": {"attribute": "annual_family_income", "operator": "lte", "value": 450000,
               "applies_when": {"attribute": "social_category", "operator": "in",
                                "value": ["sc", "st", "obc"]},
               "evidence": "In case the cadet is SC/ST/OBC, the income limit of the cadet\u2019s "
                           "parents/ guardians shall not exceed \u20b9 37,500/- per month (\u20b9 4,50,000 "
                           "per annum).",
               "reason": "The ₹4.5 lakh category limit was linked to the ₹1.8 lakh general statement and "
                         "was not conditioned on SC/ST/OBC.",
               "status": "implemented_and_tested"},
    },
    200: {
        "R1": {"evidence": "Only candidates (Indian nationals) working overseas who are below 45 years "
                           "of age are eligible.",
               "reason": "The nationality clause is not itself subject to the age relaxation; the evidence "
                         "is narrowed to the eligibility clause.",
               "status": "implemented_and_tested"},
        "R2": {"evidence": "Only candidates (Indian nationals) working overseas who are below 45 years "
                           "of age are eligible.",
               "reason": "The overseas-employment clause is not itself subject to the age relaxation; the "
                         "evidence is narrowed to the eligibility clause.",
               "status": "implemented_and_tested"},
        "R4": {"attribute": "age", "operator": "lt", "value": 48, "mandatory": True,
               "applies_when": {"attribute": "social_category", "operator": "in", "value": ["obc"]},
               "relaxation": {"base_requirement": "R3", "relaxation_years": 3, "applies_to": "OBC",
                              "interaction": "not_additive"},
               "reason": "The OBC relaxation was recorded as a category condition and never modified the "
                         "age limit.",
               "status": "implemented_and_tested"},
        "R5": {"attribute": "age", "operator": "lt", "value": 50, "mandatory": True,
               "applies_when": {"attribute": "x_age_relaxation_5y_scstph", "operator": "is_true",
                                "value": None},
               "relaxation": {"base_requirement": "R3", "relaxation_years": 5, "applies_to": "SC/ST/PH",
                              "interaction": "not_additive"},
               "reason": "The 5-year SC/ST/PH relaxation was recorded as a category condition and never "
                         "modified the age limit.",
               "status": "implemented_and_tested"},
        "R6": {"attribute": "x_holds_phd_md_or_equivalent_degree", "operator": "is_true", "value": None,
               "reason": "An MD/MS is a qualifying medical degree but is not represented by the "
                         "'doctorate' education level.",
               "status": "implemented_and_tested"},
        "R7": {"attribute": "x_years_postdoc_experience_abroad", "operator": "gte", "value": 3,
               "reason": "Three years of overseas post-doctoral experience is a numeric fact, not a "
                         "combined PhD/post-doc boolean.",
               "status": "implemented_and_tested"},
        "R9": {"attribute": "x_institution_in_kerala", "operator": "is_true", "value": None,
               "reason": "The requirement is about where the fellowship is tenable, not the applicant's "
                         "state of residence.",
               "status": "implemented_and_tested"},
    },
    209: {
        "R3": {"attribute": "x_in_regular_job_public_or_private", "operator": "is_true", "value": None,
               "reason": "A regular public/private-sector job is not 'working in an Indian institute'.",
               "status": "implemented_and_tested"},
    },
    217: {
        "R3": {"attribute": "x_years_since_degree_completion", "operator": "lte", "value": 2,
               "evidence": "The applicants i.e., \u2018Students\u2019 are enrolled/pursuing "
                           "Undergraduate/Graduate/Postgraduate degree programme or \u2018Research "
                           "Scholars\u2019 enrolled/pursuing Doctoral (Ph.D.)/Post-Doctoral degree in "
                           "recognised/reputed University(s)/Institution(s) or completed any of the "
                           "mentioned course , within last 2 years from India or Abroad are eligible to "
                           "apply for the Internship Program.",
               "reason": "The completed-within-two-years pathway is a duration fact, not 'within six "
                         "months'.",
               "status": "implemented_and_tested"},
        "R5": {"attribute": "x_has_own_laptop", "operator": "is_true", "value": None,
               "reason": "Owning a laptop is not a 'valid institution ID'.",
               "status": "implemented_and_tested"},
        "R6": {"attribute": "x_registered_on_serviceplus_portal", "operator": "is_true", "value": None,
               "evidence": "The candidates needs to register himself on ServicePlus website "
                           "(https://serviceonline.gov.in/loginWindow.do) if not already registered.",
               "reason": "Registration is on ServicePlus, not on the Madhukranti portal.",
               "status": "implemented_and_tested"},
        "R7": {"attribute": "x_already_applied_internship_this_fy", "operator": "is_true", "value": None,
               "kind": "exclusion", "negate": True,
               "reason": "The once-per-financial-year rule is not a sibling-eligibility fact.",
               "status": "implemented_and_tested"},
    },
    221: {},
    222: {
        "R2": {"attribute": "x_consecutive_years_state_senior_team", "operator": "gte", "value": 3,
               "reason": "The requirement is at least three consecutive years in the state senior team; a "
                         "boolean attribute name encoding the threshold was not independently evaluable.",
               "status": "implemented_and_tested"},
        "R8": {"attribute": "x_made_recommendation_pleading", "operator": "is_true", "value": None,
               "reason": "Conveying a recommendation/pleading is not 'self-nomination'.",
               "status": "implemented_and_tested"},
    },
    231: {
        "R4": {"attribute": "exam_percentage", "operator": "gte", "value": 45,
               "evidence": "The students, SC & ST category, who should have passed 10+2 in the Science "
                           "stream with 45% aggregate marks having Physics, Chemistry, Biology & English "
                           "as compulsory subjects are eligible under the scheme.",
               "reason": "The SC/ST 45% rule was quoting the general/OBC 55% sentence; corrected to the "
                         "verbatim SC/ST statement.",
               "status": "implemented_and_tested"},
        "R5": {"attribute": "x_qualified_icar_aieea_entrance_exam", "operator": "is_true", "value": None,
               "reason": "Qualifying the ICAR AIEEA examination is a dedicated fact, not 'completed course "
                         "and assessment'.",
               "status": "implemented_and_tested"},
    },
    249: {
        "R3": {"attribute": "x_undertaken_remarkable_intervention", "operator": "is_true", "value": None,
               "reason": "The remarkable-intervention criterion is not five years of outstanding welfare "
                         "contributions.",
               "status": "implemented_and_tested"},
        "R4": {"attribute": "x_work_undertaken_in_last_two_years", "operator": "is_true", "value": None,
               "reason": "Work undertaken in the last two years is not a 'returned to India within limit' "
                         "fact.",
               "status": "implemented_and_tested"},
        "R5": {"attribute": "x_team_has_min_two_women_members", "operator": "is_true", "value": None,
               "reason": "A minimum of two women on the team is not the applicant having a girl child.",
               "status": "implemented_and_tested"},
    },
    261: {
        "R2": {"attribute": "x_months_since_bocw_membership", "operator": "gte", "value": 6,
               "reason": "The source requires six months of membership, not three years of registration.",
               "status": "implemented_and_tested"},
        "R5": {"attribute": "x_i_am_first_or_second_child_of_worker", "operator": "is_true", "value": None,
               "reason": "Eligibility for up to two children is not a 'one person per family' rule.",
               "status": "implemented_and_tested"},
    },
    264: {
        "R5": {"conversion": {"source_value": 1000, "source_unit": "per month",
                              "target_value": 12000, "target_unit": "per year", "factor": 12,
                              "basis": "monthly x 12", "source_statement_units": "rupees per month"}},
        "R7": {"attribute": "x_years_resident_in_west_bengal", "operator": "gte", "value": 10,
               "reason": "A ten-year residence qualifier is numeric; a boolean attribute name cannot be "
                         "independently evaluated.",
               "status": "implemented_and_tested"},
    },
    271: {
        "R5": {"attribute": "x_lwf_paid_regularly_last_year", "operator": "is_true", "value": None,
               "reason": "Regular payment of the Labour Welfare Fund is not the same fact as registration "
                         "with a state department.",
               "status": "implemented_and_tested"},
    },
    273: {
        "R3": {"attribute": "x_member_of_echs", "operator": "is_true", "value": None,
               "reason": "ECHS membership is a dedicated fact, not registration in a government health "
                         "programme.",
               "status": "implemented_and_tested"},
    },
}

# R4 patches for 106/109 are included above. 106 R4 target membership-active.

# --------------------------------------------------------------------------- #
# Synthetic requirements (added when the source condition needs its own pathway)
# --------------------------------------------------------------------------- #
ADD = {
    4: [
        {"id": "R_NRI", "description": "Non-Resident Indians are excluded (existing enrollees may "
                                       "continue subject to regulatory guidelines)",
         "attribute": "x_is_non_resident_indian", "operator": "is_true", "value": None,
         "kind": "exclusion", "negate": True,
         "evidence": "Non-Residents: Non-Resident Indians (NRIs) are generally excluded, though they can "
                     "maintain an existing APY if they become an NRI after enrolment, subject to specific "
                     "regulatory guidelines.",
         "note": "Applies to new enrolment; the source preserves continuation of an existing APY.",
         "reason": "The source exclusion was not represented by any extracted rule.",
         "status": "implemented_not_fully_verified"},
    ],
    101: [
        {"id": "R_COMMERCIAL", "description": "Large-scale commercial enterprises are excluded from the "
                                              "programme",
         "attribute": "x_is_large_scale_commercial_enterprise", "operator": "is_true", "value": None,
         "kind": "exclusion", "negate": True,
         "evidence": "Large-scale commercial enterprises are excluded from the scope of the program.",
         "reason": "The source exclusion was not represented by any extracted rule.",
         "status": "implemented_and_tested"},
    ],
    18: [
        {"id": "R4_RELAX", "description": "SC/ST applicants must have secured at least 50% marks in Class "
                                          "VII (5% relaxation)",
         "attribute": "exam_percentage", "operator": "gte", "value": 50.0, "subject": "applicant",
         "applies_when": {"attribute": "social_category", "operator": "in", "value": ["sc", "st"]},
         "evidence": "Must have secured at least 55% marks (or equivalent grade) in the Class VII annual "
                     "examination (5% relaxation for SC/ST students).",
         "relaxation": {"base_requirement": "R4", "relaxation": "5 percentage points",
                        "applies_to": "SC/ST", "interaction": "not_additive"},
         "reason": "The 5% SC/ST marks relaxation was extracted only as prose and never changed the "
                   "executable threshold.", "status": "implemented_and_tested"},
    ],
    122: [
        {"id": "R_NFS", "description": "Category 1: beneficiary under the National Food Security Scheme "
                                       "holding its card",
         "attribute": "x_has_national_food_security_card", "operator": "is_true", "value": None,
         "evidence": "(2) The student should fulfil the income/ economic and academic performance "
                     "criteria as specified for each category mentioned below",
         "reason": "Category 1 (NFS card) was missing from the income-tier alternatives.",
         "status": "implemented_and_tested"},
        {"id": "R_MARKS", "description": "Applicant must have at least 60% qualifying aggregate marks",
         "attribute": "exam_percentage", "operator": "gte", "value": 60.0,
         "evidence": "Eligibility (Gross Annual Family Income of Student from all Sources)Qualifying "
                     "Aggregate Percentage (Marks in All Subjects)Percentage of Financial "
                     "AssistanceCategory 1: Beneficiary under National Food Security Scheme &amp;amp; "
                     "possess the Card issued under the Scheme60%100%",
         "reason": "The 60% academic-performance criterion was extracted only in the income table and "
                   "was not represented in the logic.",
         "status": "implemented_not_fully_verified"},
        {"id": "R_MARKS_RELAX", "description": "SC/ST/woman applicants need 55% qualifying aggregate marks "
                                               "(5% relaxation)",
         "attribute": "exam_percentage", "operator": "gte", "value": 55.0,
         "applies_when": {"attribute": "x_is_sc_st_or_woman", "operator": "is_true", "value": None},
         "evidence": "A relaxation of 5% in the qualifying aggregate percentage",
         "relaxation": {"base_requirement": "R_MARKS", "relaxation": "5 percentage points",
                        "applies_to": "SC/ST/women", "interaction": "not_additive"},
         "reason": "The 5% academic relaxation for SC/ST/women was not represented.",
         "status": "implemented_not_fully_verified"},
    ],
    185: [
        {"id": "R_GUIDE", "description": "PDF Guide must hold at least Scientist-C grade",
         "attribute": "x_pdf_guide_scientist_c_or_above", "operator": "is_true", "value": None,
         "evidence": "The PDF Guide should have the minimum designation of Scientist-C grade.",
         "reason": "The source condition on the PDF Guide's designation was not represented by any "
                   "extracted rule.",
         "status": "implemented_and_tested"},
    ],
    150: [
        {"id": "R2_RELAX", "description": "SC/ST/PH candidates need a minimum of 50% marks (5% relaxation)",
         "attribute": "exam_percentage", "operator": "gte", "value": 50.0,
         "applies_when": {"attribute": "x_scst_ph_age_relaxation_applicable", "operator": "is_true",
                          "value": None},
         "evidence": "For SC/ST and Physically Handicapped (PH) candidates, the minimum percentage of "
                     "marks will be relaxed by 5 percent or an equivalent OGPA.",
         "relaxation": {"base_requirement": "R2", "relaxation": "5 percentage points",
                        "applies_to": "SC/ST/PH", "interaction": "not_additive"},
         "reason": "The 5% marks relaxation for SC/ST/PH was not implemented.",
         "status": "implemented_and_tested"},
    ],
    97: [
        {"id": "V_AREAS", "description": "Proposed research must fall within one of the BioCARe eligible "
                                         "areas",
         "attribute": "x_research_area_within_eligible_areas", "operator": "is_true", "value": None,
         "evidence": "Eligible Areas for Financial Support 1. Animal and Marine Biotechnology or allied "
                     "areas. 2. Bioengineering and Biomaterials or allied areas. 3. Medical "
                     "Biotechnology or allied areas. 4. Environmental Biotechnology and Bioenergy or "
                     "allied areas. 5. Plant and Agriculture Biotechnology or allied areas.",
         "reason": "The five-area list was exploded into five mandatory verbatim questions; one dedicated "
                   "attribute now represents the any-of-these-areas fact.",
         "status": "implemented_and_tested"},
    ],
}

# --------------------------------------------------------------------------- #
# Drops / moves
#   ('moved', disposition, note)   -> removed from eligibility, kept procedural/informational
#   ('advisory', note)             -> kept in requirements but non-mandatory (never in tree)
#   ('delete', note)               -> duplicate/artifact removed entirely
# --------------------------------------------------------------------------- #
DROP = {
    39: {
        "V1": ("moved", "scheme_description",
               "Scheme description, already represented by R1 (senior citizen) and R2 (BPL)."),
    },
    83: {
        "R9": ("moved", "duplicate_information",
               "Duplicate of R8: the same exclusion sentence was extracted four times."),
        "R10": ("moved", "duplicate_information",
                "Duplicate of R8: the same exclusion sentence was extracted four times."),
        "R11": ("moved", "duplicate_information",
                "Duplicate of R8: the same exclusion sentence was extracted four times."),
    },
    85: {
        "U1": ("moved", "scheme_description",
               "The scheme launch date/description is not an eligibility condition."),
    },
    97: {
        **{rid: ("moved", "extraction_artifact",
                 "Fragment of the 'Eligible Areas' list; replaced by the single V_AREAS requirement.")
           for rid in ("U1", "U3", "U4", "U5", "U6", "U7", "U8", "U9", "U10",
                       "V1", "V2", "V3", "V4", "V5")},
        "R20": ("moved", "duplicate_information",
                "Exact duplicate of R9 (Ph.D. registration/fellowship exclusion)."),
    },
    122: {
        "R3": ("advisory", "The SC/ST/woman 5% relaxation is used as the condition on R_MARKS_RELAX; it "
                           "is not itself an alternative to the income criteria."),
    },
    84: {
        "R4": ("moved", "procedural_administrative",
               "The committee's annual review duty is an implementation obligation, not an applicant "
               "eligibility condition."),
    },
    111: {
        "U1": ("moved", "duplicate_information",
               "Duplicate of R1 (studying Class XI/XII in a CHSE-affiliated Higher Secondary School)."),
    },
    116: {
        "U1": ("moved", "benefit_description",
               "The 100% subsidy/tin-stall description is a benefit, not an eligibility condition."),
    },
    206: {
        "U2": ("moved", "duplicate_information",
               "Duplicate of R5 (application within five years of the crime)."),
    },
    239: {
        "U2": ("moved", "duplicate_information",
               "Duplicate of R7 (application by the woman/guardian on or before 31 March 2025)."),
    },
    130: {
        "R12": ("moved", "duplicate_information",
                "Exact duplicate of R7 (bank account in own name)."),
    },
    219: {
        "R4": ("moved", "benefit_restriction",
               "The permitted-use restriction on the loan amount is a benefit condition, not an applicant "
               "eligibility fact."),
    },
    192: {
        "R3": ("moved", "fund_allocation",
               "16% SCP / 8% TSP earmark is an allocation rule for the mission, not an applicant "
               "eligibility condition."),
        "R4": ("moved", "fund_allocation",
               "33% allocation for small and marginal farmers is a mission allocation earmark, not an "
               "applicant eligibility condition."),
        "R5": ("moved", "fund_allocation",
               "30% allocation for women farmers is a mission allocation earmark, not an applicant "
               "eligibility condition."),
    },
    199: {
        "R1_STATE": ("advisory", "Redundant with R1 (born in Goa or 15-year domicile); requiring current "
                                 "state of residence would wrongly exclude Goa-born applicants living "
                                 "elsewhere."),
    },
    221: {
        "R1_STATE": ("advisory", "Redundant with R1 (permanent resident or 10-year resident of the UT)."),
        "R4": ("moved", "informational",
               "'There is no income ceiling' is an informational statement, not a condition to satisfy."),
    },
    274: {
        "U2": ("moved", "benefit_description",
               "The sentence describes the ₹15,000 benefit already announced, not an additional "
               "eligibility condition."),
    },
}

# --------------------------------------------------------------------------- #
# Logic overrides (rebuild trees for relaxations / alternative pathways)
# --------------------------------------------------------------------------- #
def _all(*items):
    return {"op": "all", "items": [x for x in items if x]}


def _any(*items):
    items = [x for x in items if x]
    if len(items) == 1:
        return items[0]
    return {"op": "any", "items": items}


def logic_for(sid, reqs):
    has = lambda *ids: all(i in reqs for i in ids)
    if sid == 18 and has("R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8"):
        return _all("R1", "R2", "R3", _any("R4", "R4_RELAX" if "R4_RELAX" in reqs else None),
                    "R5", "R6", "R7", "R8")
    if sid == 83 and has("R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8"):
        return _all("R1", "R2", _any("R3", "R4"), "R5", _any("R6", "R7"), "R8")
    if sid == 122 and has("R1", "R2", "R5", "R6"):
        return _all("R1", "R2", _any("R_NFS" if "R_NFS" in reqs else None, "R5", "R6"),
                    _any("R_MARKS" if "R_MARKS" in reqs else None,
                         "R_MARKS_RELAX" if "R_MARKS_RELAX" in reqs else None))
    if sid == 130 and has("R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9", "R10", "R11"):
        return _all("R1", "R2", "R3", _any("R4", "R11"), _any("R5", "R6"), "R7", "R8", "R9", "R10")
    if sid == 150 and has("R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9", "R10"):
        return _all("R3", _any("R1", "R4"),
                    _any("R2", "R2_RELAX" if "R2_RELAX" in reqs else None),
                    "R5", _any("R6", "R7", "R8", "R9"), "R10")
    if sid == 185 and has("R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8"):
        return _all("R1", "R2", "R3", "R7", "R8", _any("R4", "R5", "R6"))
    if sid == 199 and has("R1", "R2", "R3", "R4", "R5"):
        return _all("R1", _any("R2", "R3"), "R4", "R5")
    if sid == 200 and has("R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9"):
        return _all("R1", "R2", "R6", "R7", "R8", "R9", _any("R3", "R4", "R5"))
    if sid == 217 and has("R1", "R2", "R3", "R5", "R6", "R7"):
        return _all(_any("R1", "R2", "R3"), "R5", "R6", "R7")
    if sid == 221 and has("R1", "R2", "R3", "R5"):
        return _all("R1", "R2", "R3", "R5")
    if sid == 274 and has("R1", "R2", "R3", "R4", "R5", "GEO_SCHEME"):
        return _all("R1", "R2", "R3", "R4", "R5", "GEO_SCHEME")
    return None


# --------------------------------------------------------------------------- #
# Review-only items: source language that cannot be resolved without a human decision.
# These are NOT modified silently.
# --------------------------------------------------------------------------- #
REVIEW_ITEMS = [
    {"scheme_id": 92,
     "rule_ids": ["R2", "R3", "R4"],
     "issue": "rank-category linkage",
     "source_statement": "A/B/C category thresholds are stated for different police ranks; the model "
                         "treats the three thresholds as alternative category pathways but does not "
                         "couple each threshold to its rank band.",
     "interpretations": ["Thresholds select the dwelling category, not the applicant's eligibility tier.",
                          "Each rank band is a separate eligibility pathway."],
     "implemented_logic": "any(R2, R3, R4) - at least one monthly-pay threshold must be met.",
     "clarification_needed": "Confirm whether ranks must be coupled to categories or whether any "
                             "qualifying pay threshold opens all eligible categories.",
     "status": "review_required"},
    {"scheme_id": 134,
     "rule_ids": ["R5", "R6", "R7", "R8", "R9", "R10"],
     "issue": "threshold encoded in boolean attribute names",
     "source_statement": "Urban/rural marks thresholds differ by class/block (e.g. matric urban 70%/rural "
                         "60%).",
     "interpretations": ["Applicant self-declares whether they meet the applicable threshold.",
                          "Numeric marks plus urban/rural scope can be evaluated deterministically."],
     "implemented_logic": "Existing boolean threshold attributes retained (no silent rewrite).",
     "clarification_needed": "Confirm the numeric threshold/scope wording to replace booleans with a "
                             "numeric exam-percentage rule.",
     "status": "review_required"},
    {"scheme_id": 150,
     "rule_ids": ["R4"],
     "issue": "final-semester pathway vs marks criterion",
     "source_statement": "Candidates appearing in the final semester would also be eligible provided they "
                         "complete their postgraduate degree in all respects by the date of examination.",
     "interpretations": ["Final-semester applicants are exempt from the 55% completed-degree mark check.",
                          "The 55% (or relaxed 50%) mark check still applies."],
     "implemented_logic": "any(R1 completed degree, R4 final-semester) AND any(R2 55%, R2_RELAX 50%)",
     "clarification_needed": "Confirm whether the mark criterion applies to final-semester applicants.",
     "status": "review_required"},
    {"scheme_id": 97,
     "rule_ids": ["R3", "R4", "R8"],
     "issue": "audit or_and_mismatch / exclusion_polarity",
     "source_statement": "a) Candidates in regular or permanent employment are not eligible. b) Women "
                         "scientists working in temporary positions may apply but must leave the "
                         "assignment if approved.",
     "interpretations": ["R3 (not in regular employment) and R4 (will leave temporary position) are "
                         "concurrent conditions.",
                          "They form alternative employment pathways."],
     "implemented_logic": "R3 exclusion + R4 inclusion, both mandatory.",
     "clarification_needed": "None for eligibility; retained as concurrent conditions. Audit flags "
                             "recorded as false positives.",
     "status": "implemented_and_tested"},
    {"scheme_id": 154,
     "rule_ids": ["R1"],
     "issue": "age bound derived from benefit slabs",
     "source_statement": "Benefits text: 'Maintenance Allowance - Age Group: 0 to 6 years ... 6 to 14 "
                         "years ... 14 to 18 years'. The eligibility section states no age by itself.",
     "interpretations": ["The child must be under 18 (upper bound of the maintenance-allowance slabs).",
                          "The age slabs describe the benefit amounts, not an eligibility threshold."],
     "implemented_logic": "x_child_below_18_years is_true (evidence quotes the 14-18 slab).",
     "clarification_needed": "Confirm that foster care requires the child to be under 18 and that the "
                             "0-6/6-14/14-18 slabs define the eligible age range.",
     "status": "review_required"},
]
