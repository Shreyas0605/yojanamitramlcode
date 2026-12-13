"""Read complete, current rule sets from the offline scheme archives.

The corrected conditions package is authoritative for its decisive records; the
older DeepSeek archive remains a fallback for schemes not in that package.
Partial/human-review records are never treated as decisive.
"""
from __future__ import annotations

import json
import logging
import re
import threading
from datetime import datetime
from pathlib import Path
from typing import Optional

from . import attributes as A

log = logging.getLogger("ymcore.deepseek_archive")

# These names occurred in the corrected package for the same fact that the
# profile form stores as ``state``. Leaving them dynamic makes the
# questionnaire ask "Are you a resident of Karnataka?" after the user has
# already supplied Karnataka. Normalize only an explicit applicant-residence
# statement; family, couple, scheme-location, and document statements remain
# separate requirements.
_STATE_ALIASES = {"state_of_residence", "residence_state", "residence", "applicant_residence"}
_APPLICANT_RESIDENCE_RE = re.compile(
    r"\bapplicant(?!['’]s)\b[^.\n]{0,120}\b(?:resident|residing)\s+(?:of|in)\s+"
    r"([A-Za-z][A-Za-z .'-]{1,40}?)(?=\s*(?:state|with|and|,|\.|$))",
    re.IGNORECASE,
)
_CITIZEN_RE = re.compile(
    r"\b(?:applicant|candidate|student|individual|beneficiary|nominee)\b[^.\n]{0,100}"
    r"\b(?:citizen|national|nationality)\b|\b(?:citizen|national|nationality)\b[^.\n]{0,100}"
    r"\b(?:applicant|candidate|student|individual|beneficiary|nominee)\b",
    re.IGNORECASE,
)
_AGE_RE = re.compile(r"\bage\b[^.\n]{0,100}", re.IGNORECASE)
_NON_QUESTION_RE = re.compile(
    r"^(?:the )?(?:scheme|programme|program)\s+(?:aims? to provide|provides)\b",
    re.IGNORECASE,
)
_ENTITY_RE = re.compile(
    r"\b(?:company|companies|organization|organisation|institution|incubator|"
    r"agency|agencies|university|hospital|laborator(?:y|ies)|enterprise|entity|"
    r"state/ut|states/uts)\b",
    re.IGNORECASE,
)
# Some older packages put document checklists and application instructions in
# the eligibility array.  These are not applicant eligibility predicates and
# must be parked outside the decision tree before questionnaire generation.
_DOCUMENT_ONLY_RE = re.compile(
    r"\b(?:submit|provide|upload|attach|furnish|produce|enclose)\b.*\b"
    r"(?:form|photograph|photo|proof|certificate|document|record|pattern|landholding|"
    r"security|identity|address|id proof|report|dpr|proposal|undertaking|unique\s+id)\b|"
    # A bare "project proposal" is often an eligibility object (for example,
    # a proposal approved by a committee), not proof that must be uploaded.
    # Only classify it as a document when the sentence has an explicit
    # application/form phrase or the submit/provide branch above matches.
    r"\bapplication\s+form\b|"
    r"\bpassport[- ]?size\s+photographs?\b",
    re.IGNORECASE,
)
_PROCESS_ONLY_RE = re.compile(
    r"\b(?:visits?|visit|downloads?|download|clicks?|click|fills?|fill|submits?|"
    r"receives?|receive|redirected|gets back)\b.*\b(?:website|bank|branch|form|"
    r"application|reference|proposal|working days?)\b",
    re.IGNORECASE,
)
_CITIZEN_ATTR_ALIASES = {
    "is_citizen",
    "is_citizen_india", "is_indian_citizen", "is_citizen_of_india",
    "is_indian_national", "is_indian_nationality", "indian_nationality",
    "citizenship", "nationality", "citizenship_status",
}
_AGE_ATTR_ALIASES = {"min_age", "age_years", "age_at_application"}
_INFORMATION_ONLY_RE = re.compile(
    r"^(?:the applicant agency shall comply with the following conditions|"
    r"a list of eligible machines is updated every year\b.*|"
    r"the purchase date is determined by the commercial invoice date|"
    r"(?:there shall be )?no maximum limit for deposits in an account\b.*|"
    r"necessary technical specifications for birds will be issued separately|"
    r"a list of low input technology birds is at annexure [ivx]+|"
    r"essential requirements of beneficiaries to avail benefit under the submission|"
    r"anyone can apply (?:for|under) the scheme|anyone is eligible to apply under the scheme|"
    r"(?:there is )?no age (?:restriction|bar)|"
    r"any component can be implemented by the department as well|"
    r"(?:the )?interns (?:shall )?not (?:be )?eligible for any stipend/remuneration/financial assistance|"
    r"prl does not cover medical and transport expenses|"
    r"internship duration is 2 months from date of joining|"
    r"internship award is not a job or assurance of job in government of india|"
    r"the honour and the honorarium are both of a very high order|"
    r"family means self, parents and spouse|"
    r"government means central and state governments, ut administration, central and state psus, statutory organizations, local bodies etc|"
    r"employee means regular/ permanent employees but does not include contractual employees|"
    r"no income ceiling applies for receiving assistance under the scheme|"
    r"fellowship is non-transferable|"
    r"scholarship will terminate at the end of class 10th|"
    r"self-declaration of age group by insured farmer/grower in insurance proposal will be acceptable|"
    r"the internship is neither employment nor an assurance of employment with the department|"
    r"no ta/da or remuneration other than honorarium will be paid to the interns by the department of justice|"
    r"when kids reach the age of 18, they will be able to access the fund|"
    r"the list of products identified under the initiative can be accessed|"
    r"scheme is universally applicable to powerloom workers/weavers irrespective of bpl/apl status|"
    r"the ceiling of prices of different items of machinery will be fixed and reviewed periodically by a five-member technical committee \(tc\))"
    r"[.]?$", re.I)
_APPLICATION_FIELD_RE = re.compile(
    r"^(?:basic details of the institute|number of mbis proposed in the (?:detailed|etailed) project report \(dpr\)|"
    r"programme wise \(diploma/ug/pg\) pre-qualifiers for each mbi|"
    r"annual income of the applicant \(from all sources\)(?: is mandatory)?)[.]?$", re.I)
_ENCLOSED_FORM_RE = re.compile(
    r"^(?:consent of all mbis proposed in dpr|details of proposed activities(?: must be)? enclosed|"
    r"an institute seeking mi status will be required to forward an application signed from head of the institute along with the detailed project report \(dpr\))[.]?$", re.I)
_UNEXPANDED_RULE_RE = re.compile(
    r"^(?:(?:the )?(?:applicant|establishment|startup)(?: organization)? (?:must|should|shall) "
    r"(?:fulfil[l]?|meet|comply with) (?:all )?other (?:eligibility criteria|conditions|scheme conditions)\b.*|"
    r"any additional criteria as may be decided by .+ may apply|"
    r"those who are not fulfilling the eligibility criteria are excluded|"
    r"candidate must fulfil other criteria for the respective job role as defined by the awarding body|"
    r"qualification of participants and fee structure will be decided by the implementing agencies|"
    r"the terms and conditions of loan sanction such as promoters contribution, der, security requirement, viability of the project etc\., shall be ensured as per the prevailing lending policy of the corporation)[.]?$", re.I)
_AGENCY_PROCESS_RE = re.compile(
    r"^(?:the state government has to forward the proposal in the prescribed proforma within \d+ days\b.*|"
    r"in case,? no response is received from state government,? it shall be presumed\b.*|"
    r"a screening committee,? nominated by the dg,? iced,? will scrutinize all applications[.]?|"
    r"final selection will be made by a committee of senior officers, including the dg, iced[.]?|"
    r"the notification for filling up of vacant slots will be issued depending upon the vacancies from time to time[.]?|"
    r"the council will identify and announce the priority areas of research and the list of institutions for admission, one year in advance, for availing the netaji subhas- icar ifs[.]?|"
    r"the committee will evaluate nominations/applications on the basis of multi-faceted criteria for the various categories of the awards as detailed below[.]?|"
    r"all submitted proposals might be subjected to a third-party similarity check and proposals are liable to be rejected if found plagiarized[.]?|"
    r"the loan for working capital will only be sanctioned and released after the unit is set up[.]?|"
    r"payment will be made only after the receipt of the observer's certificate[.]?|"
    r"a joint selection committee of experts shall review the applications based on the credentials of the pairs, feasibility, scope, and quality of the joint proposal plan for the fellowship duration, and expected outcomes \(including future plans emerging out of the visit, value addition to the parent organization of the fellows\)[.]?|"
    r"the institution level search-cum-screening committee \(ilssc\) of the sponsoring institution and the national selection committee may keep these in mind while recommending/ selecting the tagore national fellows[.]?|"
    r"if there are more applications than required, the screening of applicants will be done using an appropriate methodology[.]?)$", re.I)
_ORGANIZATION_IDENTITY_RE = re.compile(
    r"^(?:the )?applicant (?:must|should|shall) be (?:an? )?"
    r"(?:college|university|school|registered society|registered company|"
    r"state livestock agency|state livestock board|government department|"
    r"professional/research institution/organization|company registered in india|"
    r"aicte approved institution|aicte approved institute|academic institution|academic institute|khadi institution|"
    r"farmer producer organization \(fpo\)|section 8 company|"
    r"central ministry or department, state or union territory government, district, or urban local body|"
    r"implementing agency such as a state/central handicrafts corporation, autonomous body, cooperative, producer company, or spv|"
    r"state government asu&h pharmacy, cooperative, or public sector undertaking|"
    r"medical, scientific, or standards development institution in government or private sector)[.]?$", re.I)

# Source statements reviewed as published service descriptions/disclaimers,
# rather than facts about an applicant. Exact matching deliberately avoids
# swallowing an actual exclusion such as receiving a second fellowship.
_REVIEWED_INFORMATION_STATEMENTS = frozenset(text.casefold() for text in [
    'No age bar for the Programme',
    'The decision of the committee shall be considered final and binding',
    'IGSTC will not be responsible for violation of any Rules and regulations by him/her',
    'IGSTC will not be responsible for the violation of any Rules and regulations by the awardee',
    'Internship is neither a job nor any assurance for job in IWAI',
    'Internship is neither employment nor an assurance of employment with the ministry',
    'No accommodation will be provided to interns',
    'No TA/DA shall be paid to candidates for attending the personal interview',
    'Choice and acceptance from the industry/industrial research organization is the sole responsibility of the applicant',
    'Working capital will not be considered for subsidy',
    'The financial assistance under this scheme would be of a revenue nature',
    'The following persons are ineligible to participate',
    'The following criteria will be taken into consideration for the selection of an Emeritus Professor',
    'In case a fellow joins a permanent position, the fellowship and HRA components of the scheme will be discontinued, however, he/she can avail the research grant component of the fellowship for the remaining tenure of the fellowship',
    'The program does not provide direct financial grants or subsidies',
    'The definition of MSME is available at https://msme.gov.in/know-about-msme',
    'IGSTC will disburse the grant to the Indian bank account of the awardee/parent institution in INR',
    'About 40% of targeted beneficiaries of E-SDPs should be from weaker sections of society (SC/ST/Women/Physically Handicapped)',
    'The enterprise will be eligible for 5.5% p.a. interest subvention for a maximum period of five years from the date of first disbursement of respective loans even if the repayment period exceeds beyond five years',
])

_insurance_phase_attributes = {}


def _ensure_reviewed_runtime_attributes():
    """Restore reviewed scope questions after the DB registry is refreshed."""
    definitions = [
        A.Attr('x_retired_school_teacher_award_year', 'Retired school teacher in the award year', A.BOOL,
               'Are you a school teacher who retired in the year for which this award is being considered?'),
        A.Attr('x_retired_teacher_served_at_least_four_months_in_calendar_year',
               'Months served in the award calendar year', A.INT,
               'In the award year, how many months did you serve as a teacher before retiring?'),
        A.Attr('x_desw_qualifying_degree_institution_recognized',
               'DESW qualifying degree institution recognised', A.BOOL,
               'Is the university or institution for your qualifying DESW internship degree officially recognised?'),
        A.Attr('x_works_at_an_indian_institution', 'Works at an institution in India', A.BOOL,
               'Do you currently work at an institution or university in India?'),
        A.Attr('x_national_geoscience_qualification_and_contributions',
               'Geoscience award qualification and contributions', A.BOOL,
               'Are you a professionally qualified geoscientist, engineer, technologist or academician with significant contributions in the relevant field?'),
    ]
    A.REGISTRY.add_dynamic_many(a for a in definitions if A.REGISTRY.get(a.id) is None)
    A.REGISTRY.add_dynamic_many(a for a in _insurance_phase_attributes.values() if A.REGISTRY.get(a.id) is None)


def _normalize_profile_requirement(item: dict) -> dict:
    """Normalize profile-equivalent rules while preserving special cases."""
    attr = str(item.get("attribute") or "").strip().lower()
    if item.get("operator") in {"in", "not_in", "between"} and isinstance(item.get("value"), str):
        try:
            decoded = json.loads(item["value"])
        except (ValueError, TypeError):
            decoded = None
        if isinstance(decoded, list):
            item["value"] = decoded
    if item.get("operator") in {"in", "not_in"} and isinstance(item.get("value"), str):
        options = [str(o.get("value")) if isinstance(o, dict) else str(o)
                   for o in item.get("question_options") or []]
        # Only decode a comma list when it exactly enumerates the closed
        # option vocabulary. A single option may itself contain commas.
        value = item["value"].strip()
        if len(options) > 1 and value not in options and value in {", ".join(options), ",".join(options)}:
            item["value"] = options
    # Prefer the normalized condition text. Evidence can mention a different
    # subject (for example an applicant vs. family), so it must not broaden
    # the mapping decision.
    text = A.condition_text(item.get("description") or item.get("condition_text") or item.get("evidence") or "")
    if (attr == 'x_no_physical_disability_preventing_trade' and
            text.casefold() == 'applicant must not have any physical disabilities that would prevent them from performing the trade activities'):
        item['sufficient_profile_conditions'] = [{'attribute': 'is_disabled', 'operator': 'is_false'}]
    corrected_exclusion_questions = {
        'x_cause_is_accident_natural_causes_or_illness_exclusion':
            'Was the death or disability caused by natural causes or illness?',
        'x_cause_is_war_invasion_or_warlike_operations_exclusion':
            'Was the loss directly or indirectly caused by war, invasion or warlike operations?',
        'x_was_income_tax_payer': 'Are you or have you ever been an income-tax payer?',
        'x_breach_of_law_with_criminal_intent_exclusion':
            'Did the loss arise from a breach of law committed with criminal intent?',
        'x_not_in_regular_job_public_or_private_sector':
            'Are you currently in a regular job in the public or private sector?',
        'x_no_break_in_approval_or_no_admission_in_last_10_years':
            'Has your institute had a break in extension of approval or any period with no admissions in the last 10 years?',
        'x_department_wise_nomination_not_acceptable': 'Is this a department-wise nomination?',
        'x_no_common_management_with_existing_mi':
            'Does your institute share management, board or parent trust with another institute already functioning as a Mentor Institute?',
        'x_only_ug_accredited_not_considered_for_pg_mentoring':
            'Does your institute have only UG courses accredited while applying to mentor an MBI seeking accreditation of PG programmes?',
        'x_not_functioning_under_same_board_management_trust_as_mi':
            'Is the institute seeking adoption as an MBI under the same board, management or trust as the Mentor Institute?',
        'x_has_not_secured_admission_in_departmental_or_government_hostel':
            'Have you secured admission to a departmental or government-funded student hostel?',
        'x_no_central_government_subsidy_availed_same_purpose':
            'Have you availed a Central Government subsidy under PMEGP, CUY, DPI, TUF or another programme for the same purpose?',
    }
    if (attr in corrected_exclusion_questions and item.get('negate') is True
            and item.get('operator') in {'is_true', 'is_false'}):
        item.update(exclusion_form=True, mapping_requires_condition_confirmation=True,
                    condition_question_override=corrected_exclusion_questions[attr],
                    question_mapping_issue='reviewed_exclusion_question_polarity')
    if (attr == 'no_second_grant_before_completion' and item.get('negate') is True
            and 'Studio Theatre' in text and 'except' in text.casefold()):
        item.update(exclusion_form=False, mapping_requires_condition_confirmation=True,
                    condition_answer_semantics='criterion_met_v1',
                    condition_question_override=(
                        'Do you meet the repeat-grant rule: either you have no earlier building grant under this scheme or its predecessor, '
                        'your earlier project is complete, or this request is for a Studio or Experimental Theatre with no default on the ongoing project?'),
                    question_mapping_issue='reviewed_repeat_grant_exception_polarity')
    if (attr == 'x_cause_is_suicide_exclusion' and
            re.search(r'except where it may be covered by law', str(item.get('condition_text') or ''), re.I)):
        item.update(questionable=False, askable=False, needs_review=True,
                    requires_source_clarification=True,
                    question_mapping_issue='source_exception_requires_clarification')
    if (attr == 'x_current_education_status_pursuing_phd_exclusion' and item.get('negate') is True
            and item.get('operator') == 'is_true'
            and text.casefold() == 'applicant must not be a student pursuing phd'):
        # Not currently studying establishes this negative condition without
        # asking about every possible course separately. A known, narrower
        # PhD answer still takes precedence over this fallback.
        item['fallback_met_if'] = [{'attribute': 'is_student', 'operator': 'is_false'}]
    work_in_india = text.casefold() in {
        'nominee must be an indian national working in institutions/universities in india',
        'only indian citizens working in indian institutes are eligible',
    }
    geoscience = text.casefold() == (
        'applicant must be an indian citizen and a professionally qualified geoscientist, '
        'engineer, technologist, or academician with significant contributions in relevant fields')
    if not item.get('negate') and (work_in_india or geoscience):
        _ensure_reviewed_runtime_attributes()
        item['profile_components'] = [
            {'attribute': 'is_citizen', 'operator': 'is_true'},
            {'attribute': ('x_works_at_an_indian_institution' if work_in_india else
                           'x_national_geoscience_qualification_and_contributions'), 'operator': 'is_true'},
        ]
        item['source_normalization'] = 'citizenship_reused_while_keeping_the_independent_special_qualifier'
    if (attr == 'education_level' and item.get('operator') == 'in' and
            text.casefold() == 'applicant should be a graduate or postgraduate student from any recognised university or institution in any academic stream'):
        _ensure_reviewed_runtime_attributes()
        item['profile_components'] = [
            {'attribute': 'education_level', 'operator': 'in', 'value': item.get('value')},
            {'attribute': 'x_desw_qualifying_degree_institution_recognized', 'operator': 'is_true'},
        ]
        item['source_normalization'] = 'degree_level_and_recognised_institution_are_separate_facts'
    if (attr == 'gender' and item.get('operator') == 'in' and item.get('value') == ['All']
            and text.strip().rstrip('.').casefold() == 'allowed genders: all'):
        item.update(mandatory=False, askable=False, user_answerable=False, questionable=False,
                    non_eligibility_kind='information', section='informational')
        return item
    if (not item.get('negate') and re.fullmatch(
            r"(?:the )?applicant (?:must|should|shall) (?:be (?:an? )?Indian citizen, "
            r"Person of Indian Origin \(PIO\), or Overseas Citizen of India \(OCI\)|"
            r"have Indian Citizenship)[.]?", text.strip(), re.I)):
        if 'person of indian origin' in text.casefold():
            # Citizenship alone proves one explicit OR alternative. Failure
            # of that alternative does not disprove PIO/OCI eligibility.
            item['sufficient_profile_conditions'] = [{'attribute': 'is_citizen', 'operator': 'is_true'}]
        else:
            item.setdefault('attribute_raw', item.get('attribute'))
            item.update(attribute='is_citizen', operator='is_true', value=True)
            attr = 'is_citizen'
    if (not item.get('negate') and re.fullmatch(
            r"(?:the )?applicant must be an Indian citizen of either sex in all walks of life[.]?",
            text.strip(), re.I)):
        item.setdefault('attribute_raw', item.get('attribute'))
        item.update(attribute='is_citizen', operator='is_true', value=True)
        attr = 'is_citizen'
    fixed_age = re.fullmatch(
        r"(?:the )?applicant(?:'s)? age (?:must )?(?:be )?"
        r"(below|under|not exceed|not more than|at least) (\d+) years as (?:of|on) "
        r"(\d{1,2})(?:st|nd|rd|th)? ([A-Za-z]+) (\d{4})[.]?",
        text.strip(), re.I)
    if fixed_age:
        age_op = {'below': 'lt', 'under': 'lt', 'not exceed': 'lte',
                  'not more than': 'lte', 'at least': 'gte'}[fixed_age.group(1).lower()]
        if item.get('operator') == age_op and item.get('value') == int(fixed_age.group(2)):
            try:
                reference = datetime.strptime(' '.join(fixed_age.groups()[2:]), '%d %B %Y').date()
            except ValueError:
                reference = None
            if reference:
                item['age_reference_date'] = reference.isoformat()
    if (not item.get('negate') and re.fullmatch(
            r"(?:the )?applicant (?:must be any individual from any field of life|"
            r"can be any person without distinction of race, occupation, position, or gender)[.]?",
            text.strip(), re.I)):
        item.setdefault('attribute_raw', item.get('attribute'))
        item.update(attribute='applies_as_organisation', operator='is_false', value=None)
        attr = 'applies_as_organisation'
    # These are opposite tests on ONE measured fact, not two separate facts.
    # The source explicitly limits both tests to retired teachers. Preserve
    # that branch and the exact inclusive/exclusive four-month boundary.
    retired_months = {
        'x_retired_teacher_served_at_least_four_months_in_calendar_year': ('gte', False),
        'x_retired_teacher_served_less_than_four_months_in_calendar_year': ('lt', True),
    }
    if (attr in retired_months and item.get('value') == 4
            and item.get('applies_when_text') == 'applicant is a retired teacher'
            and 'retired teachers' in text.lower() and 'four months' in text.lower()):
        _ensure_reviewed_runtime_attributes()
        operator, negate = retired_months[attr]
        if bool(item.get('negate')) == negate:
            item.setdefault('attribute_raw', item.get('attribute'))
            item.update(attribute='x_retired_teacher_served_at_least_four_months_in_calendar_year',
                        operator=operator,
                        applies_when={'attribute': 'x_retired_school_teacher_award_year', 'operator': 'is_true'},
                        _verified_shared_measurement=True,
                        source_normalization='retired_teacher_scope_and_four_month_boundary')
            attr = item['attribute']
    if (not item.get('negate') and re.fullmatch(
            r"(?:the )?applicant (?:must|should|shall) be (?:an? )?Indian citizen "
            r"residing in India[.]?", text.strip(), re.I)):
        item['profile_components'] = [
            {'attribute': 'is_citizen', 'operator': 'is_true'},
            {'attribute': 'state', 'operator': 'in',
             'value': [o.value for o in A.STATIC['state'].options if o.value != 'other']},
        ]
    india_residence = re.fullmatch(
        r"(?:the )?applicant (?:must|should|shall) be (?:a resident of|residing in) India[.]?",
        text.strip(), re.I)
    if india_residence:
        item.setdefault('attribute_raw', item.get('attribute'))
        item.update(attribute='state', operator='in',
                    value=[o.value for o in A.STATIC['state'].options if o.value != 'other'])
        attr = 'state'
    district_residence = re.fullmatch(
        r"(?:the )?applicant (?:must|should|shall) belong to any of the following districts of "
        r"([A-Za-z ]+?)\s*:\s*([A-Za-z ,&-]+?)[.]?",
        str(item.get('condition_text') or text).strip(), re.I)
    if district_residence and not item.get('negate'):
        try:
            state = A.normalize(A.STATIC['state'], district_residence.group(1))
        except A.InvalidValue:
            state = None
        districts = [v.strip() for v in re.split(r',|\band\b|&', district_residence.group(2)) if v.strip()]
        if state and districts:
            item['profile_components'] = [
                {'attribute': 'state', 'operator': 'eq', 'value': state},
                {'attribute': 'district', 'operator': 'in', 'value': districts},
            ]
    if (attr == 'x_max_application_age_65_years' and item.get('operator') == 'lte'
            and item.get('value') == 65 and text.strip().rstrip('.').lower() ==
            'maximum age limit for applying for icar emeritus professor is 65 years'):
        item.setdefault('attribute_raw', item.get('attribute'))
        item['attribute'] = 'age'
        attr = 'age'
    if (_ORGANIZATION_IDENTITY_RE.fullmatch(text.strip()) and
            not item.get('negate') and item.get('kind', 'inclusion') == 'inclusion'):
        item['requires_organization_applicant'] = True
        item['question_audience'] = 'organization'
    # Section membership in the corrected source takes precedence over a
    # mistakenly retained mandatory flag. Benefit amounts and instructions
    # describe the service; they are not applicant facts to confirm.
    section_kind = {"benefits": "benefit", "application_process": "process",
                    "documents_required": "document", "informational": "information"}.get(item.get("section"))
    # The extractor separately promotes traceable, unconditional document
    # possession checks to explicit acquirable gates. Do not turn those back
    # into checklist prose merely because their evidence is in this section.
    if (section_kind == "document" and item.get("source") == "document"
            and item.get("acquirable") is True and item.get("mandatory") is True
            and attr in A.DOCUMENT_FLAGS.values()
            and item.get("operator") == "is_true"):
        section_kind = None
    if section_kind:
        item.setdefault("mandatory_original", bool(item.get("mandatory", True)))
        item.update(mandatory=False, askable=False, user_answerable=False,
                    questionable=False, non_eligibility_kind=section_kind)
        return item
    informational = (_INFORMATION_ONLY_RE.fullmatch(text.strip()) or
                     text.strip().rstrip('.').casefold() in _REVIEWED_INFORMATION_STATEMENTS)
    agency_process = _AGENCY_PROCESS_RE.fullmatch(text.strip()) or _APPLICATION_FIELD_RE.fullmatch(text.strip())
    enclosed_form = _ENCLOSED_FORM_RE.fullmatch(text.strip())
    if informational or agency_process or enclosed_form:
        item.setdefault("mandatory_original", bool(item.get("mandatory", True)))
        kind = "information" if informational else "document" if enclosed_form else "process"
        item.update(mandatory=False, askable=False, user_answerable=False,
                    questionable=False, non_eligibility_kind=kind,
                    section="informational" if informational else "documents_required" if enclosed_form else "application_process")
        return item
    if _UNEXPANDED_RULE_RE.fullmatch(text.strip()):
        item.update(questionable=False, askable=False, needs_review=True,
                    requires_source_clarification=True,
                    question_mapping_issue='unexpanded_rule_reference')
    # Reviewed mappings that collect only a measurement from a compound
    # requirement. A score alone cannot establish the degree/field, and a
    # ranking alone cannot establish the host's facilities. Until those atoms
    # are independently represented, ask the complete source requirement.
    partial_measurements = {
        'x_enterprise_type_micro_or_small': r'micro.*small.*udyam registration',
        'x_engineering_graduate_or_equivalent_with_at_least_75_percent_marks_in_qualifying_degree':
            r'engineering graduate.*75%',
        'x_completed_eligible_bachelors_last_year_electronics_communications_telecommunication_radio_information_technology_computers_electrical_engineering_related_discipline':
            r"bachelor.*eligible discipline.*last year.*60%",
        'x_completed_bachelors_in_specified_electronics_it_electrical_fields':
            r"bachelor.*specified engineering disciplines.*60%",
        'x_outstanding_superannuated_teacher_or_scientist_with_5_years_teaching_training_experience':
            r'superannuated.*published work.*experience',
        'x_institute_top_100_nirf_with_re_faculty_and_facilities':
            r'top 100 nirf.*faculty.*infrastructure',
        'x_premises_lease_duration_atleast_four_years':
            r'own premises or rented building.*lease agreement',
        'x_artisans_covered_gt_10000':
            r'10,000 artisans or as available',
        'x_fee_crore_2018_19_or_2019_20': r'minimum fee.*2018-19.*2019-20.*maximum three tours',
        'x_ngo_working_for_promotion_and_development_of_sports_at_least_last_three_years':
            r'only ngos.*at least the last three years',
        'x_nomination_count_at_least_2_or_self_nomination_2_recommendations':
            r'nominated by at least 2.*self-nomination requires 2 recommendations',
    }
    partial_pattern = partial_measurements.get(attr)
    if partial_pattern and re.search(partial_pattern, text, re.I):
        item.update(mapping_requires_condition_confirmation=True,
                    question_mapping_issue='measurement_question_omits_source_qualifiers')
    # Residence-state questions collect the saved profile state. Domicile is
    # legally distinct and must retain its own predicate/certificate question.
    if (attr in _STATE_ALIASES and item.get("operator") in {"eq", "in", "not_in", "ne"}
            and not re.search(r"\b(?:family|household|spouse|parent|child|company|domicile|permanent|and|or|with|who)\b", text, re.I)):
        value = item.get("value")
        if isinstance(value, str) or (isinstance(value, list) and all(isinstance(v, str) for v in value)):
            try:
                normalized_state = ([A.normalize(A.STATIC["state"], v) for v in value]
                                    if isinstance(value, list) else A.normalize(A.STATIC["state"], value))
            except (A.InvalidValue, ValueError):
                normalized_state = None
            if normalized_state:
                item.setdefault("attribute_raw", item.get("attribute"))
                item["attribute"] = "state"
                item["value"] = normalized_state
                attr = "state"
    # This exact simple predicate is already answered by the farmer fact.
    # India residence/citizenship is deliberately not inferred from occupation.
    if re.fullmatch(r"(?:(?:the )?applicant (?:must|should) be a farmer|"
                    r"all farmers are eligible (?:(?:for|under) the scheme))[.]?", text.strip(), re.I):
        item.setdefault("attribute_raw", item.get("attribute"))
        item.update(attribute="is_farmer", operator="is_true", value=True)
    simple_age = re.fullmatch(
        r"(?:the )?(?:(?:age of (?:the )?(?:applicant|candidate|beneficiary))|"
        r"(?:(?:applicant|candidate|beneficiary)(?:'s)?(?: age)?))\s+"
        r"(?:(?:must|should)\s+(?:be\s+)?|is\s+|aged\s+|be\s+)?"
        r"between\s+(\d+)\s*(?:years?\s*)?(?:and|to|[-–])\s*(\d+)"
        r"\s*(?:years?)?(?:\s+of\s+age)?\s*[.]?",
        text.strip(), re.I)
    if simple_age and (attr.startswith("x_") or attr in {"age", "__condition__", "__unverified__", "condition"}):
        low, high = map(int, simple_age.groups())
        if 0 <= low <= high <= 130:
            item.setdefault("attribute_raw", item.get("attribute"))
            item.update(attribute="age", operator="between", value=[low, high])
            attr = "age"
    if _DOCUMENT_ONLY_RE.search(text):
        item.setdefault("mandatory_original", bool(item.get("mandatory", True)))
        item["section"] = "documents_required"
        item["nature"] = "document"
        item["user_answerable"] = False
        item["askable"] = False
        item["mandatory"] = False
        item["questionable"] = False
        item["non_eligibility_kind"] = "document"
    elif _PROCESS_ONLY_RE.search(text):
        item["section"] = "application_process"
        item["nature"] = "procedural"
        item["user_answerable"] = False
        item["askable"] = False
        item["mandatory"] = False
        item["questionable"] = False
        item["non_eligibility_kind"] = "process"
    # Generic statements are source prose, not questions an applicant can
    # answer. Keep the rule for conservative evaluation, but suppress its
    # conversion into a Yes/No prompt.
    if _NON_QUESTION_RE.search(text):
        item["questionable"] = False

    # A condition about an institution/company/agency is not an individual
    # profile question. It remains in the rule tree, but is only questionnaire
    # eligible when the applicant explicitly uses organisation mode.
    if _ENTITY_RE.search(text) and not re.search(r"\b(?:applicant|candidate|student|individual|beneficiary)\b", text, re.I):
        item["question_audience"] = "organization"
    if re.search(r"\byour (?:organization|organisation|company|institution|laboratory)\b",
                 str(item.get("question") or ""), re.I):
        item["question_audience"] = "organization"

    # Correct common x_cond_* over-extractions that duplicate standard profile
    # facts. Exclude OCI/NRI/foreign/company ownership sentences: those need a
    # scheme-specific rule rather than the simple citizenship flag.
    raw_condition_attr = attr in {"__condition__", "condition", "__unverified__"}
    if (attr.startswith("x_") or raw_condition_attr or attr in _CITIZEN_ATTR_ALIASES or attr in _AGE_ATTR_ALIASES) and not re.search(
            r"\b(?:oci|nri|overseas|foreign|company|organization|institution|proof of)\b", text, re.I):
        if re.fullmatch(
                r"(?:the )?(?:individual applicant|applicant|candidate|student|individual|beneficiary|nominee)\s+"
                r"(?:(?:must|should|shall)\s+be|is)\s+(?:an?\s+)?"
                r"(?:Indian\s+(?:citizen|national)|(?:citizen|national)\s+of\s+India)\s*[.]?",
                text.strip(), re.I):
            item.setdefault("attribute_raw", item.get("attribute"))
            item["attribute"] = "is_citizen"
            item["operator"] = "is_true"
            item["value"] = True
            item["source_normalization"] = "explicit_indian_citizenship_to_profile"
        elif (attr.startswith("x_") or raw_condition_attr or attr in _AGE_ATTR_ALIASES) and _AGE_RE.search(text) and re.search(
                r"\b(?:applicant|candidate|beneficiary|participant)\b", text, re.I):
            # Only normalize simple numeric bounds. Date-specific, role-
            # specific, and otherwise qualified age rules remain custom.
            between = re.search(r"(?:between|from)\s+(\d+)\s*(?:years?)?\s*(?:and|to|-)\s*(\d+)\s*years?", text, re.I)
            minimum = re.search(r"(?:at least|minimum|not less than)\s+(\d+)\s*years?", text, re.I)
            maximum = re.search(r"(?:not more than|maximum|up to)\s+(\d+)\s*years?", text, re.I)
            strict_min = re.search(r"(?:above|older than|more than)\s+(\d+)\s*years?", text, re.I)
            strict_max = re.search(r"(?:under|below|younger than|less than)\s+(\d+)\s*years?", text, re.I)
            parsed = None
            if between:
                parsed = ("between", [int(between.group(1)), int(between.group(2))])
            elif minimum:
                parsed = ("gte", int(minimum.group(1)))
            elif maximum:
                parsed = ("lte", int(maximum.group(1)))
            elif strict_min:
                parsed = ("gt", int(strict_min.group(1)))
            elif strict_max:
                parsed = ("lt", int(strict_max.group(1)))
            # A reference date or relaxation cannot be evaluated using today's
            # age alone. Preserve the scheme-specific predicate in those cases.
            if re.search(r"\b(?:as (?:on|of)|relaxation|relaxed|closing date|last date|"
                         r"application date|born|parent|child|spouse)\b", text, re.I):
                parsed = None
            # Keep compound eligibility intact. Finding an age fragment is
            # insufficient when the sentence also requires employment,
            # qualifications, location, or a category-specific exception.
            remainder = re.sub(r"(?:between|from)\s+\d+\s*(?:years?\s*)?(?:and|to|-)\s*\d+\s*years?", "", text, flags=re.I)
            if re.search(r"\b(?:and|or|with|who|having|except|unless|if|male|female|employed|graduate|farmer)\b", remainder, re.I):
                parsed = None
            if parsed:
                item.setdefault("attribute_raw", item.get("attribute"))
                item["attribute"] = "age"
                item["operator"], item["value"] = parsed
                item["source_normalization"] = "simple_age_condition_to_profile"

    # State aliases are normalized below, after the x_cond branch, so explicit
    # state-residence conditions produced as custom attributes get the same
    # treatment as named residence aliases.
    attr = str(item.get("attribute") or "").strip().lower()
    plain_residence = not re.search(
        r"\b(?:and|or|with|who|not|never|family|household|permanent|domicile|years|months)\b", text, re.I)
    if attr.startswith("x_") and plain_residence and _APPLICANT_RESIDENCE_RE.search(text):
        state_match = _APPLICANT_RESIDENCE_RE.search(text)
        # Boolean custom predicates store True as their value; that is not a
        # state name. Extract and validate the state named in the condition.
        try:
            state_value = A.normalize(A.STATIC["state"], state_match.group(1).strip())
        except (A.InvalidValue, ValueError):
            return item
        if not state_value:
            return item
        item.setdefault("attribute_raw", item.get("attribute"))
        item["attribute"] = "state"
        item["operator"] = "eq"
        item["value"] = state_value
        item["source_normalization"] = "explicit_applicant_residence_to_state"
        return item

    m = _APPLICANT_RESIDENCE_RE.search(text)
    if not m or not plain_residence:
        return item
    if attr not in _STATE_ALIASES or str(item.get("operator") or "").lower() != "eq":
        return item
    state = str(item.get("value") or m.group(1)).strip().lower()
    if not state or len(state) > 40:
        return item
    item.setdefault("attribute_raw", item.get("attribute"))
    item["attribute"] = "state"
    item["value"] = state
    item["source_normalization"] = "explicit_applicant_residence_to_state"
    return item

ROOT = Path(__file__).resolve().parent.parent
ARCHIVE_PATH = ROOT / "data" / "deepseek_extractions.json"
# The corrected, line-by-line verified Karnataka/central deliverable is the
# authoritative source when it is present.  Keep the legacy archive as a
# fallback for schemes outside that deliverable.
_corrected_default = ROOT / "deliverables" / "conditions_final_corrected.json"
if not _corrected_default.exists():
    _corrected_default = ROOT / "conditions_final_corrected.json"
CORRECTED_PATH = Path(__import__("os").environ.get(
    "YM_CORRECTED_CONDITIONS_FILE", str(_corrected_default)
))
QUESTION_MAPPING_PATH = Path(__import__("os").environ.get(
    "YM_BATCH1_QUESTION_MAPPING_FILE",
    str(ROOT / "deliverables" / "question_mappings_batch1.json"),
))
QUESTION_ATTRIBUTE_PATH = Path(__import__("os").environ.get(
    "YM_BATCH1_QUESTION_ATTRIBUTES_FILE",
    str(ROOT / "deliverables" / "question_mappings_batch1.json.attributes.json"),
))
BATCH2_CONDITIONS_PATH = Path(__import__("os").environ.get(
    "YM_BATCH2_CONDITIONS_FILE", str(ROOT / "batch2_v2" / "conditions_final_corrected.json")
))
BATCH2_MAPPING_PATH = Path(__import__("os").environ.get(
    "YM_BATCH2_QUESTION_MAPPING_FILE",
    str(ROOT / "output" / "overnight_dedupe" / "mappings" / "question_mappings_batch2_dedup.json")
))
BATCH1_DEDUP_MAPPING_PATH = Path(__import__("os").environ.get(
    "YM_BATCH1_DEDUP_QUESTION_MAPPING_FILE",
    str(ROOT / "output" / "overnight_dedupe" / "mappings" / "question_mappings_batch1_dedup.json")
))

_lock = threading.Lock()
_cached_signature = None
_cached_payloads: dict[int, dict] = {}
_mapping_cache: dict[str, dict[int, dict[str, dict]]] = {}
_mapping_attribute_cache: dict[str, list] = {}
_mapping_stamps: dict[str, tuple] = {}
_mapping_registry_generation: dict[str, tuple] = {}
_fanout_cache: dict[str, dict[str, list[str]]] = {}
_fanout_attribute_cache: dict[str, list] = {}
_fanout_stamps: dict[str, tuple] = {}


def _question_definition(aid: str, definition: dict) -> dict:
    """Presentation repairs verified against the corresponding source predicate.

    Keep the stored value type and threshold unchanged: these questions collect
    the measured fact, not the numerical minimum written in the scheme.
    """
    corrected = dict(definition)
    if (aid == 'x_committed_investment_at_least_4_times_assistance_sought'
            and corrected.get('data_type') in {'int', 'float'}):
        corrected.update(data_type='float', unit='times',
                         question='How many times the requested assistance is your committed investment? Enter the ratio, for example 4 or 3.5.')
        return corrected
    wording = {
        "x_max_team_members": ("int", "How many members are included in your team nomination?"),
        "x_min_service_years_18": ("int", "How many completed years of service do you have?"),
        "x_info_institution_registered_in_india": ("text", "In which country is your institution registered?"),
        "x_jv_max_members_2": ("int", "How many members are in your Joint Venture?"),
        "x_minimum_value_addition_15_percent": ("int", "What percentage of value addition will your export product achieve?"),
        "x_attendance_percentage_gte_70_for_assessments": ("int", "What percentage of the training sessions have you attended?"),
        "x_attendance_percentage_for_final_trade_test": ("int", "What is your attendance percentage for the trade training?"),
        "x_attendance_80_percent_for_certificate_or_end_of_course_test": ("int", "What percentage of the course classes have you attended?"),
        "x_family_member_annual_income_above_800000": ("int", "What is the highest annual income earned by any one family member, in rupees?"),
        "x_obtained_at_least_50_percent_marks_in_post_graduation": ("int", "What percentage of marks did you obtain in your postgraduate degree?"),
        "x_obtained_at_least_80_percent_marks_in_12th_class_examination": ("int", "What percentage of marks did you obtain in Class 12?"),
        "x_fresh_candidate_age_not_more_than_35_years_on_last_application_date": ("int", "As a fresh candidate, what will your age be on the application deadline?"),
        "x_in_service_candidate_age_not_more_than_40_years_on_last_application_date": ("int", "As an in-service candidate, what will your age be on the application deadline?"),
        "x_fresh_candidate_degree_completed_not_more_than_2_years_before_specified_date": ("int", "How many years before the specified admission date did you complete your qualifying degree?"),
        "x_annual_revenue_inr_lte_50000000": ("int", "What is your company's highest annual revenue in any financial year since incorporation, in rupees?"),
        "x_funds_raised_inr_lte_1000000000": ("int", "How much funding has your startup raised in total, in rupees?"),
        "x_contribution_years_at_least_5": ("int", "For how many years have you made the contributions described for this award?"),
        "x_maritime_areas_count_at_least_2": ("int", "In how many major maritime areas have you made significant contributions?"),
        "x_gap_for_higher_category_award_5_years": ("int", "How many years have passed since you received the lower category award?"),
        "x_not_more_than_1_missing_acr": ("int", "How many Annual Confidential Reports are missing for the review period?"),
        "x_no_average_acr_during_review_period": ("int", "How many Annual Confidential Reports were rated Average during the review period?"),
        "x_at_least_1_acr_after_nic_period_if_applicable": ("int", "How many Annual Confidential Reports are available after the Non-Initiation Certificate period?"),
        "x_not_more_than_3_nominations_group_a_officers": ("int", "How many nominations have been made for you as a Group A officer?"),
        "x_investment_in_electronics_manufacturing_units_at_least_75_percent": ("int", "What percentage of your total investment will be in electronics manufacturing units?"),
        "x_training_program_duration_days_eq_6": ("int", "How many days will the residential training programme run?"),
        "x_training_program_minimum_participants_gte_40": ("int", "How many participants will attend the residential training programme?"),
        "x_scholar_can_spare_about_two_years_for_project_based_on_resources_of_participating_institution": ("int", "How many years can you dedicate to a project using the participating institution's resources?"),
        "x_min_trl_7_for_pilot_application": ("int", "What Technology Readiness Level has your pilot application reached?"),
        "x_max_proposals_per_institute_per_year_2": ("int", "How many proposals will your institute submit in this application year?"),
        "x_time_since_degree_completion_3_years": ("int", "How many years ago did you complete your Master's degree in science?"),
        "x_time_since_degree_completion_2_years": ("int", "How many years ago did you complete your Ph.D. in science?"),
    }
    repair = wording.get(aid)
    if repair and corrected.get("data_type") == repair[0]:
        corrected["question"] = repair[1]
    return corrected


def _mapping_predicate_issue(definition, requirement: dict) -> bool:
    """Reject typed inputs that cannot represent their source comparison.

    A date picker cannot capture 'fresh or in-service', and a number cannot
    capture a yes/no predicate. Retain the source predicate for confirmation
    instead of asking an input that can never settle it.
    """
    if definition is None:
        return False
    if (definition.type == A.TEXT and definition.dynamic and requirement.get('value') is not None
            and requirement.get('operator', 'eq') in {'eq', 'ne', 'neq', 'in', 'not_in', 'gt', 'gte', 'lt', 'lte', 'between'}):
        # These are closed source predicates with no configured vocabulary,
        # not a request for an arbitrary applicant narrative. An applicant
        # should not have to guess a machine's exact category spelling.
        return True
    if definition.type not in {A.DATE, A.INT, A.FLOAT}:
        return False
    operator = requirement.get('operator', 'eq')
    if operator in {'is_true', 'is_false'}:
        return True
    target = requirement.get('value')
    if target is None or operator not in {'eq', 'ne', 'neq', 'in', 'not_in', 'gt', 'gte', 'lt', 'lte', 'between'}:
        return False
    targets = target if isinstance(target, list) else [target]
    try:
        for value in targets:
            A.normalize(definition, value)
    except (A.InvalidValue, ValueError, TypeError):
        return True
    return False


def _repair_negative_question_polarity(item: dict, definition):
    """A Yes to 'Have you NOT received aid?' must not trigger exclusion.

    Convert the contradictory mapped question to an explicit confirmation of
    the negative source requirement. Use a versioned answer contract so old
    answers to the opposite question cannot silently change meaning.
    """
    if (definition is None or definition.type != A.BOOL or item.get('profile_components') or
            item.get('requires_source_clarification') or
            item.get('question_mapping_issue') == 'reviewed_exclusion_question_polarity'):
        return
    fail_yes = ((item.get('operator') == 'is_true' and item.get('negate')) or
                (item.get('operator') == 'is_false' and not item.get('negate')))
    if not fail_yes:
        return
    question = re.split(r'\s+[—–]\s+', definition.question)[0]
    if not re.search(r'\b(?:not|no|without|cannot)\b|\bother than\b', question, re.I):
        return
    criterion = A.condition_text(item.get('description') or '')
    negative_obligation = re.match(
        r'^(?:the )?(?:applicant|candidate|establishment|startup|student|scholar|intern|institute)s? '
        r'(?:(?:must|should|shall) not\b|cannot\b)', criterion, re.I)
    if not negative_obligation:
        return
    source = str(item.get('condition_text') or '')
    if re.search(r'\b(?:except|unless)\b|provided that', source, re.I) and not re.search(
            r'\b(?:except|unless)\b|provided that', criterion, re.I):
        item.update(questionable=False, askable=False, needs_review=True,
                    requires_source_clarification=True,
                    question_mapping_issue='source_exception_missing_from_question_criterion')
        return
    item.update(mapping_requires_condition_confirmation=True, exclusion_form=False,
                condition_answer_semantics='criterion_met_v1',
                condition_question_override=f'Do you meet this requirement? “{criterion}”',
                question_mapping_issue='negative_question_would_reverse_exclusion')


def _load_question_mapping(mapping_path: Path = QUESTION_MAPPING_PATH) -> dict[int, dict[str, dict]]:
    """Load Batch 1's generated question definitions without touching Batch 2.

    The mapping is a derived presentation/runtime artifact: condition trees and
    evidence remain authoritative in the corrected conditions package. Dynamic
    attributes are registered from the companion dictionary so questionnaire
    answers validate and persist using the mapped input type/options.
    """
    global _mapping_cache
    _ensure_reviewed_runtime_attributes()
    cache_key = str(mapping_path)
    try:
        stat = mapping_path.stat()
        stamp = (stat.st_mtime_ns, stat.st_size)
    except OSError:
        return {}
    if cache_key in _mapping_cache and _mapping_stamps.get(cache_key) == stamp:
        # DB refresh replaces the dynamic registry. Mapping definitions are
        # external to the DB and must be restored even on a warm file cache.
        generation = (id(A.REGISTRY), getattr(A.REGISTRY, "_load_generation", 0))
        if _mapping_registry_generation.get(cache_key) != generation:
            A.REGISTRY.add_dynamic_many(a for a in _mapping_attribute_cache.get(cache_key, [])
                                        if A.REGISTRY.get(a.id) is None)
            _mapping_registry_generation[cache_key] = generation
        return _mapping_cache[cache_key]
    try:
        payload = json.loads(mapping_path.read_text(encoding="utf-8-sig"))
        attrs = payload.get("attributes", {})
        derived_attrs = []
        for aid, definition in (attrs or {}).items():
            if not isinstance(definition, dict) or not aid:
                continue
            definition = _question_definition(aid, definition)
            try:
                derived_attrs.append(A.attr_from_definition({"id": aid, **definition}))
            except Exception:
                continue
        A.REGISTRY.add_dynamic_many(a for a in derived_attrs if A.REGISTRY.get(a.id) is None)
        _mapping_attribute_cache[cache_key] = derived_attrs
        _mapping_stamps[cache_key] = stamp
        _mapping_registry_generation[cache_key] = (id(A.REGISTRY), getattr(A.REGISTRY, "_load_generation", 0))
        out = {}
        for scheme in payload.get("schemes", []):
            try:
                sid = int(scheme["scheme_id"])
            except (KeyError, TypeError, ValueError):
                continue
            out[sid] = {str(q.get("requirement_id")): q for q in (scheme.get("questions") or [])
                        if isinstance(q, dict) and q.get("requirement_id")}
        _mapping_cache[cache_key] = out
        return out
    except Exception as exc:
        log.warning("Batch 1 question mappings could not be loaded: %s", exc)
        return {}


def answer_fanout() -> dict[str, list[str]]:
    """Return the verified canonical-to-alias answer map for both batches."""
    out: dict[str, list[str]] = {}
    for path in (BATCH2_MAPPING_PATH, BATCH1_DEDUP_MAPPING_PATH):
        # Register the mapping's dynamic attributes before callers validate
        # fan-out members for persistence.
        _load_question_mapping(path)
        key = str(path)
        try:
            stat = path.stat()
            stamp = (stat.st_mtime_ns, stat.st_size)
        except OSError:
            continue
        if key in _fanout_cache and _fanout_stamps.get(key) == stamp:
            payload = _fanout_cache[key]
            A.REGISTRY.add_dynamic_many(a for a in _fanout_attribute_cache.get(key, [])
                                        if A.REGISTRY.get(a.id) is None)
        else:
            try:
                raw = json.loads(path.read_text(encoding="utf-8-sig"))
                definitions = raw.get("attributes") or {}
                payload = {str(k): [str(x) for x in (v or []) if x]
                           for k, v in (raw.get("answer_fanout") or {}).items()
                           if isinstance(v, list)}
                # Deduplication removes alias definitions from the shipped
                # attribute dictionary. Recreate them as dynamic registry
                # entries using the canonical definition so answer validation
                # and persistence can safely accept either ID.
                alias_attrs = []
                for canonical, aliases in payload.items():
                    base = definitions.get(canonical) or {}
                    if not base:
                        continue
                    for alias in aliases:
                        try:
                            alias_attrs.append(A.attr_from_definition({"id": alias, **base}))
                        except Exception:
                            continue
                _fanout_attribute_cache[key] = alias_attrs
                A.REGISTRY.add_dynamic_many(a for a in alias_attrs if A.REGISTRY.get(a.id) is None)
            except Exception as exc:
                log.warning("Question answer fanout could not be loaded from %s: %s", path, exc)
                payload = {}
            _fanout_cache[key] = payload
            _fanout_stamps[key] = stamp
        # Batch 1 wins when a catalogue attribute appears in both mapping sets.
        for canonical, aliases in payload.items():
            out.setdefault(canonical, [])
            for alias in aliases:
                if alias not in out[canonical]:
                    out[canonical].append(alias)
    return out


def signature() -> tuple:
    """Small index signature; archive edits trigger a scheme-index rebuild."""
    out = []
    for path in (CORRECTED_PATH, ARCHIVE_PATH, QUESTION_MAPPING_PATH, QUESTION_ATTRIBUTE_PATH,
                 BATCH1_DEDUP_MAPPING_PATH, BATCH2_CONDITIONS_PATH, BATCH2_MAPPING_PATH):
        try:
            stat = path.stat()
            out.append((str(path), stat.st_mtime_ns, stat.st_size))
        except OSError:
            out.append((str(path), None, None))
    return tuple(out) if any(x[1] is not None for x in out) else None


def _logic_ids(node) -> list[str]:
    if isinstance(node, str):
        return [node]
    if isinstance(node, dict):
        if isinstance(node.get("req"), str):
            return [node["req"]]
        out = []
        for item in node.get("items") or []:
            out.extend(_logic_ids(item))
        return out
    return []


def _valid_logic(node, requirement_ids: set[str]) -> bool:
    if isinstance(node, str):
        return node in requirement_ids
    if not isinstance(node, dict):
        return False
    if isinstance(node.get("req"), str):
        return node["req"] in requirement_ids
    op, items = node.get("op"), node.get("items")
    return op in ("all", "any") and isinstance(items, list) and all(
        _valid_logic(item, requirement_ids) for item in items
    )


def _normalize_applies_when(value):
    """Convert the deliverable's human context labels to engine-safe scopes.

    The corrected package records context such as ``"enrolment"`` and
    ``"availing_overdraft_facility"`` as prose.  Those are lifecycle labels,
    not profile predicates, so they must not be passed to the three-valued
    evaluator as dictionaries.  Simple numeric predicates are preserved.
    """
    if not isinstance(value, str):
        return value
    text = value.strip()
    if text.casefold() == 'applicant type is individual':
        return {'attribute': 'applies_as_organisation', 'operator': 'is_false'}
    m = re.fullmatch(r"([a-zA-Z_][a-zA-Z0-9_]*)\s*(<=|>=|==|=|<|>)\s*(-?\d+(?:\.\d+)?)", text)
    if m:
        op = {"=": "eq", "==": "eq", "<": "lt", ">": "gt", "<=": "lte", ">=": "gte"}[m.group(2)]
        number = float(m.group(3))
        if number.is_integer():
            number = int(number)
        return {"attribute": m.group(1), "operator": op, "value": number}
    return None


def _apply_reviewed_insurance_phases(sid, name, requirements, logic):
    """Keep enrolment and claim checks distinct for reviewed insurance entries.

    Do not generalize this to welfare applications where 'claim' may itself
    mean the initial application for assistance.
    """
    expected = {2: 'Jeevan Jyoti', 3: 'Suraksha Bima', 15: 'Fasal Bima', 3745: 'Coconut Palm'}
    if sid not in expected or expected[sid].casefold() not in str(name).casefold():
        return logic
    gate_ids = set(_logic_ids(logic))
    phases = set()
    for rid in gate_ids:
        req = requirements.get(rid, {})
        phase = str(req.get('applies_when_text') or '').strip().casefold().replace('enrollment', 'enrolment')
        if (phase in {'enrolment', 'renewal', 'claim'} and not req.get('non_eligibility_kind')
                and req.get('section', 'eligibility') in {'eligibility', 'exclusions'}):
            phases.add(phase)
    if not {'enrolment', 'claim'} <= phases:
        return logic
    aid = f'x_insurance_{sid}_assessment_stage'
    labels = {'enrolment': 'New enrolment', 'renewal': 'Renewal', 'claim': 'Claim under existing cover'}
    stages = [phase for phase in ['enrolment', 'renewal', 'claim'] if phase in phases]
    definition = A.Attr(aid, f'Assessment stage for {name}', A.ENUM,
                        f'Which stage are you checking for {name}?',
                        options=tuple(A.Option(phase, labels[phase]) for phase in stages), dynamic=True)
    _insurance_phase_attributes[aid] = definition
    A.REGISTRY.add_dynamic_many([definition])
    for req in requirements.values():
        phase = str(req.get('applies_when_text') or '').strip().casefold().replace('enrollment', 'enrolment')
        if phase in phases and not req.get('applies_when'):
            req['applies_when'] = {'attribute': aid, 'operator': 'eq', 'value': phase}
            req['source_normalization'] = 'insurance_assessment_stage_from_explicit_source_context'
    rid = '__runtime_insurance_stage__'
    while rid in requirements:
        rid += '_'
    requirements[rid] = {
        'id': rid, 'attribute': aid, 'operator': 'in', 'value': stages, 'mandatory': True,
        'description': f'Choose the assessment stage for {name}', 'section': 'eligibility',
        'source': 'runtime_context', 'kind': 'context', 'subject': 'applicant',
        'user_answerable': True, 'askable': True, 'structured_ids': [],
    }
    return {'op': 'all', 'items': [rid, logic]}


def _activate_alternative_gates(node, requirements, inside_any=False):
    """An alternative need not be compulsory alone, but must still be tested.

    The package's mandatory=False on an OR member means one may use another
    route. The runtime uses mandatory=False to ignore a leaf entirely. Keep
    the OR tree intact and translate that metadata at the import boundary.
    Published preferences and parked non-eligibility prose remain optional.
    """
    if isinstance(node, str) or (isinstance(node, dict) and 'req' in node):
        rid = node if isinstance(node, str) else node['req']
        req = requirements.get(rid, {})
        text = str(req.get('description') or req.get('condition_text') or '')
        preference = (req.get('kind') in {'preference', 'optional', 'recommendation'} or
                      bool(re.search(r'\b(?:preferably|desirable|recommended|preference is given)\b', text, re.I)))
        if (inside_any and req.get('mandatory') is False and not req.get('non_eligibility_kind')
                and req.get('section', 'eligibility') in {'eligibility', 'exclusions'} and not preference):
            req.setdefault('mandatory_original', False)
            req.update(mandatory=True, logic_membership_normalization='alternative_gate_participates_in_or')
        return
    if isinstance(node, dict):
        for child in node.get('items') or []:
            _activate_alternative_gates(child, requirements, inside_any or node.get('op') == 'any')


def _normalize_logic(node, requirements):
    """Lower the package's NOT nodes into requirement negation for ymcore."""
    if isinstance(node, str):
        return node
    if not isinstance(node, dict):
        return node
    op = node.get("op")
    items = node.get("items") or []
    if op in ("all", "any"):
        return {"op": op, "items": [_normalize_logic(x, requirements) for x in items]}
    if op == "not":
        if len(items) == 1 and isinstance(items[0], str) and items[0] in requirements:
            rid = items[0]
            new_id = f"__not__{rid}"
            base = dict(requirements[rid])
            base["id"] = new_id
            base["negate"] = not bool(base.get("negate"))
            requirements[new_id] = base
            return new_id
        # De Morgan's law keeps nested NOT semantics in the evaluator's
        # supported all/any vocabulary.
        if len(items) == 1 and isinstance(items[0], dict) and items[0].get("op") in ("all", "any"):
            source = items[0]
            child_op = "any" if source.get("op") == "all" else "all"
            return {"op": child_op, "items": [
                _normalize_logic({"op": "not", "items": [x]}, requirements)
                for x in (source.get("items") or [])
            ]}
        return {"op": "all", "items": [_normalize_logic(x, requirements) for x in items]}
    return node


def _load_legacy() -> dict[int, dict]:
    global _cached_signature, _cached_payloads
    sig = signature()
    # This function is retained for the older archive format.  The public
    # loader below overlays the corrected deliverable on top of it.
    try:
            if not ARCHIVE_PATH.exists():
                return {}
            archive = json.loads(ARCHIVE_PATH.read_text(encoding="utf-8-sig"))
            rows = archive.get("schemes")
            if not isinstance(rows, list):
                raise ValueError("archive has no schemes list")
            payloads: dict[int, dict] = {}
            duplicates: set[int] = set()
            for row in rows:
                if not isinstance(row, dict):
                    continue
                run = row.get("deepseek_priority_run")
                payload = run.get("extraction") if isinstance(run, dict) else None
                if not isinstance(payload, dict):
                    continue
                if str(payload.get("provider") or "").lower() != "deepseek":
                    continue
                notes = payload.get("notes")
                requirements = payload.get("requirements")
                logic = payload.get("logic")
                try:
                    scheme_id = int(row.get("scheme_id"))
                    payload_id = int(payload.get("scheme_id"))
                except (TypeError, ValueError):
                    continue
                if scheme_id != payload_id or payload.get("status") != "ok":
                    continue
                # Require explicit positive completeness. Do not infer it from status alone.
                if (not isinstance(notes, dict) or notes.get("complete") is not True
                        or notes.get("incomplete_reasons")):
                    continue
                if not isinstance(requirements, dict) or not isinstance(logic, dict):
                    continue
                if any(not isinstance(r, dict) or r.get("id") != rid for rid, r in requirements.items()):
                    continue
                if not isinstance(payload.get("text_hash"), str) or len(payload["text_hash"]) != 64:
                    continue
                if not isinstance(payload.get("review", []), list) or not isinstance(payload.get("documents", []), list):
                    continue
                requirement_ids = set(requirements)
                if not _valid_logic(logic, requirement_ids) or any(
                        rid not in requirements for rid in _logic_ids(logic)):
                    continue
                if scheme_id in payloads:
                    duplicates.add(scheme_id)
                    payloads.pop(scheme_id, None)
                    continue
                if scheme_id in duplicates:
                    continue
                # Apply the same profile/question safeguards to legacy
                # complete records. This keeps older extracted batches from
                # reintroducing x_cond citizenship/age questions or generic
                # benefit/process prompts after the corrected package loads.
                legacy_requirements = {}
                for rid, req in requirements.items():
                    item = dict(req)
                    item.setdefault("description", item.get("condition_text") or item.get("evidence") or str(rid))
                    legacy_requirements[rid] = _normalize_profile_requirement(item)
                payloads[scheme_id] = {
                    "requirements": legacy_requirements,
                    "logic": logic,
                    "documents": payload.get("documents") or [],
                    "review": payload.get("review") or [],
                    "notes": notes,
                    "summary": payload.get("summary") or "",
                    "set_id": f"deepseek-archive:{scheme_id}:{payload['text_hash']}",
                    "status": "ok",
                    "complete": True,
                    "text_hash": payload["text_hash"],
                    "provider": "deepseek",
                    "model": payload.get("model"),
                    "created_at": payload.get("saved_at"),
                }
            return payloads
    except Exception as exc:
        log.warning("DeepSeek extraction archive could not be loaded: %s", exc)
        return {}


def _load_corrected(path: Path = CORRECTED_PATH,
                    mapping_path: Path = BATCH1_DEDUP_MAPPING_PATH,
                    *, provider: str = "corrected_conditions",
                    set_prefix: str = "corrected-conditions") -> dict[int, dict]:
    """Load the final corrected package and normalize it to the engine schema.

    The package deliberately has no provider-specific archive wrapper or live
    text hash.  Its own ``complete`` and ``needs_human_review`` flags are the
    authority: only corrected/conventions-applied records are decisive.  The
    182 records marked for human review are intentionally not returned here;
    the pipeline therefore keeps them conservative (review required).
    """
    try:
        if not path.exists():
            return {}
        rows = json.loads(path.read_text(encoding="utf-8-sig"))
        if not isinstance(rows, list):
            return {}
        question_mapping = _load_question_mapping(mapping_path)
        payloads = {}
        for row in rows:
            if not isinstance(row, dict):
                continue
            if (row.get("complete") is not True and not row.get("needs_human_review")) or \
                    row.get("review_status") not in {"corrected", "conventions_applied", "needs_human_review"}:
                continue
            try:
                sid = int(row["scheme_id"])
            except (KeyError, TypeError, ValueError):
                continue
            reqs = row.get("requirements")
            logic = row.get("logic")
            if not isinstance(reqs, dict):
                continue
            # The two conventions-only infrastructure schemes intentionally
            # have no citizen eligibility tree.
            if logic is None and not reqs:
                logic = {"op": "all", "items": []}
            if not isinstance(logic, dict):
                continue
            normalized = {}
            for rid, req in reqs.items():
                if not isinstance(req, dict):
                    normalized = None
                    break
                item = dict(req)
                item["applies_when_text"] = item.get("applies_when") if isinstance(item.get("applies_when"), str) else None
                item["applies_when"] = _normalize_applies_when(item.get("applies_when"))
                # The final package uses condition_text as its canonical prose;
                # ymcore's evaluator/display contract also requires description.
                item.setdefault("description", item.get("condition_text") or item.get("evidence") or str(rid))
                item.setdefault("id", str(rid))
                item.setdefault("structured_ids", [])
                item.setdefault("source", provider)
                item.setdefault("user_answerable", True)
                item.setdefault("askable", True)
                item.setdefault("acquirable", False)
                item.setdefault("needs_review", False)
                mapped = question_mapping.get(sid, {}).get(str(rid))
                if isinstance(mapped, dict):
                    # Mapping metadata controls wording/input presentation and
                    # the canonical attribute join; source condition/evidence
                    # and eligibility section remain from the corrected rules.
                    if mapped.get("attribute"):
                        item["attribute"] = mapped["attribute"]
                    item["question"] = mapped.get("question") or item.get("question")
                    item["question_label"] = mapped.get("label")
                    item["question_data_type"] = mapped.get("data_type")
                    item["question_options"] = mapped.get("options") or []
                    item["question_gate"] = bool(mapped.get("gate"))
                    # A Yes/No answer cannot be compared with an amount or
                    # arbitrary string. Some shared mapping IDs (stipend_amount
                    # among them) incorrectly attach a Boolean question to a
                    # quantitative source predicate. Ask the complete source
                    # predicate using its own condition key instead of allowing
                    # that incompatible shared answer to decide the rule.
                    if (mapped.get("data_type") == "bool" and
                            item.get("operator") in {"eq", "ne", "gt", "gte", "lt", "lte", "between", "in"} and
                            item.get("value") is not None and
                            not isinstance(item.get("value"), bool)):
                        item["mapping_requires_condition_confirmation"] = True
                        item["question_mapping_issue"] = "boolean_question_for_non_boolean_predicate"
                item = _normalize_profile_requirement(item)
                # Profile normalization may repair the original incompatible
                # value (e.g. citizenship eq 'India' -> is_true). Do not keep
                # forcing a duplicate condition question after that repair.
                if (item.get("mapping_requires_condition_confirmation") and
                        item.get('question_mapping_issue') not in {
                            'reviewed_exclusion_question_polarity', 'reviewed_repeat_grant_exception_polarity'} and
                        (item.get("operator") in {"is_true", "is_false"} or
                         (isinstance(mapped, dict) and item.get('attribute') != mapped.get('attribute')
                          and item.get('attribute') in A.STATIC))):
                    item.pop("mapping_requires_condition_confirmation", None)
                    item.pop("question_mapping_issue", None)
                if isinstance(mapped, dict) and item.get("questionable") is not False:
                    from .logic import compare
                    definition = A.REGISTRY.get(item.get("attribute"))
                    _repair_negative_question_polarity(item, definition)
                    if _mapping_predicate_issue(definition, item):
                        item['mapping_requires_condition_confirmation'] = True
                        item['question_mapping_issue'] = 'typed_question_incompatible_with_source_predicate'
                    offered = ([True, False] if definition and definition.type == A.BOOL else
                               [o.value for o in definition.options] if definition and definition.type == A.ENUM else [])
                    if (definition and definition.type == A.ENUM and definition.options and
                            item.get("operator") in {"eq", "in", "neq", "not_in"}):
                        targets = item.get("value")
                        targets = targets if isinstance(targets, list) else [targets]
                        for target in targets:
                            try:
                                A.normalize(definition, target)
                            except A.InvalidValue:
                                item["question_options_incomplete"] = True
                                break
                    if offered and all(compare(definition, answer, item.get("operator", "eq"),
                                               item.get("value")) is None for answer in offered):
                        # Do not ask a choice question whose entire offered
                        # vocabulary is unusable by its source predicate. This
                        # otherwise leads to a second, verbatim confirmation
                        # immediately after the applicant answers the first.
                        item["mapping_requires_condition_confirmation"] = True
                        item["question_mapping_issue"] = "all_answer_options_undecidable"
                    elif (definition and definition.type == A.ENUM and offered and
                          all(compare(definition, answer, item.get('operator', 'eq'),
                                      item.get('value')) is True for answer in offered)):
                        # A list containing only accepted applicant categories
                        # has no honest answer for someone in none of them.
                        # A known accepted fact still passes; an unknown user
                        # receives a source-level Yes/No confirmation instead
                        # of being forced to select an eligible category.
                        item['question_options_incomplete'] = True
                        item['question_mapping_issue'] = 'no_nonqualifying_answer_option'
                normalized[str(rid)] = item
            if normalized is None:
                continue
            logic = _normalize_logic(logic, normalized)
            logic = _apply_reviewed_insurance_phases(sid, row.get('scheme_name') or row.get('name'), normalized, logic)
            _activate_alternative_gates(logic, normalized)
            review_only = bool(row.get("needs_human_review") or row.get("review_status") == "needs_human_review")
            missing_bounds = []
            unexpanded_rules = []
            for rid in set(_logic_ids(logic)):
                rq = normalized.get(rid, {})
                if rq.get('mandatory', True) and rq.get('requires_source_clarification'):
                    unexpanded_rules.append(rid)
                if (rq.get("mandatory", True) and
                        rq.get("operator") in {"gt", "gte", "lt", "lte", "between"} and
                        rq.get("value") is None):
                    missing_bounds.append(rid)
                    rq.update(questionable=False, askable=False, needs_review=True,
                              question_mapping_issue="source_comparison_bound_missing")
            logic_valid = _valid_logic(logic, set(normalized)) and all(
                rid in normalized for rid in _logic_ids(logic)
            )
            # The corrected package stores section membership as requirement
            # IDs (for example ``["R2", "R3"]``), while the detail API's
            # document-readiness view expects document objects. Resolve those
            # IDs here so a scheme detail request cannot crash on ``str.get``.
            raw_documents = row.get("logic_by_section", {}).get("documents_required", [])
            documents = []
            for doc in raw_documents if isinstance(raw_documents, list) else []:
                if isinstance(doc, str) and doc in normalized:
                    rq = normalized[doc]
                    documents.append({"id": doc, "name": rq.get("description", doc),
                                      "mandatory": rq.get("mandatory_original", rq.get("mandatory", True))})
                elif isinstance(doc, dict):
                    documents.append(doc)
                elif doc is not None:
                    documents.append({"name": str(doc), "mandatory": True})
            payloads[sid] = {
                "scheme_name": row.get("scheme_name") or row.get("name") or "",
                "requirements": normalized,
                # Invalid review-only trees must not crash matching.  They are
                # deliberately left non-decisive and fall back to structured
                # rules in the evaluator until a human repairs the tree.
                "logic": logic if logic_valid else {"op": "all", "items": []},
                "documents": documents,
                "review": [],
                "notes": {"complete": not review_only and not missing_bounds and not unexpanded_rules, "beneficiary_type": row.get("beneficiary_type"),
                          "incomplete_reasons": (["human review required"] if review_only else []) +
                          (["Missing source comparison bounds: " + ", ".join(sorted(missing_bounds))] if missing_bounds else []) +
                          (["Unexpanded rule reference: " + ", ".join(sorted(unexpanded_rules))] if unexpanded_rules else []) +
                          (["invalid logic tree"] if not logic_valid else [])},
                "summary": row.get("scheme_name", ""),
                "set_id": f"{set_prefix}:{sid}",
                "status": "ok",
                "complete": not review_only and logic_valid and not missing_bounds and not unexpanded_rules,
                # None means this independently packaged final set is used for
                # the matching scheme id; the live source hash is still used
                # in the index signature to invalidate cached match runs.
                "text_hash": None,
                "provider": provider,
                "model": row.get("model"),
                "created_at": row.get("ts"),
                "review_required_ka": review_only,
                "scope": row.get("scope"),
            }
        return payloads
    except Exception as exc:
        log.warning("Corrected conditions package could not be loaded: %s", exc)
        return {}


def _load() -> dict[int, dict]:
    global _cached_signature, _cached_payloads
    sig = signature()
    if sig is None:
        return {}
    if sig == _cached_signature:
        _load_question_mapping(BATCH1_DEDUP_MAPPING_PATH)
        _load_question_mapping(BATCH2_MAPPING_PATH)
        return _cached_payloads
    with _lock:
        if sig == _cached_signature:
            return _cached_payloads
        merged = _load_legacy()
        # Batch 2 is loaded first so the independently corrected Batch 1 set
        # remains authoritative for any overlapping catalogue IDs.
        merged.update(_load_corrected(
            BATCH2_CONDITIONS_PATH, BATCH2_MAPPING_PATH,
            provider="corrected_conditions_batch2", set_prefix="corrected-conditions-batch2"))
        merged.update(_load_corrected())
        _cached_payloads, _cached_signature = merged, sig
        return merged


def complete_for(scheme_id: int, text_hash: str) -> Optional[dict]:
    """Return a normalized complete rule set for the scheme.

    Legacy rows require an exact live source hash.  The independently packaged
    corrected set has no legacy hash and is joined by scheme id after its own
    completeness/review gates have passed.
    """
    payload = _load().get(int(scheme_id))
    if payload is None or (payload.get("text_hash") is not None and payload.get("text_hash") != text_hash):
        return None
    return payload
