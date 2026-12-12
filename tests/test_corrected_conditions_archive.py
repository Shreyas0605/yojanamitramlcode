"""Contract tests for the final corrected condition package used by matching."""

from ymcore import deepseek_archive
import pytest


@pytest.mark.parametrize('facts, expected, blocking', [
    ({'is_citizen': True, 'state': 'karnataka'}, 'met', None),
    ({'is_citizen': False, 'state': 'karnataka'}, 'not_met', None),
    ({'is_citizen': True}, 'unknown', 'state'),
    ({'state': 'karnataka'}, 'unknown', 'is_citizen'),
])
def test_compound_citizenship_and_residence_uses_both_profile_facts(facts, expected, blocking):
    from ymcore import logic
    rule = deepseek_archive._normalize_profile_requirement({
        'attribute': 'x_citizen_residing_india', 'operator': 'is_true',
        'description': 'Applicant must be an Indian citizen residing in India.'})
    outcome = logic.evaluate_requirement(rule, lambda aid: (facts.get(aid), aid in facts))
    assert outcome.status == expected
    assert outcome.blocking_attr == blocking


def test_compound_profile_rule_preserves_scope_and_extra_qualifiers():
    from ymcore import logic
    rule = deepseek_archive._normalize_profile_requirement({
        'attribute': 'x_citizen_residing_india', 'operator': 'is_true',
        'description': 'Applicant must be an Indian citizen residing in India.',
        'applies_when': {'attribute': 'is_farmer', 'operator': 'is_true'}})
    outcome = logic.evaluate_requirement(rule, lambda aid: (False, True))
    assert outcome.status == logic.NA
    qualified = deepseek_archive._normalize_profile_requirement({
        'attribute': 'x_citizen_residing_india', 'operator': 'is_true',
        'description': 'Applicant must be an Indian citizen residing in India for five years.'})
    assert 'profile_components' not in qualified


@pytest.mark.parametrize('text', [
    'Family means self, parents and spouse.',
    'Employee means regular/ permanent employees but does not include contractual employees.',
    'Internship award is not a job or assurance of job in Government of India',
    'Internship duration is 2 months from date of joining',
])
def test_policy_definitions_are_preserved_outside_the_eligibility_gate(text):
    rule = deepseek_archive._normalize_profile_requirement({
        'attribute': 'x_definition', 'description': text, 'mandatory': True, 'negate': True})
    assert rule['non_eligibility_kind'] == 'information'
    assert rule['mandatory'] is False and rule['askable'] is False


def test_circular_eligibility_confirmation_requires_source_review():
    rule = deepseek_archive._normalize_profile_requirement({
        'attribute': 'x_eligibility_fulfillment', 'operator': 'is_true',
        'description': 'Those who are not fulfilling the eligibility criteria are excluded.'})
    assert rule['requires_source_clarification'] is True
    assert rule['askable'] is False


@pytest.mark.parametrize('text', [
    'A Screening Committee nominated by the DG, iCED, will scrutinize all applications.',
    'Final selection will be made by a Committee of Senior Officers, including the DG, iCED.',
])
def test_selection_committee_work_is_not_an_applicant_fact(text):
    rule = deepseek_archive._normalize_profile_requirement({
        'attribute': 'x_selection', 'description': text, 'mandatory': True})
    assert rule['non_eligibility_kind'] == 'process'
    assert rule['askable'] is False


@pytest.mark.parametrize('text', [
    'No income ceiling applies for receiving assistance under the scheme.',
    'Fellowship is non-transferable.',
    'Scholarship will terminate at the end of class 10th',
])
def test_scheme_service_properties_do_not_require_personal_confirmation(text):
    rule = deepseek_archive._normalize_profile_requirement({
        'attribute': 'x_scheme_property', 'description': text, 'mandatory': True})
    assert rule['non_eligibility_kind'] == 'information'
    assert rule['mandatory'] is False


def test_residence_in_india_reuses_state_but_retains_a_duration_qualification():
    from ymcore import logic
    rule = deepseek_archive._normalize_profile_requirement({
        'attribute': 'x_resides_india', 'operator': 'is_true',
        'description': 'The applicant must be a resident of India'})
    assert rule['attribute'] == 'state'
    assert logic.evaluate_requirement(rule, lambda aid: ('karnataka', True)).status == logic.MET
    qualified = deepseek_archive._normalize_profile_requirement({
        'attribute': 'x_resides_india', 'operator': 'is_true',
        'description': 'The applicant must be residing in India for five years'})
    assert qualified['attribute'] == 'x_resides_india'


@pytest.mark.parametrize('data_type, operator, target, invalid', [
    ('date', 'in', 'fresh or in-service', True),
    ('date', 'gte', '2026-01-01', False),
    ('int', 'is_true', None, True),
    ('int', 'between', [18, 30], False),
    ('int', 'gte', 'as prescribed', True),
])
def test_typed_mapping_inputs_must_represent_the_source_comparison(data_type, operator, target, invalid):
    from ymcore import attributes as A
    definition = A.Attr('x_test_compatible', 'Test', data_type, 'Test?')
    assert deepseek_archive._mapping_predicate_issue(definition, {
        'operator': operator, 'value': target}) is invalid


@pytest.mark.parametrize('facts, expected', [
    ({'state': 'karnataka', 'district': 'Davanagere'}, 'not_met'),
    ({'state': 'bihar', 'district': 'Purnia'}, 'met'),
    ({'state': 'bihar'}, 'unknown'),
    ({'state': 'karnataka'}, 'not_met'),
])
def test_named_state_district_list_uses_profile_without_reasking(facts, expected):
    from ymcore import logic
    rule = deepseek_archive._normalize_profile_requirement({
        'attribute': 'district', 'operator': 'in', 'value': ['Purnia', 'Katihar'],
        'description': 'Applicant must belong to one of the specified districts of Bihar.',
        'condition_text': 'The applicant should belong to any of the following districts of Bihar: Purnia and Katihar.'})
    outcome = logic.evaluate_requirement(rule, lambda aid: (facts.get(aid), aid in facts))
    assert outcome.status == expected


@pytest.mark.parametrize('months, expected', [(3, 'not_met'), (4, 'met'), (5, 'met')])
def test_retired_teacher_boundary_and_shared_measurement(months, expected):
    from ymcore import logic
    for attr, text, negate in [
        ('x_retired_teacher_served_at_least_four_months_in_calendar_year',
         'Retired teachers who served at least four months of the calendar year up to 30th April in the award year may be considered if they fulfil all other conditions.', False),
        ('x_retired_teacher_served_less_than_four_months_in_calendar_year',
         'Retired teachers who have not served at least four months up to 30th April in the award year are excluded.', True),
    ]:
        rule = deepseek_archive._normalize_profile_requirement({
            'attribute': attr, 'description': text, 'operator': 'lte', 'value': 4,
            'negate': negate, 'applies_when_text': 'applicant is a retired teacher'})
        facts = {'x_retired_school_teacher_award_year': True,
                 'x_retired_teacher_served_at_least_four_months_in_calendar_year': months}
        assert logic.evaluate_requirement(rule, lambda aid: (facts.get(aid), aid in facts)).status == expected
        # A regular teacher is not subjected to this retired-teacher exception.
        facts['x_retired_school_teacher_award_year'] = False
        assert logic.evaluate_requirement(rule, lambda aid: (facts.get(aid), aid in facts)).status == logic.NA
        del facts['x_retired_school_teacher_award_year']
        outcome = logic.evaluate_requirement(rule, lambda aid: (facts.get(aid), aid in facts))
        assert outcome.awaiting_scope and outcome.blocking_attr == 'x_retired_school_teacher_award_year'


def test_high_marks_do_not_establish_the_required_engineering_qualification():
    from ymcore import pipeline, store, attributes as A
    aid = 'x_engineering_graduate_or_equivalent_with_at_least_75_percent_marks_in_qualifying_degree'
    A.REGISTRY.add_dynamic(A.Attr(aid, 'Qualifying marks', A.INT, 'What percentage of marks did you obtain?'))
    rule = deepseek_archive._normalize_profile_requirement({
        'id': 'R1', 'attribute': aid, 'operator': 'gte', 'value': 75,
        'mandatory': True, 'description':
        'Applicant must be an Engineering Graduate or equivalent with at least 75% marks in the qualifying degree'})
    eff = {'requirements': {'R1': rule}, 'logic': {'op': 'all', 'items': ['R1']},
           'reviewed': True, 'complete': True, 'notes': {}}
    entry = pipeline.Entry(999998, 'Engineering qualification', 'Test', '', '', '', set(),
        {'requirements': {}, 'logic': {'op': 'all', 'items': []}}, '', {}, eff)
    facts = {aid: store.Fact(aid, 90, 'explicit')}
    result = pipeline.evaluate_entry(entry, store.Snapshot(0, facts, [], 0))
    assert result['status'] == 'possible'
    assert result['unresolved'][0]['attribute'].startswith('x_cond_')
    # Once the whole qualification is confirmed, the marks-only question is unnecessary.
    cid = result['unresolved'][0]['attribute']
    facts[cid] = store.Fact(cid, True, 'explicit')
    result = pipeline.evaluate_entry(entry, store.Snapshot(0, facts, [], 0))
    assert result['status'] == 'eligible' and not result['unresolved']


@pytest.mark.parametrize('description', ['All farmers are eligible for the scheme',
                                         'All farmers are eligible under the scheme.'])
def test_plain_farmer_category_reuses_the_profile_answer(description):
    rule = deepseek_archive._normalize_profile_requirement({
        'attribute': 'x_all_farmers', 'operator': 'is_true', 'description': description})
    assert rule['attribute'] == 'is_farmer'
    assert rule['operator'] == 'is_true'


def test_farmer_with_crop_and_location_requirements_stays_specific():
    rule = deepseek_archive._normalize_profile_requirement({
        'attribute': 'x_notified_crop_farmer', 'operator': 'is_true',
        'description': 'All farmers growing notified crops in notified areas are eligible'})
    assert rule['attribute'] == 'x_notified_crop_farmer'


@pytest.mark.parametrize('text', [
    'Interns not eligible for any stipend/remuneration/financial assistance.',
    'PRL does not cover medical and transport expenses.'])
def test_no_stipend_and_expense_coverage_disclaimers_are_not_disqualifications(text):
    rule = deepseek_archive._normalize_profile_requirement({
        'attribute': 'x_expense_coverage', 'section': 'exclusions', 'mandatory': True,
        'negate': True, 'description': text})
    assert rule['non_eligibility_kind'] == 'information'
    assert rule['mandatory'] is False and rule['askable'] is False


def test_actual_exclusion_for_receiving_another_stipend_is_preserved():
    rule = deepseek_archive._normalize_profile_requirement({
        'attribute': 'x_other_stipend', 'section': 'exclusions', 'mandatory': True,
        'description': 'Applicants receiving a stipend from another scheme are not eligible.'})
    assert rule['mandatory'] is True and not rule.get('non_eligibility_kind')


@pytest.mark.parametrize('text,kind', [
    ('Anyone can apply for the scheme.', 'information'),
    ('Anyone is eligible to apply under the scheme.', 'information'),
    ('Basic Details of the institute', 'process'),
    ('Consent of all MBIs proposed in DPR', 'document'),
    ('Details of Proposed Activities must be enclosed.', 'document')])
def test_universal_statements_and_form_fields_do_not_ask_yes_no(text, kind):
    req = deepseek_archive._normalize_profile_requirement({
        'attribute': 'x_form_field', 'mandatory': True, 'description': text})
    assert req['non_eligibility_kind'] == kind
    assert req['mandatory'] is False and req['askable'] is False


def test_universal_statement_with_qualification_is_kept():
    req = deepseek_archive._normalize_profile_requirement({
        'attribute': 'x_qualified_person', 'mandatory': True,
        'description': 'Anyone can apply for the scheme if they have a registered business.'})
    assert req['mandatory'] is True and not req.get('non_eligibility_kind')
    assert req.get('questionable') is not False


def test_other_unspecified_conditions_are_not_self_certified_by_yes_no():
    req = deepseek_archive._normalize_profile_requirement({
        'attribute': 'x_other_conditions', 'description': 'Establishment must fulfill other conditions of the scheme',
        'operator': 'is_true', 'mandatory': True})
    assert req['questionable'] is False
    assert req['requires_source_clarification'] is True
    assert req['mandatory'] is True


@pytest.mark.parametrize('description', [
    'Necessary Technical specifications for birds will be issued separately',
    'A list of Low input technology birds is at Annexure VI',
    'Essential requirements of beneficiaries to avail benefit under the submission'])
def test_annexure_descriptions_and_headings_do_not_become_questions(description):
    req = deepseek_archive._normalize_profile_requirement({
        'attribute': 'x_annexure_description', 'description': description, 'mandatory': True})
    assert req['non_eligibility_kind'] == 'information'
    assert req['mandatory'] is False


@pytest.mark.parametrize('organisation,expected,attribute', [
    (None, 'possible', 'applies_as_organisation'),
    (False, 'ineligible', None), (True, 'possible', 'x_college_identity')])
def test_explicit_college_applicant_uses_organization_gateway(organisation, expected, attribute):
    from ymcore import pipeline, store
    req = deepseek_archive._normalize_profile_requirement({
        'id': 'R1', 'attribute': 'x_college_identity', 'operator': 'is_true',
        'description': 'Applicant must be a College', 'mandatory': True})
    eff = {'requirements': {'R1': req}, 'logic': {'op': 'all', 'items': ['R1']},
           'reviewed': True, 'complete': True, 'notes': {}}
    entry = pipeline.Entry(999997, 'College grant', 'Test', '', '', '', set(),
        {'requirements': {}, 'logic': {'op': 'all', 'items': []}}, '', {}, eff)
    from ymcore import attributes as A
    A.REGISTRY.add_dynamic(A.Attr('x_college_identity', 'College applicant', A.BOOL,
                                  'Are you applying as a college?', 'other', dynamic=True))
    facts = {} if organisation is None else {'applies_as_organisation':
        store.Fact('applies_as_organisation', organisation, 'explicit')}
    result = pipeline.evaluate_entry(entry, store.Snapshot(0, facts, [], 0))
    assert result['status'] == expected
    if attribute:
        assert result['unresolved'][0]['attribute'] == attribute
        assert result['unresolved'][0]['askable'] is True


def test_individual_or_institution_route_is_not_forced_to_organization():
    req = deepseek_archive._normalize_profile_requirement({
        'attribute': 'x_route', 'description': 'Applicant must be an individual or a college'})
    assert not req.get('requires_organization_applicant')


@pytest.mark.parametrize('description', [
    'Applicant must be a company registered in India.',
    'Applicant must be an AICTE approved institution.',
    'Applicant must be a central ministry or department, state or union territory government, district, or urban local body.',
])
def test_explicit_institution_applicant_identity_asks_the_shared_role_gateway(description):
    rule = deepseek_archive._normalize_profile_requirement({
        'attribute': 'x_institution_identity', 'description': description})
    assert rule['requires_organization_applicant'] is True
    assert rule['question_audience'] == 'organization'


@pytest.mark.parametrize('description', [
    'Applicant must be studying in an educational institution located near the hostel.',
    'Applicant must be a Khadi artisan or Khadi Institution registered with KVIC or KVIB.',
    'Applicant must be an official of the Central Government/Central autonomous institutions/university.',
])
def test_affiliation_and_mixed_applicant_routes_do_not_require_organization_mode(description):
    rule = deepseek_archive._normalize_profile_requirement({
        'attribute': 'x_affiliation', 'description': description})
    assert not rule.get('requires_organization_applicant')


def test_unrestricted_personal_award_reuses_individual_application_fact():
    from ymcore import logic
    rule = deepseek_archive._normalize_profile_requirement({
        'attribute': 'x_any_individual_from_any_field_of_life', 'operator': 'in',
        'value': 'any individual from any field of life',
        'description': 'Applicant must be any individual from any field of life'})
    assert rule['attribute'] == 'applies_as_organisation'
    assert logic.evaluate_requirement(rule, lambda aid: (False, True)).status == logic.MET
    assert logic.evaluate_requirement(rule, lambda aid: (True, True)).status == logic.NOT_MET


def test_no_bpl_restriction_is_a_note_but_powerloom_occupation_is_still_a_requirement():
    note = deepseek_archive._normalize_profile_requirement({
        'attribute': 'x_bpl_apl_universal_applicability', 'mandatory': True,
        'description': 'Scheme is universally applicable to powerloom workers/weavers irrespective of BPL/APL status.'})
    assert note['non_eligibility_kind'] == 'information'
    occupation = deepseek_archive._normalize_profile_requirement({
        'attribute': 'x_powerloom_worker', 'mandatory': True,
        'description': 'Applicant must be a powerloom worker or weaver.'})
    assert occupation['mandatory'] is True and not occupation.get('non_eligibility_kind')


@pytest.mark.parametrize('dob, expected', [
    ('1976-01-01', 'not_met'), ('1976-01-02', 'met'), ('2004-05-06', 'met'),
])
def test_fixed_reference_age_uses_dob_at_the_correct_historical_boundary(dob, expected):
    from ymcore import logic
    rule = deepseek_archive._normalize_profile_requirement({
        'attribute': 'x_age_below_45_as_of_01_01_2021', 'operator': 'lt', 'value': 45,
        'description': 'Applicant age below 45 years as of 1st January 2021'})
    assert rule['age_reference_date'] == '2021-01-01'
    assert logic.evaluate_requirement(rule, lambda aid: (dob, True)).status == expected
    missing = logic.evaluate_requirement(rule, lambda aid: (None, False))
    assert missing.status == logic.UNKNOWN and missing.blocking_attr == 'date_of_birth'


def test_unstated_application_year_is_not_replaced_by_the_current_year():
    rule = deepseek_archive._normalize_profile_requirement({
        'attribute': 'x_age_internship_year', 'operator': 'lte', 'value': 25,
        'description': 'Applicant age must not exceed 25 years as on 31 December of internship year'})
    assert 'age_reference_date' not in rule


def test_known_citizen_satisfies_citizen_pio_oci_alternative_without_reasking():
    from ymcore import logic
    rule = deepseek_archive._normalize_profile_requirement({
        'attribute': 'x_citizenship_alternatives', 'operator': 'in',
        'value': ['Indian citizen', 'PIO', 'OCI'],
        'description': 'The applicant should be an Indian citizen, Person of Indian Origin (PIO), or Overseas Citizen of India (OCI)'})
    assert logic.evaluate_requirement(rule, lambda aid: (True, aid == 'is_citizen')).status == logic.MET
    assert logic.evaluate_requirement(rule, lambda aid: (False, aid == 'is_citizen')).status == logic.UNKNOWN


def test_all_gender_literal_is_an_unrestricted_note_instead_of_a_question():
    rule = deepseek_archive._normalize_profile_requirement({
        'attribute': 'gender', 'operator': 'in', 'value': ['All'],
        'description': 'Allowed genders: All.'})
    assert rule['non_eligibility_kind'] == 'information'
    assert rule['askable'] is False


def test_individual_citizenship_scope_is_not_applied_to_an_organization():
    from ymcore import logic
    rule = deepseek_archive._normalize_profile_requirement({
        'attribute': 'is_citizen', 'operator': 'eq', 'value': 'India',
        'description': 'Individual applicant must be a citizen of India.',
        'applies_when': deepseek_archive._normalize_applies_when('applicant type is Individual')})
    facts = {'is_citizen': False, 'applies_as_organisation': True}
    assert logic.evaluate_requirement(rule, lambda aid: (facts.get(aid), aid in facts)).status == logic.NA


def test_expanded_four_way_gate_does_not_ask_its_summary_heading_again():
    from ymcore import pipeline
    reqs = {'R1': {'attribute': 'eligibility_criteria_met', 'mandatory': True,
                  'description': 'Applicant must meet at least one of the four eligibility criteria'}}
    for rid, aid in [('R2', 'training_or_experience_or_experts'),
                     ('R3', 'sanctioned_loan_with_bank_guarantee_and_appraisal'),
                     ('R4', 'land_ownership_or_lease'), ('R5', 'kyc_documents')]:
        reqs[rid] = {'attribute': aid, 'mandatory': True}
    effective = {'requirements': reqs, 'logic': {'op': 'all', 'items': [
        'R1', {'op': 'any', 'items': ['R2', 'R3', 'R4', 'R5']}]}}
    pipeline._park_reviewed_expanded_headers(effective)
    assert reqs['R1']['mandatory'] is False and reqs['R1']['askable'] is False
    assert all(reqs[rid]['mandatory'] for rid in ('R2', 'R3', 'R4', 'R5'))
    assert effective['logic']['items'][1] == {'op': 'any', 'items': ['R2', 'R3', 'R4', 'R5']}


def test_unexpanded_criteria_heading_is_not_discarded():
    from ymcore import pipeline
    heading = {'attribute': 'eligibility_criteria_met', 'mandatory': True,
               'description': 'Applicant must meet at least one of the four eligibility criteria'}
    effective = {'requirements': {'R1': heading}, 'logic': {'op': 'all', 'items': ['R1']}}
    pipeline._park_reviewed_expanded_headers(effective)
    assert heading['mandatory'] is True


@pytest.mark.parametrize('qualified_route, expected', [(None, 'ineligible'), ('R4', 'eligible')])
def test_optional_metadata_cannot_disable_every_leaf_of_the_explicit_or_gate(qualified_route, expected):
    from ymcore import pipeline, store, attributes as A
    reqs = {'R1': {'id': 'R1', 'attribute': 'eligibility_criteria_met', 'operator': 'is_true',
                  'mandatory': True, 'description': 'Applicant must meet at least one of the four eligibility criteria'}}
    facts = {}
    for rid, aid in [('R2', 'training_or_experience_or_experts'),
                     ('R3', 'sanctioned_loan_with_bank_guarantee_and_appraisal'),
                     ('R4', 'land_ownership_or_lease'), ('R5', 'kyc_documents')]:
        A.REGISTRY.add_dynamic(A.Attr(aid, aid, A.BOOL, 'Does this condition apply?', dynamic=True))
        reqs[rid] = {'id': rid, 'attribute': aid, 'operator': 'is_true', 'mandatory': False, 'description': aid}
        facts[aid] = store.Fact(aid, rid == qualified_route, 'explicit')
    eff = {'requirements': reqs, 'logic': {'op': 'all', 'items': [
        'R1', {'op': 'any', 'items': ['R2', 'R3', 'R4', 'R5']}]},
        'reviewed': True, 'complete': True, 'notes': {}}
    pipeline._park_reviewed_expanded_headers(eff)
    entry = pipeline.Entry(999996, 'Four alternative routes', 'Test', '', '', '', set(),
        {'requirements': {}, 'logic': {'op': 'all', 'items': []}}, '', {}, eff)
    result = pipeline.evaluate_entry(entry, store.Snapshot(0, facts, [], 0))
    assert result['status'] == expected


@pytest.mark.parametrize('text', [
    'No accommodation will be provided to interns',
    'No TA/DA shall be paid to candidates for attending the personal interview.',
    'IGSTC will not be responsible for the violation of any Rules and regulations by the awardee',
    'Working capital will not be considered for subsidy.',
])
def test_service_disclaimers_do_not_ask_whether_the_applicant_understands_them(text):
    rule = deepseek_archive._normalize_profile_requirement({
        'attribute': 'x_disclaimer', 'description': text, 'mandatory': True})
    assert rule['non_eligibility_kind'] == 'information' and rule['askable'] is False


def test_real_exclusion_for_other_fellowship_is_not_discarded_as_funding_information():
    rule = deepseek_archive._normalize_profile_requirement({
        'attribute': 'x_other_fellowship', 'mandatory': True,
        'description': 'Applicant must not receive another fellowship during the same tenure.'})
    assert rule['mandatory'] is True and not rule.get('non_eligibility_kind')


def test_legacy_display_verification_suffix_does_not_duplicate_a_known_profile_fact():
    text = 'The applicant should be a citizen of India. (to be verified)'
    rule = deepseek_archive._normalize_profile_requirement({
        'attribute': '__unverified__', 'operator': 'is_true', 'description': text,
        'needs_review': True})
    assert rule['attribute'] == 'is_citizen'
    assert rule['needs_review'] is True
    assert rule['description'] == text


@pytest.mark.parametrize('value, expected', [
    ('2023-09-30', False), ('2023-10-01', True), ('2025-09-30', True), ('2025-10-01', False),
])
def test_date_range_question_answer_is_evaluated_at_both_inclusive_boundaries(value, expected):
    from ymcore import logic, attributes as A
    assert logic.compare(A.STATIC['date_of_birth'], value, 'between', ['2023-10-01', '2025-09-30']) is expected


def test_date_membership_and_invalid_ranges_remain_deterministic():
    from ymcore import logic, attributes as A
    attr = A.STATIC['date_of_birth']
    assert logic.compare(attr, '2026-01-01', 'in', ['2026-01-01', '2026-02-01']) is True
    assert logic.compare(attr, '2026-01-01', 'not_in', ['2026-02-01']) is True
    assert logic.compare(attr, '2026-01-01', 'between', ['2026-02-01', '2026-01-01']) is None


def test_dynamic_free_text_does_not_require_guessing_a_closed_category():
    from ymcore import attributes as A
    attr = A.Attr('x_closed_category_as_text', 'Applicant type', A.TEXT, 'What is your applicant type?', dynamic=True)
    assert deepseek_archive._mapping_predicate_issue(attr, {'operator': 'in', 'value': ['college', 'university']})
    assert not deepseek_archive._mapping_predicate_issue(A.STATIC['district'], {'operator': 'in', 'value': ['Davanagere']})


def test_investment_multiple_collects_a_fractional_ratio_instead_of_rupees():
    from ymcore import attributes as A, logic
    aid = 'x_committed_investment_at_least_4_times_assistance_sought'
    definition = deepseek_archive._question_definition(aid, {'data_type': 'int', 'question': 'Investment amount?'})
    attr = A.attr_from_definition({'id': aid, **definition})
    assert attr.type == A.FLOAT and attr.unit == 'times'
    assert A.normalize(attr, '3.5') == 3.5
    assert logic.compare(attr, 3.5, 'gte', 4) is False
    assert logic.compare(attr, 4, 'gte', 4) is True


def test_kisan_credit_card_alternative_routes_are_evaluated_instead_of_ignored():
    payload = deepseek_archive._load_corrected()[1990]
    assert payload['logic']['op'] == 'any'
    for rid in ['R1', 'R2', 'R3']:
        req = payload['requirements'][rid]
        assert req['mandatory'] is True
        assert req['mandatory_original'] is False
        assert req['logic_membership_normalization'] == 'alternative_gate_participates_in_or'


def test_alternative_gate_translation_preserves_optional_preferences_and_and_only_metadata():
    reqs = {
        'R1': {'mandatory': False, 'section': 'eligibility', 'description': 'Applicant is an owner cultivator'},
        'R2': {'mandatory': False, 'section': 'eligibility', 'description': 'Applicant is a tenant farmer'},
        'R3': {'mandatory': False, 'section': 'eligibility', 'description': 'Applicants should preferably have training'},
        'R4': {'mandatory': False, 'section': 'eligibility', 'description': 'An optional service'},
    }
    tree = {'op': 'all', 'items': [{'op': 'any', 'items': ['R1', 'R2', 'R3']}, 'R4']}
    deepseek_archive._activate_alternative_gates(tree, reqs)
    assert reqs['R1']['mandatory'] and reqs['R2']['mandatory']
    assert reqs['R3']['mandatory'] is False and reqs['R4']['mandatory'] is False
    assert tree['items'][0]['op'] == 'any'


def test_kisan_credit_card_stops_asking_other_routes_when_one_route_is_confirmed():
    from ymcore import extraction, pipeline, store
    payload = deepseek_archive._load_corrected()[1990]
    structured = {'requirements': {}, 'logic': {'op': 'all', 'items': []}}
    effective = extraction.combine(structured, payload)
    entry = pipeline.Entry(1990, payload['scheme_name'], 'Agriculture', '', '', '', set(),
                           structured, '', payload, effective)
    unknown = pipeline.evaluate_entry(entry, store.Snapshot(0, {}, [], 0))
    assert unknown['status'] == 'possible'
    assert {u['id'] for u in unknown['unresolved']} == {'R1', 'R2', 'R3'}
    attrs = [payload['requirements'][rid]['attribute'] for rid in ['R1', 'R2', 'R3']]
    facts = {aid: store.Fact(aid, False, 'explicit') for aid in attrs}
    assert pipeline.evaluate_entry(entry, store.Snapshot(0, facts, [], 0))['status'] == 'ineligible'
    facts[attrs[0]] = store.Fact(attrs[0], True, 'explicit')
    matched = pipeline.evaluate_entry(entry, store.Snapshot(0, facts, [], 0))
    assert matched['status'] == 'eligible' and not matched['unresolved']


def test_parked_instructions_are_not_reported_as_unknown_eligibility_conditions():
    from ymcore import pipeline, store
    reqs = {
        'R1': {'id': 'R1', 'description': 'Applicant must be a farmer', 'attribute': 'is_farmer',
               'operator': 'is_true', 'mandatory': True},
        'D1': {'id': 'D1', 'description': 'Upload a photograph', 'attribute': 'x_uploaded_photo',
               'operator': 'is_true', 'mandatory': False, 'non_eligibility_kind': 'document'},
    }
    eff = {'requirements': reqs, 'logic': {'op': 'all', 'items': ['R1']},
           'reviewed': True, 'complete': True, 'notes': {}}
    structured = {'requirements': {}, 'logic': {'op': 'all', 'items': []}}
    entry = pipeline.Entry(999995, 'Farmer aid', 'Test', '', '', '', set(), structured, '', {}, eff)
    facts = {'is_farmer': store.Fact('is_farmer', True, 'explicit')}
    result = pipeline.evaluate_entry(entry, store.Snapshot(0, facts, [], 0), detail=True)
    assert result['status'] == 'eligible' and not result['unresolved']
    document = next(r for r in result['requirements'] if r['id'] == 'D1')
    assert document['status'] == 'na' and document['mandatory'] is False


def test_large_question_bank_preserves_distinct_attributes_without_duplicate_output():
    from ymcore import questionnaire, store, attributes as A
    attrs = [A.Attr(f'x_large_bank_{i}', f'Qualification {i}', A.BOOL,
                    f'Do you hold qualification {i}?', dynamic=True) for i in range(2000)]
    A.REGISTRY.add_dynamic_many(attrs)
    unresolved = [{'scheme_id': i // 20, 'scheme_name': f'Scheme {i // 20}',
                   'attribute': attr.id, 'requirement': {'description': attr.label}}
                  for i, attr in enumerate(attrs)]
    result = questionnaire.build(unresolved, store.Snapshot(0, {}, [], 0))
    assert len(result['questions']) == 2000
    assert len({q['attribute'] for q in result['questions']}) == 2000
    assert result['deferred'] == 0


def test_desw_reuses_education_but_asks_only_the_unanswered_recognition_qualifier():
    from ymcore import extraction, pipeline, store
    payload = deepseek_archive._load_corrected()[2186]
    structured = {'requirements': {}, 'logic': {'op': 'all', 'items': []}}
    entry = pipeline.Entry(2186, payload['scheme_name'], 'Test', '', '', '', set(),
                           structured, '', payload, extraction.combine(structured, payload))
    facts = {'is_citizen': store.Fact('is_citizen', True, 'explicit'),
             'education_level': store.Fact('education_level', 'graduate', 'explicit')}
    result = pipeline.evaluate_entry(entry, store.Snapshot(0, facts, [], 0))
    assert result['status'] == 'possible'
    aid = 'x_desw_qualifying_degree_institution_recognized'
    assert {u['attribute'] for u in result['unresolved']} == {aid}
    facts[aid] = store.Fact(aid, True, 'explicit')
    assert pipeline.evaluate_entry(entry, store.Snapshot(0, facts, [], 0))['status'] == 'eligible'
    facts[aid] = store.Fact(aid, False, 'explicit')
    assert pipeline.evaluate_entry(entry, store.Snapshot(0, facts, [], 0))['status'] == 'ineligible'


def test_indian_institution_workplace_is_not_inferred_from_karnataka_residence():
    from ymcore import logic
    rule = deepseek_archive._normalize_profile_requirement({
        'attribute': 'x_indian_citizen_working_in_indian_institute', 'operator': 'is_true',
        'description': 'Only Indian citizens working in Indian institutes are eligible.'})
    facts = {'is_citizen': True, 'state': 'karnataka'}
    result = logic.evaluate_requirement(rule, lambda aid: (facts.get(aid), aid in facts))
    assert result.status == logic.UNKNOWN
    assert result.blocking_attr == 'x_works_at_an_indian_institution'
    facts['x_works_at_an_indian_institution'] = True
    assert logic.evaluate_requirement(rule, lambda aid: (facts.get(aid), aid in facts)).status == logic.MET


def test_geoscience_question_keeps_both_qualification_and_contributions():
    rule = deepseek_archive._normalize_profile_requirement({
        'attribute': 'x_indian_citizen_and_professionally_qualified_geoscientist_engineer_technologist_or_academician',
        'description': 'Applicant must be an Indian citizen and a professionally qualified geoscientist, engineer, technologist, or academician with significant contributions in relevant fields.'})
    from ymcore import attributes as A
    question = A.REGISTRY.get(rule['profile_components'][1]['attribute']).question
    assert 'qualified' in question and 'significant contributions' in question


def test_match_fingerprint_changes_when_runtime_logic_changes_without_a_new_source_id():
    from ymcore import pipeline
    eff = {'requirements': {'R1': {'attribute': 'age', 'operator': 'gte', 'value': 18}},
           'logic': {'op': 'all', 'items': ['R1']}, 'set_id': 'same-package-id', 'complete': True}
    entry = pipeline.Entry(999994, 'Age gate', 'Test', '', '', '', set(), {}, 'unchanged-text', {}, eff)
    index = pipeline.SchemeIndex()
    index._entries = {entry.id: entry}
    index._recompute_content_sig()
    before = index.signature()
    eff['requirements']['R1']['value'] = 21
    index._recompute_content_sig()
    assert index.signature() != before
    unchanged = index.signature()
    index._recompute_content_sig()
    assert index.signature() == unchanged


def test_match_fingerprint_tracks_the_question_input_definition():
    from ymcore import pipeline, attributes as A
    aid = 'x_fingerprint_definition'
    A.REGISTRY.add_dynamic(A.Attr(aid, 'Amount', A.INT, 'What is the amount?', dynamic=True))
    eff = {'requirements': {'R1': {'attribute': aid, 'operator': 'gte', 'value': 4}},
           'logic': {'op': 'all', 'items': ['R1']}, 'set_id': 'same-package-id', 'complete': True}
    entry = pipeline.Entry(999993, 'Amount gate', 'Test', '', '', '', set(), {}, 'unchanged-text', {}, eff)
    index = pipeline.SchemeIndex()
    index._entries = {entry.id: entry}
    index._recompute_content_sig()
    before = index.signature()
    A.REGISTRY.add_dynamic(A.Attr(aid, 'Ratio', A.FLOAT, 'What is the ratio?', unit='times', dynamic=True))
    index._recompute_content_sig()
    assert index.signature() != before


def test_not_studying_avoids_a_redundant_phd_exclusion_question_without_assuming_the_positive():
    from ymcore import attributes as A, logic
    aid = 'x_current_education_status_pursuing_phd_exclusion'
    A.REGISTRY.add_dynamic(A.Attr(aid, 'Pursuing PhD', A.BOOL, 'Are you currently pursuing a PhD?', dynamic=True))
    rule = deepseek_archive._normalize_profile_requirement({
        'attribute': aid, 'operator': 'is_true', 'negate': True,
        'description': 'Applicant must not be a student pursuing PhD.'})
    facts = {'is_student': False}
    assert logic.evaluate_requirement(rule, lambda key: (facts.get(key), key in facts)).status == logic.MET
    facts['is_student'] = True
    assert logic.evaluate_requirement(rule, lambda key: (facts.get(key), key in facts)).status == logic.UNKNOWN
    facts['is_student'] = False
    facts[aid] = True
    assert logic.evaluate_requirement(rule, lambda key: (facts.get(key), key in facts)).status == logic.NOT_MET


@pytest.mark.parametrize('aid, description, expected_question', [
    ('x_cause_is_accident_natural_causes_or_illness_exclusion',
     'Death or disability must result from an accident; natural causes or illness are excluded',
     'Was the death or disability caused by natural causes or illness?'),
    ('x_cause_is_war_invasion_or_warlike_operations_exclusion',
     'Loss directly or indirectly caused by war, invasion, or warlike operations is excluded',
     'Was the loss directly or indirectly caused by war, invasion or warlike operations?'),
    ('x_was_income_tax_payer', 'Applicant is not, and has not been, an income-tax payer',
     'Are you or have you ever been an income-tax payer?'),
])
def test_reviewed_exclusion_uses_a_fresh_positive_question_with_yes_meaning_excluded(aid, description, expected_question):
    from ymcore import pipeline, questionnaire, store, attributes as A
    A.REGISTRY.add_dynamic(A.Attr(aid, 'Old exclusion', A.BOOL, 'Does the opposite apply?', dynamic=True))
    rule = deepseek_archive._normalize_profile_requirement({
        'id': 'R1', 'attribute': aid, 'description': description, 'condition_text': description,
        'operator': 'is_true', 'negate': True, 'mandatory': True})
    eff = {'requirements': {'R1': rule}, 'logic': {'op': 'all', 'items': ['R1']},
           'reviewed': True, 'complete': True, 'notes': {}}
    structured = {'requirements': {}, 'logic': {'op': 'all', 'items': []}}
    entry = pipeline.Entry(999992, 'Exclusion direction', 'Test', '', '', '', set(), structured, '', {}, eff)
    facts = {aid: store.Fact(aid, True, 'explicit')}
    snap = store.Snapshot(0, facts, [], 0)
    result = pipeline.evaluate_entry(entry, snap)
    assert result['status'] == 'possible'  # old opposite-polarity answer is not reused
    question = questionnaire.build(pipeline._unresolved_items({'possible': [result]}), snap)['questions'][0]
    assert question['text'] == expected_question
    assert question['source_condition_text'] == description
    cid = question['attribute']
    assert cid != aid
    facts[cid] = store.Fact(cid, True, 'explicit')
    assert pipeline.evaluate_entry(entry, store.Snapshot(0, facts, [], 0))['status'] == 'ineligible'
    facts[cid] = store.Fact(cid, False, 'explicit')
    assert pipeline.evaluate_entry(entry, store.Snapshot(0, facts, [], 0))['status'] == 'eligible'


def test_unresolved_legal_exception_cannot_be_certified_by_a_saved_yes_no_answer():
    from ymcore import logic
    aid = 'x_cause_is_suicide_exclusion'
    rule = deepseek_archive._normalize_profile_requirement({
        'attribute': aid, 'operator': 'is_true', 'negate': True,
        'description': 'Death arising from suicide is excluded',
        'condition_text': 'Death arising from suicide is generally excluded, except where it may be covered by law.'})
    assert rule['requires_source_clarification'] and rule['askable'] is False
    for value in [True, False]:
        assert logic.evaluate_requirement(rule, lambda key: (value, True)).status == logic.UNKNOWN


def test_yes_to_negative_aid_question_confirms_compliance_instead_of_triggering_exclusion():
    from ymcore import pipeline, store, attributes as A
    aid = 'x_not_availed_grant_last_3_years'
    definition = A.Attr(aid, 'Prior grant', A.BOOL,
                        'Have you not availed the grant under this scheme during the last three years?', dynamic=True)
    A.REGISTRY.add_dynamic(definition)
    rule = {'id': 'R1', 'attribute': aid, 'operator': 'is_true', 'negate': True, 'mandatory': True,
            'description': 'Applicant must not have availed the grant under this scheme during the last three years.',
            'condition_text': 'Applicant must not have availed the grant under this scheme during the last three years.'}
    old_key = pipeline.condition_key(rule)
    deepseek_archive._repair_negative_question_polarity(rule, definition)
    assert rule['condition_answer_semantics'] == 'criterion_met_v1'
    cid = pipeline.condition_key(rule)
    assert cid != old_key
    eff = {'requirements': {'R1': rule}, 'logic': {'op': 'all', 'items': ['R1']},
           'reviewed': True, 'complete': True, 'notes': {}}
    entry = pipeline.Entry(999991, 'Prior aid exclusion', 'Test', '', '', '', set(), {}, '', {}, eff)
    for answer, expected in [(True, 'eligible'), (False, 'ineligible')]:
        facts = {cid: store.Fact(cid, answer, 'explicit')}
        assert pipeline.evaluate_entry(entry, store.Snapshot(0, facts, [], 0))['status'] == expected


def test_positive_exclusion_question_is_not_reversed_by_a_negative_attribute_label():
    from ymcore import attributes as A
    definition = A.Attr('x_no_prior_aid', 'No prior aid', A.BOOL,
                        'Have you already received aid? — No Prior Aid', dynamic=True)
    rule = {'attribute': definition.id, 'operator': 'is_true', 'negate': True,
            'description': 'Applicant must not have received aid.'}
    deepseek_archive._repair_negative_question_polarity(rule, definition)
    assert not rule.get('mapping_requires_condition_confirmation')


def test_no_disability_fact_settles_absence_but_disability_does_not_imply_trade_incapability():
    from ymcore import logic, attributes as A
    aid = 'x_no_physical_disability_preventing_trade'
    A.REGISTRY.add_dynamic(A.Attr(aid, 'Disability prevents trade', A.BOOL,
                                  'Do you not have a disability that prevents the trade?', dynamic=True))
    rule = deepseek_archive._normalize_profile_requirement({
        'attribute': aid, 'operator': 'is_true', 'negate': True,
        'description': 'Applicant must not have any physical disabilities that would prevent them from performing the trade activities'})
    facts = {'is_disabled': False}
    assert logic.evaluate_requirement(rule, lambda key: (facts.get(key), key in facts)).status == logic.MET
    facts['is_disabled'] = True
    assert logic.evaluate_requirement(rule, lambda key: (facts.get(key), key in facts)).status == logic.UNKNOWN


def test_organization_only_scheme_waits_for_role_before_asking_institute_metrics():
    from ymcore import pipeline, questionnaire, store, attributes as A
    identity = deepseek_archive._normalize_profile_requirement({
        'id': 'R1', 'attribute': 'x_context_institute_identity', 'operator': 'is_true', 'mandatory': True,
        'description': 'Applicant must be an AICTE approved institution.'})
    metric = {'id': 'R2', 'attribute': 'x_context_admission_percentage', 'operator': 'gte',
              'value': 50, 'mandatory': True, 'description': 'Admission percentage must be at least 50%'}
    A.REGISTRY.add_dynamic_many([
        A.Attr(identity['attribute'], 'Approved institute', A.BOOL, 'Are you an AICTE approved institute?', dynamic=True),
        A.Attr(metric['attribute'], 'Admission percentage', A.FLOAT, 'What is the admission percentage?', dynamic=True)])
    eff = {'requirements': {'R1': identity, 'R2': metric}, 'logic': {'op': 'all', 'items': ['R1', 'R2']},
           'reviewed': True, 'complete': True, 'notes': {}}
    pipeline._set_required_organization_context(eff)
    entry = pipeline.Entry(999990, 'Institution grant', 'Test', '', '', '', set(), {}, '', {}, eff)
    snap = store.Snapshot(0, {}, [], 0)
    result = pipeline.evaluate_entry(entry, snap)
    questions = questionnaire.build(pipeline._unresolved_items({'possible': [result]}), snap)['questions']
    assert [q['attribute'] for q in questions] == ['applies_as_organisation']
    facts = {'applies_as_organisation': store.Fact('applies_as_organisation', True, 'explicit'),
             identity['attribute']: store.Fact(identity['attribute'], True, 'explicit')}
    snap = store.Snapshot(0, facts, [], 0)
    result = pipeline.evaluate_entry(entry, snap)
    questions = questionnaire.build(pipeline._unresolved_items({'possible': [result]}), snap)['questions']
    assert [q['attribute'] for q in questions] == [metric['attribute']]


def test_individual_alternative_does_not_hide_questions_behind_organization_mode():
    from ymcore import pipeline
    reqs = {'R1': {'attribute': 'x_org_route', 'requires_organization_applicant': True, 'mandatory': True},
            'R2': {'attribute': 'x_individual_route', 'mandatory': True},
            'R3': {'attribute': 'x_shared_detail', 'mandatory': True}}
    eff = {'requirements': reqs, 'logic': {'op': 'all', 'items': [
        {'op': 'any', 'items': ['R1', 'R2']}, 'R3']}}
    pipeline._set_required_organization_context(eff)
    assert not reqs['R3'].get('question_audience')


def test_insurance_stage_selects_claim_questions_without_asking_them_during_enrolment():
    from ymcore import pipeline, questionnaire, store, attributes as A
    reqs = {
        'E': {'id': 'E', 'attribute': 'age', 'operator': 'gte', 'value': 18, 'mandatory': True,
              'description': 'Age must be at least 18', 'section': 'eligibility', 'applies_when_text': 'enrolment'},
        'C': {'id': 'C', 'attribute': 'x_phase_loss_happened', 'operator': 'is_true', 'mandatory': True,
              'description': 'An insured loss must have occurred', 'section': 'eligibility', 'applies_when_text': 'claim'},
    }
    A.REGISTRY.add_dynamic(A.Attr('x_phase_loss_happened', 'Insured loss occurred', A.BOOL,
                                 'Has the insured loss occurred?', dynamic=True))
    tree = deepseek_archive._apply_reviewed_insurance_phases(3, 'Pradhan Mantri Suraksha Bima Yojana', reqs,
                                                           {'op': 'all', 'items': ['E', 'C']})
    eff = {'requirements': reqs, 'logic': tree, 'complete': True, 'reviewed': True, 'notes': {}}
    entry = pipeline.Entry(3, 'Insurance stage fixture', 'Test', '', '', '', set(), {}, '', {}, eff)
    facts = {'age': store.Fact('age', 23, 'explicit')}
    snap = store.Snapshot(0, facts, [], 0)
    result = pipeline.evaluate_entry(entry, snap)
    questions = questionnaire.build(pipeline._unresolved_items({'possible': [result]}), snap)['questions']
    aid = 'x_insurance_3_assessment_stage'
    assert [q['attribute'] for q in questions] == [aid]
    facts[aid] = store.Fact(aid, 'enrolment', 'explicit')
    result = pipeline.evaluate_entry(entry, store.Snapshot(0, facts, [], 0))
    assert result['status'] == 'eligible' and not result['unresolved']
    facts[aid] = store.Fact(aid, 'claim', 'explicit')
    result = pipeline.evaluate_entry(entry, store.Snapshot(0, facts, [], 0))
    assert result['status'] == 'possible'
    assert {u['attribute'] for u in result['unresolved']} == {'x_phase_loss_happened'}


def test_insurance_phase_inference_does_not_turn_welfare_claims_into_an_optional_branch():
    reqs = {'E': {'section': 'eligibility', 'applies_when_text': 'enrolment'},
            'C': {'section': 'eligibility', 'applies_when_text': 'claim'}}
    tree = {'op': 'all', 'items': ['E', 'C']}
    assert deepseek_archive._apply_reviewed_insurance_phases(999998, 'Welfare benefit', reqs, tree) == tree
    assert not any(r.get('applies_when') for r in reqs.values())


def test_same_purpose_and_this_scheme_answers_are_not_reused_for_another_scheme():
    from ymcore import pipeline
    first = {'condition_text': 'Applicant must not have availed aid under this scheme for the same purpose',
             '_question_scheme_id': 100}
    second = {**first, '_question_scheme_id': 200}
    assert pipeline.condition_key(first) != pipeline.condition_key(second)
    shared = {'condition_text': 'Applicant must be a citizen of India', '_question_scheme_id': 100}
    assert pipeline.condition_key(shared) == pipeline.condition_key({**shared, '_question_scheme_id': 200})


def test_repeat_grant_question_preserves_the_experimental_theatre_exception():
    rule = deepseek_archive._normalize_profile_requirement({
        'attribute': 'no_second_grant_before_completion', 'operator': 'is_true', 'negate': True,
        'description': 'An organization that has availed of a grant for its building project under this scheme will not be eligible for a second grant before completion, except where the second grant is for a Studio Theatre (or Experimental Theatre) and the organization has not defaulted on the ongoing project.'})
    assert rule['condition_answer_semantics'] == 'criterion_met_v1'
    question = rule['condition_question_override']
    assert 'Experimental Theatre' in question and 'no default' in question and 'earlier project is complete' in question


def test_imported_dynamic_email_does_not_turn_a_reserved_account_field_into_an_answer(ctx, monkeypatch):
    import uuid
    from ymcore import pipeline, attributes as A
    from ymcore.models import M
    user = M.User(name='Reserved field test', email=f'{uuid.uuid4().hex}@example.com', password_hash='test')
    M.db.session.add(user)
    M.db.session.commit()
    original_email = user.email
    A.REGISTRY.add_dynamic(A.Attr('email', 'Email', A.TEXT, 'What is your email?', dynamic=True))
    captured = {}

    def capture(user, values, **kwargs):
        captured.update(values)
        return {'changed': [], 'confirmed': []}

    monkeypatch.setattr(pipeline, 'submit_answers', capture)
    save_legacy_answers = ctx.view_functions['submit_question_answer'].__globals__['_ym_save_legacy_answers']
    _, unmapped = save_legacy_answers(user, [{'field': 'email', 'value': 'attacker@example.com'}])
    assert unmapped == ['email'] and captured == {}
    assert user.email == original_email


def test_conflicting_polarities_on_identical_source_exclusion_share_one_reviewed_answer():
    from ymcore import pipeline
    text = 'Department wise nomination is not acceptable.'
    rules = []
    for operator in ['is_true', 'is_false']:
        rules.append(deepseek_archive._normalize_profile_requirement({
            'attribute': 'x_department_wise_nomination_not_acceptable',
            'operator': operator, 'negate': True, 'description': text, 'condition_text': text}))
    assert all(rule['mapping_requires_condition_confirmation'] for rule in rules)
    assert all(rule['condition_question_override'] == 'Is this a department-wise nomination?' for rule in rules)
    assert pipeline.condition_key(rules[0]) == pipeline.condition_key(rules[1])


def test_deferred_organization_questions_have_a_visible_parent_context_question():
    from ymcore import questionnaire, store
    items = [{'scheme_id': 1, 'scheme_name': 'Institution grant', 'attribute': 'x_unknown_institution_detail',
              'requirement': {'description': 'Institution detail', 'askable': False,
                              'question_audience': 'organization', 'audience_deferred': True}}]
    questions = questionnaire.build(items, store.Snapshot(0, {}, [], 0))['questions']
    assert [q['attribute'] for q in questions] == ['applies_as_organisation']
    assert questions[0]['scheme_count'] == 1
    facts = {'applies_as_organisation': store.Fact('applies_as_organisation', False, 'explicit')}
    assert questionnaire.build(items, store.Snapshot(0, facts, [], 0))['questions'] == []


@pytest.mark.parametrize('aid,expected', [
    ('x_jv_max_members_2', 'How many members are in your Joint Venture?'),
    ('x_minimum_value_addition_15_percent', 'What percentage of value addition will your export product achieve?')])
def test_questions_collect_applicant_measurement_instead_of_scheme_limit(aid, expected):
    result = deepseek_archive._question_definition(aid, {'data_type': 'int', 'question': 'What is the minimum or maximum?'})
    assert result['question'] == expected


@pytest.mark.parametrize('text,kind', [
    ('The Applicant Agency shall comply with the following conditions', 'information'),
    ('A list of eligible machines is updated every year on April 1st by the Textile Commissioner.', 'information'),
    ('The purchase date is determined by the commercial invoice date.', 'information'),
    ('The State Government has to forward the proposal in the prescribed Proforma within 60 days of submission.', 'process'),
])
def test_policy_descriptions_and_agency_workflow_are_not_applicant_questions(text, kind):
    result = deepseek_archive._normalize_profile_requirement({
        'attribute': 'x_policy_prose', 'mandatory': True, 'description': text})
    assert result['non_eligibility_kind'] == kind
    assert result['mandatory'] is False and result['questionable'] is False


def test_applicant_purchase_deadline_is_retained():
    result = deepseek_archive._normalize_profile_requirement({
        'attribute': 'x_purchase_before_deadline', 'mandatory': True,
        'description': 'Applicant must purchase the machine before the specified deadline.'})
    assert result['mandatory'] is True and not result.get('non_eligibility_kind')


def test_reused_offline_attribute_keeps_proposed_alias_after_db_reload(ctx):
    import uuid
    from ymcore import attributes as A, extraction, store
    from ymcore.models import M
    suffix = uuid.uuid4().hex[:10]
    canonical, proposed = 'x_canonical_' + suffix, 'x_proposed_' + suffix
    label, question = 'Completed testing service ' + suffix, 'How many completed testing service years ' + suffix + '?'
    A.REGISTRY.add_dynamic(A.Attr(canonical, label, A.INT, question, 'other', dynamic=True))
    new = extraction.NewAttribute(label=label, data_type='int', question=question)
    assert extraction.register_dynamic_attribute(proposed, new, None) == canonical
    M.db.session.commit()
    store.refresh_registry(force=True)
    normalized, errors = store.validate_values({proposed: 12})
    assert not errors
    assert normalized == {canonical: 12}


def test_matching_labels_do_not_merge_different_units_or_question_polarity():
    from ymcore import attributes as A, extraction
    attr = A.Attr('x_audit_polarity', 'Has prior grant', A.BOOL, 'Have you received a prior grant?', 'other', dynamic=True)
    new = extraction.NewAttribute(label='Has prior grant', data_type='bool', question='Have you never received a prior grant?')
    assert extraction._same_attribute_definition(attr, new) is False
    numeric = A.Attr('x_audit_area', 'Owned land area', A.FLOAT, 'How much land do you own?', 'other', unit='acres', dynamic=True)
    proposed = extraction.NewAttribute(label='Owned land area', data_type='float', question='How much land do you own?', unit='hectares')
    assert extraction._same_attribute_definition(numeric, proposed) is False


def test_incomplete_dropdown_only_falls_back_when_requirement_is_unknown():
    from ymcore import pipeline, store
    from ymcore.logic import ReqOutcome, UNKNOWN, MET
    req = {'attribute': 'x_registration_act', 'operator': 'in',
           'value': ['Companies Act, 1956', 'Limited Liability Partnership Act, 2008'],
           'description': 'Registered under Companies Act or LLP Act', 'question_options_incomplete': True}
    snap = store.Snapshot(0, {}, [], 0)
    assert pipeline._needs_condition_question(req, ReqOutcome(UNKNOWN), snap) is True
    assert pipeline._needs_condition_question(req, ReqOutcome(MET), snap) is False


def test_unusable_choice_mapping_is_detected_before_question_is_asked(tmp_path):
    import json
    source, mapping = tmp_path / 'rules.json', tmp_path / 'mapping.json'
    aid = 'x_audit_unusable_choice'
    source.write_text(json.dumps([{'scheme_id': 999998, 'scheme_name': 'Audit fixture',
        'complete': True, 'review_status': 'corrected', 'requirements': {'R1': {
            'attribute': aid, 'operator': 'in', 'value': ['registered co-operative societies'],
            'condition_text': 'Registered co-operative societies are eligible', 'mandatory': True}},
        'logic': {'op': 'all', 'items': ['R1']}}]), encoding='utf-8')
    mapping.write_text(json.dumps({'attributes': {aid: {'data_type': 'enum',
        'question': 'Which entity type?', 'options': ['cooperative']}}, 'schemes': [{
            'scheme_id': 999998, 'questions': [{'requirement_id': 'R1', 'attribute': aid,
                'data_type': 'enum', 'question': 'Which entity type?', 'options': ['cooperative']}]}]}), encoding='utf-8')
    rule = deepseek_archive._load_corrected(source, mapping)[999998]['requirements']['R1']
    assert rule['mapping_requires_condition_confirmation'] is True
    assert rule['question_mapping_issue'] == 'all_answer_options_undecidable'
    assert rule['value'] == ['registered co-operative societies']


def test_dropdown_of_only_accepted_categories_does_not_force_a_false_answer(tmp_path):
    import json
    source, mapping = tmp_path / 'rules.json', tmp_path / 'mapping.json'
    aid = 'x_audit_accepted_only_categories'
    source.write_text(json.dumps([{'scheme_id': 999998, 'scheme_name': 'Audit fixture',
        'complete': True, 'review_status': 'corrected', 'requirements': {'R1': {
            'attribute': aid, 'operator': 'in', 'value': ['Micro', 'Small'],
            'condition_text': 'Applicant must be a Micro or Small Enterprise', 'mandatory': True}},
        'logic': {'op': 'all', 'items': ['R1']}}]), encoding='utf-8')
    mapping.write_text(json.dumps({'attributes': {aid: {'data_type': 'enum',
        'question': 'Which enterprise type?', 'options': ['Micro', 'Small']}}, 'schemes': [{
            'scheme_id': 999998, 'questions': [{'requirement_id': 'R1', 'attribute': aid,
                'data_type': 'enum', 'question': 'Which enterprise type?', 'options': ['Micro', 'Small']}]}]}), encoding='utf-8')
    rule = deepseek_archive._load_corrected(source, mapping)[999998]['requirements']['R1']
    assert rule['question_options_incomplete'] is True
    assert rule['question_mapping_issue'] == 'no_nonqualifying_answer_option'


@pytest.mark.parametrize("target", ['["Micro", "Small"]', 'Micro, Small'])
def test_encoded_option_list_is_evaluable_without_a_second_question(target):
    from ymcore import attributes as A, logic
    rule = deepseek_archive._normalize_profile_requirement({
        'attribute': 'enterprise_type', 'operator': 'in', 'value': target,
        'question_options': ['Micro', 'Small'], 'description': 'Applicant must be a Micro or Small Enterprise'})
    attr = A.attr_from_definition({'id': 'enterprise_type', 'data_type': 'enum', 'options': ['Micro', 'Small']})
    assert rule['value'] == ['Micro', 'Small']
    assert logic.compare(attr, 'Micro', rule['operator'], rule['value']) is True


def test_comma_inside_one_option_is_not_split():
    rule = deepseek_archive._normalize_profile_requirement({
        'attribute': 'x_route', 'operator': 'in', 'value': 'company, society',
        'question_options': ['company, society', 'individual'], 'description': 'Eligible route'})
    assert rule['value'] == 'company, society'


def test_registered_subjective_question_keeps_natural_wording_and_attribute():
    from ymcore import attributes as A, pipeline, store
    from ymcore.logic import ReqOutcome, UNKNOWN
    aid = 'x_audit_willing_to_train'
    question = 'Are you willing to attend the training?'
    A.REGISTRY.add_dynamic(A.Attr(aid, 'Training willingness', A.BOOL, question, 'other', dynamic=True))
    req = {'attribute': aid, 'nature': 'subjective', 'operator': 'is_true',
           'question': question, 'user_answerable': True}
    assert pipeline._needs_condition_question(req, ReqOutcome(UNKNOWN, [aid], aid), store.Snapshot(0, {}, [], 0)) is False
    # Unmapped subjective prose retains the established confirmation path.
    req.pop('question')
    assert pipeline._needs_condition_question(req, ReqOutcome(UNKNOWN, [aid], aid), store.Snapshot(0, {}, [], 0)) is True


def test_fanout_aliases_survive_registry_refresh(tmp_path, monkeypatch):
    import json
    from ymcore import attributes as A
    path = tmp_path / 'fanout.json'
    path.write_text(json.dumps({'attributes': {'x_test_canonical': {
        'data_type': 'enum', 'question': 'Which category?', 'options': ['Micro', 'Small']}},
        'schemes': [], 'answer_fanout': {'x_test_canonical': ['x_test_alias']}}), encoding='utf-8')
    monkeypatch.setattr(A, 'REGISTRY', A.Registry())
    monkeypatch.setattr(deepseek_archive, 'BATCH1_DEDUP_MAPPING_PATH', path)
    monkeypatch.setattr(deepseek_archive, 'BATCH2_MAPPING_PATH', path)
    deepseek_archive.answer_fanout()
    assert A.REGISTRY.get('x_test_alias') is not None
    A.REGISTRY.load_dynamic([])
    deepseek_archive.answer_fanout()
    assert A.normalize(A.REGISTRY.get('x_test_alias'), 'Small') == 'Small'


def test_primitive_enum_options_survive_mapping_to_question_and_evaluation():
    from ymcore import attributes as A, questionnaire, logic
    attr = A.attr_from_definition({"id": "x_test_enterprise", "data_type": "enum",
                                  "question": "What is your enterprise category?", "options": ["Micro", "Small"]})
    q = questionnaire.question_for(attr)
    assert q["input"] == "choice"
    assert q["options"] == [{"value": "Micro", "label": "Micro"}, {"value": "Small", "label": "Small"}]
    value = A.normalize(attr, "Micro")
    assert logic.compare(attr, value, "in", ["Micro", "Small"]) is True


def test_mixed_option_shapes_and_labels_are_preserved():
    from ymcore import attributes as A
    attr = A.attr_from_definition({"id": "x_test_mixed_options", "data_type": "enum",
        "options": ["first", 2, {"value": "third", "label": "Third option", "synonyms": ["three"]}]})
    assert [o.value for o in attr.options] == ["first", "2", "third"]
    assert A.normalize(attr, "three") == "third"


def test_cached_mapping_restores_definitions_after_registry_refresh(tmp_path, monkeypatch):
    import json
    from ymcore import attributes as A
    mapping = tmp_path / 'mapping.json'
    mapping.write_text(json.dumps({'attributes': {'x_refresh_test': {
        'data_type': 'bool', 'question': 'Do you hold the required licence?'}}, 'schemes': []}), encoding='utf-8')
    monkeypatch.setattr(A, 'REGISTRY', A.Registry())
    deepseek_archive._load_question_mapping(mapping)
    assert A.REGISTRY.get('x_refresh_test') is not None
    A.REGISTRY.load_dynamic([])
    assert A.REGISTRY.get('x_refresh_test') is None
    deepseek_archive._load_question_mapping(mapping)
    assert A.REGISTRY.get('x_refresh_test').question == 'Do you hold the required licence?'


@pytest.mark.parametrize("force", [False, True])
def test_conditional_confirmation_cannot_bypass_unknown_branch(force):
    from ymcore import pipeline, store
    req = {"id": "R1", "attribute": "__condition__", "operator": "is_true",
           "description": "Student must hold the course-specific admission letter", "mandatory": True,
           "mapping_requires_condition_confirmation": force,
           "applies_when": {"attribute": "is_student", "operator": "is_true", "value": None}}
    eff = {"requirements": {"R1": req}, "logic": {"op": "all", "items": ["R1"]},
           "reviewed": True, "complete": True, "notes": {}}
    entry = pipeline.Entry(999999, "Test grant", "Test", "", "", "", set(),
                           {"requirements": {}, "logic": {"op": "all", "items": []}}, "", {}, eff)
    cid = pipeline.condition_key(req)
    snap = store.Snapshot(0, {cid: store.Fact(cid, True, "explicit")}, [], 0)
    result = pipeline.evaluate_entry(entry, snap)
    assert result["status"] == "possible"
    assert result["unresolved"][0]["attribute"] == "is_student"


@pytest.mark.parametrize("attribute,text", [
    ("x_citizen_land", "The applicant must be a citizen of India and own agricultural land"),
    ("x_residence_land", "Applicant must be a resident of Karnataka and be landless"),
    ("x_residence_duration", "Applicant must be a resident of Karnataka for 10 years"),
    ("x_residence_negative", "Applicant must not be a resident of Karnataka"),
    ("x_age_employment", "The applicant should be at least 18 years of age and be unemployed"),
])
def test_profile_normalization_does_not_erase_extra_requirements(attribute, text):
    rule = deepseek_archive._normalize_profile_requirement({
        "attribute": attribute, "operator": "is_true", "value": True, "description": text})
    assert rule["attribute"] == attribute


def test_numeric_wording_collects_actual_fact_without_changing_type():
    source = {"data_type": "int", "question": "What is your max team members?", "min_value": 0}
    fixed = deepseek_archive._question_definition("x_max_team_members", source)
    assert fixed["question"] == "How many members are included in your team nomination?"
    assert fixed["data_type"] == "int" and fixed["min_value"] == 0
    assert source["question"] == "What is your max team members?"


def test_missing_source_bound_requires_review_instead_of_asking_for_minimum(tmp_path):
    import json
    source = tmp_path / 'conditions.json'
    mapping = tmp_path / 'mapping.json'
    source.write_text(json.dumps([{
        "scheme_id": 999999, "scheme_name": "Role-specific training", "complete": True,
        "review_status": "corrected", "requirements": {"R1": {
            "attribute": "x_job_min_age", "operator": "gte", "value": None,
            "condition_text": "Applicant must meet minimum age for the job role", "mandatory": True}},
        "logic": {"op": "all", "items": ["R1"]}}]), encoding='utf-8')
    mapping.write_text('{"attributes":{},"schemes":[]}', encoding='utf-8')
    result = deepseek_archive._load_corrected(source, mapping)[999999]
    assert result["complete"] is False
    assert result["requirements"]["R1"]["questionable"] is False
    assert "R1" in result["notes"]["incomplete_reasons"][0]


def test_incompatible_boolean_mapping_does_not_reuse_amount_answer():
    from ymcore import pipeline, store
    req = {"id": "R1", "attribute": "is_farmer", "operator": "eq", "value": 5000,
           "description": "Employer must pay the trainee 5000 per month",
           "mandatory": True, "mapping_requires_condition_confirmation": True}
    eff = {"requirements": {"R1": req}, "logic": {"op": "all", "items": ["R1"]},
           "reviewed": True, "complete": True, "notes": {}}
    entry = pipeline.Entry(999999, "Test grant", "Test", "", "", "", set(),
                           {"requirements": {}, "logic": {"op": "all", "items": []}}, "", {}, eff)
    snap = store.Snapshot(0, {"is_farmer": store.Fact("is_farmer", True, "explicit")}, [], 0)
    result = pipeline.evaluate_entry(entry, snap)
    assert result["status"] == "possible"
    assert result["unresolved"][0]["attribute"].startswith("x_cond_")


def test_incompatible_mapping_preserves_not_applicable_branch():
    from ymcore import pipeline, store
    req = {"id": "R1", "attribute": "is_farmer", "operator": "eq", "value": 5000,
           "description": "Employer must pay the trainee 5000 per month", "mandatory": True,
           "mapping_requires_condition_confirmation": True,
           "applies_when": {"attribute": "applies_as_organisation", "operator": "is_true", "value": None}}
    eff = {"requirements": {"R1": req}, "logic": {"op": "all", "items": ["R1"]},
           "reviewed": True, "complete": True, "notes": {}}
    entry = pipeline.Entry(999999, "Test grant", "Test", "", "", "", set(),
                           {"requirements": {}, "logic": {"op": "all", "items": []}}, "", {}, eff)
    snap = store.Snapshot(0, {"applies_as_organisation": store.Fact("applies_as_organisation", False, "explicit")}, [], 0)
    result = pipeline.evaluate_entry(entry, snap)
    assert not result["unresolved"]


@pytest.mark.parametrize("text", [
    "The age of the applicant must be between 18 and 59 years",
    "The applicant should be between 18 to 59 years of age",
    "Applicant age must be between 18 - 59 years",
])
def test_plain_age_ranges_resolve_to_profile(text):
    rule = deepseek_archive._normalize_profile_requirement({
        "attribute": "x_age_18_59", "description": text, "operator": "is_true"})
    assert (rule["attribute"], rule["operator"], rule["value"]) == ("age", "between", [18, 59])


def test_age_range_with_additional_qualification_is_not_collapsed():
    rule = deepseek_archive._normalize_profile_requirement({
        "attribute": "x_weaver_age", "description":
        "Powerloom workers who are between 18 and 59 years of age", "operator": "is_true"})
    assert rule["attribute"] == "x_weaver_age"


@pytest.mark.parametrize("organisation,expected", [(None, 0), (False, 0), (True, 1)])
def test_organization_question_is_available_only_in_organization_mode(organisation, expected):
    from ymcore import attributes as A, questionnaire, store
    attr_id = "x_test_organization_account_obligation"
    A.REGISTRY.add_dynamic(A.Attr(attr_id, "Organisation accounts", A.BOOL,
                                 "Does your organisation maintain audited accounts?", "other", dynamic=True))
    facts = {} if organisation is None else {
        "applies_as_organisation": store.Fact("applies_as_organisation", organisation, "explicit")}
    snap = store.Snapshot(0, facts, [], 0)
    items = [{"scheme_id": 1, "scheme_name": "Organisation scheme", "attribute": attr_id,
              "requirement": {"question_audience": "organization", "askable": True}}]
    assert len(questionnaire.build(items, snap)["questions"]) == expected


def test_benefit_amount_never_becomes_an_applicant_question():
    rule = deepseek_archive._normalize_profile_requirement({
        "attribute": "stipend_amount", "section": "benefits", "mandatory": True,
        "description": "A stipend of 10000 per month would be paid to the intern"})
    assert rule["mandatory"] is False
    assert rule["askable"] is False
    assert rule["non_eligibility_kind"] == "benefit"


def test_employer_stipend_obligation_is_not_a_benefit_to_applicant():
    rule = deepseek_archive._normalize_profile_requirement({
        "attribute": "stipend_amount", "section": "eligibility", "mandatory": True,
        "description": "Applicant shall pay a stipend of 5000 per month to the trainee"})
    assert rule["mandatory"] is True
    assert not rule.get("non_eligibility_kind")


@pytest.mark.parametrize("phrase,operator", [
    ("above 18 years of age", "gt"), ("below 30 years of age", "lt"),
    ("at least 18 years of age", "gte"), ("not more than 30 years of age", "lte")])
def test_age_normalization_keeps_boundary_semantics(phrase, operator):
    rule = deepseek_archive._normalize_profile_requirement({
        "attribute": "x_age_bound", "description": "The applicant should be " + phrase})
    assert rule["attribute"] == "age"
    assert rule["operator"] == operator


def test_age_on_reference_date_is_not_replaced_by_current_age():
    rule = deepseek_archive._normalize_profile_requirement({
        "attribute": "x_age_on_cutoff", "operator": "is_true",
        "description": "The applicant should be below 30 years of age as on 1 January 2026"})
    assert rule["attribute"] == "x_age_on_cutoff"


def test_residence_alias_uses_profile_without_conflating_domicile():
    residence = deepseek_archive._normalize_profile_requirement({
        "attribute": "applicant_residence", "operator": "eq", "value": "Karnataka",
        "description": "Applicant residence state"})
    assert residence["attribute"] == "state"
    domicile = deepseek_archive._normalize_profile_requirement({
        "attribute": "is_domicile_of_state", "operator": "eq", "value": "Karnataka",
        "description": "Applicant must be a resident of Karnataka"})
    assert domicile["attribute"] == "is_domicile_of_state"


def test_mapped_organization_question_preserves_audience():
    rule = deepseek_archive._normalize_profile_requirement({
        "attribute": "x_accounts", "description": "Applicant maintains accounts",
        "question": "Will your organization maintain separate accounts?"})
    assert rule["question_audience"] == "organization"


def test_boolean_state_predicate_does_not_turn_true_into_state_name():
    rule = deepseek_archive._normalize_profile_requirement({
        "attribute": "x_resident_ka", "operator": "is_true", "value": True,
        "description": "Applicant must be a resident of Karnataka"})
    assert rule["attribute"] == "state"
    assert rule["value"] == "karnataka"


def test_corrected_package_is_authoritative_for_decisive_records():
    payloads = deepseek_archive._load_corrected()
    assert len(payloads) >= 900
    decisive = [p for p in payloads.values() if p["complete"]]
    review = [p for p in payloads.values() if p.get("review_required_ka")]
    # Source labels alone are insufficient: corrected rows with a missing
    # comparison bound remain loaded but cannot be decisive at runtime.
    incomplete_corrected = [p for p in payloads.values() if not p["complete"] and not p.get("review_required_ka")]
    assert len(decisive) + len(incomplete_corrected) == 933
    assert all(any("Missing source comparison bounds" in reason or "Unexpanded rule reference" in reason for reason in
                   p["notes"]["incomplete_reasons"]) for p in incomplete_corrected)
    assert len(review) == 182
    assert all(p["provider"] == "corrected_conditions" for p in payloads.values())
    assert 44 in payloads
    assert "(APL/BPL/Antyodaya)" in payloads[44]["requirements"]["R1"]["description"]


def test_human_review_records_remain_conservative():
    # Scheme 8 is in the shipped human-review queue and must not become
    # decisive merely because a corrected package exists on disk. It is loaded
    # for review/question generation and carries the Karnataka review tag.
    payload = deepseek_archive.complete_for(8, "not-the-live-hash")
    assert payload is not None
    assert payload["complete"] is False
    assert payload["review_required_ka"] is True


def test_corrected_records_are_not_blocked_by_legacy_hash_format():
    # The final package is independently source-verified and does not carry
    # the legacy DB text hash.  Its scheme id is the authoritative join key.
    payload = deepseek_archive.complete_for(44, "any-live-hash")
    assert payload is not None
    assert payload["set_id"] == "corrected-conditions:44"


def test_explicit_applicant_residence_uses_profile_state():
    req = {
        "attribute": "state_of_residence",
        "operator": "eq",
        "value": "Karnataka",
        "description": "Applicant must be a resident of Karnataka",
    }
    normalized = deepseek_archive._normalize_profile_requirement(req)
    assert normalized["attribute"] == "state"
    assert normalized["value"] == "karnataka"
    assert normalized["attribute_raw"] == "state_of_residence"


def test_family_residence_is_not_collapsed_into_applicant_state():
    req = {
        "attribute": "state_of_residence",
        "operator": "eq",
        "value": "Karnataka",
        "description": "Applicant's family must be resident of Karnataka.",
    }
    normalized = deepseek_archive._normalize_profile_requirement(req)
    assert normalized["attribute"] == "state_of_residence"


def test_document_section_ids_are_resolved_for_detail_api():
    payload = deepseek_archive._load_corrected()[464]
    assert payload["documents"]
    assert all(isinstance(doc, dict) and doc.get("name") for doc in payload["documents"])


def test_citizenship_alias_maps_to_saved_profile_fact():
    req = {"attribute": "is_citizen_india", "operator": "is_true",
           "description": "The applicant should be a citizen of India."}
    normalized = deepseek_archive._normalize_profile_requirement(req)
    assert normalized["attribute"] == "is_citizen"
    assert normalized["value"] is True


def test_simple_age_alias_maps_to_age_without_merging_other_rules():
    req = {"attribute": "min_age", "operator": "gte", "value": 18,
           "description": "The applicant should be at least 18 years of age."}
    normalized = deepseek_archive._normalize_profile_requirement(req)
    assert normalized["attribute"] == "age"
    assert normalized["operator"] == "gte"
    assert normalized["value"] == 18


def test_document_and_process_prose_is_not_an_eligibility_question():
    doc = deepseek_archive._normalize_profile_requirement({
        "attribute": "x_document", "mandatory": True,
        "description": "Applicant must submit Two Passport Size Photographs",
    })
    assert doc["section"] == "documents_required"
    assert doc["non_eligibility_kind"] == "document"
    assert doc["askable"] is False and doc["user_answerable"] is False
    process = deepseek_archive._normalize_profile_requirement({
        "attribute": "x_process", "mandatory": True,
        "description": "Applicant visits the branch of the bank for offline application",
    })
    assert process["section"] == "application_process"
    assert process["non_eligibility_kind"] == "process"
    assert process["askable"] is False and process["user_answerable"] is False


def test_bare_project_proposal_condition_is_not_misclassified_as_document():
    # "Project proposal approved ..." is an eligibility predicate.  Only an
    # explicit submit/provide/upload instruction should enter documents_required.
    rule = deepseek_archive._normalize_profile_requirement({
        "attribute": "x_project_proposal_approved_v3",
        "mandatory": True,
        "description": "Project proposal approved by the district committee",
    })
    assert rule.get("non_eligibility_kind") is None
    assert rule["mandatory"] is True


def test_organization_requirements_are_gated_but_mixed_individual_routes_remain_askable():
    org = deepseek_archive._normalize_profile_requirement({
        "attribute": "x_org_accounts", "description":
        "Your organization must maintain separate accounts for the project."
    })
    assert org["question_audience"] == "organization"
    mixed = deepseek_archive._normalize_profile_requirement({
        "attribute": "x_route", "description":
        "The applicant may be an individual or a self-help group."
    })
    assert mixed.get("question_audience") != "organization"


def test_batch1_question_mapping_supplies_natural_custom_question_metadata():
    payload = deepseek_archive.complete_for(1, "any-live-hash")
    assert payload is not None
    req = payload["requirements"]["R3"]
    assert req["attribute"] == "x_parental_guardian_operating_for_minors_below_18"
    assert req["question"].startswith("Will a parent or guardian operate")
    assert req["question_data_type"] == "bool"
    assert deepseek_archive.QUESTION_MAPPING_PATH.name == "question_mappings_batch1.json"


def test_batch2_corrected_rules_and_verified_answer_fanout_are_loaded():
    payloads = deepseek_archive._load()
    assert sum(v.get("provider") == "corrected_conditions_batch2" for v in payloads.values()) == 3296
    assert payloads[48]["requirements"]["R1"]["question"] == "What is your gender?"
    fanout = deepseek_archive.answer_fanout()
    assert "proposal_identifies_project_leader" in fanout
    assert "x_proposal_identifies_project_leader" in fanout["proposal_identifies_project_leader"]


def test_questionnaire_answer_fanout_persists_canonical_and_alias(monkeypatch):
    from ymcore import pipeline
    captured = {}

    def fake_set(user, values, **kwargs):
        captured.update(values)
        return {"changed": list(values), "cleared": [], "confirmed": [], "invalidated": []}

    monkeypatch.setattr(pipeline.store, "set_attributes", fake_set)
    pipeline.submit_answers(object(), [{"attribute": "proposal_identifies_project_leader", "value": True}])
    assert captured["proposal_identifies_project_leader"] is True
    assert captured["x_proposal_identifies_project_leader"] is True
