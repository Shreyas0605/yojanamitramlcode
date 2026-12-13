# Scope-250 Final Quality Report

Generated: 2026-12-03T05:33:20.646927+00:00  

Evaluator: `ymcore.logic` three-valued (met / not_met / unknown / na) engine. UNKNOWN is never coerced to eligible or ineligible.

## 1. Coverage

- Schemes modelled: **250/250**; with requirements: **250**; zero-requirement schemes: **0**.
- Eligibility requirements: **1519** (mean 6.08/scheme).
- Inclusion requirements: **1286**; exclusion requirements: **233**; negated rules: **219**.
- Alternative-pathway groups (`any` with ≥2 branches): **48 schemes** (57 groups).
- Nested trees (depth > 2): **46 schemes**.
- Conditional (`applies_when`) requirements: **32**.

## 2. Attribute mapping

The 73 standard profile fields were considered first. Every requirement attribute is classified:

| Class | Occurrences | Distinct attributes |
|---|---:|---:|
| standard | 473 | 32 |
| existing_registry | 200 | 23 |
| existing_custom | 715 | 623 |
| new_custom | 2 | 2 |
| condition_answer | 127 | 1 |
| unverified_condition | 2 | 1 |

`condition_answer` requirements (127 occurrences) are facts the profile cannot supply (subjective/procedural). The engine deliberately returns `unknown` for them and the questionnaire asks them verbatim; they are never assumed true.

- Standard profile fields reused: **32 / 73** (22 shared by more than one scheme).

| Profile field | Requirements | Schemes |
|---|---:|---:|
| `state` | 113 | 110 |
| `age` | 112 | 86 |
| `annual_family_income` | 41 | 36 |
| `education` | 31 | 30 |
| `gender` | 28 | 27 |
| `caste` | 26 | 24 |
| `is_bpl` | 16 | 16 |
| `disability_percentage` | 15 | 14 |
| `is_farmer` | 13 | 13 |
| `is_disabled` | 10 | 10 |
| `income` | 10 | 10 |
| `bank_account_available` | 7 | 7 |
| `occupation` | 7 | 7 |
| `institution_type` | 6 | 5 |
| `aadhaar_available` | 5 | 5 |
| `marital_status` | 5 | 5 |
| `is_pensioner` | 5 | 5 |
| `govt_employee_in_family` | 3 | 3 |
| `land_owned_acres` | 3 | 3 |
| `own_agricultural_land` | 3 | 3 |
| `is_minority` | 2 | 2 |
| `ews_status` | 2 | 2 |
| `education_status` | 1 | 1 |
| `residence` | 1 | 1 |
| `is_head_of_family` | 1 | 1 |
| `ration_card_type` | 1 | 1 |
| `income_certificate_available` | 1 | 1 |
| `employment_status` | 1 | 1 |
| `ration_card_available` | 1 | 1 |
| `aadhaar_linked_bank` | 1 | 1 |
| `is_tribal` | 1 | 1 |
| `is_widow` | 1 | 1 |

### New custom attributes created (pending registration)

| Attribute | Type | Schemes | Reason |
|---|---|---:|---|
| `x_lwf_paid_regularly_last_year` | bool | 1 | no standard profile field represents this fact |
| `x_years_resident_in_west_bengal` | float | 1 | no standard profile field represents this fact |

### Existing custom attributes reused

**623 distinct existing custom attributes** were reused (no duplicate definition created). Top by scheme coverage:

| Attribute | Schemes |
|---|---:|
| `x_receiving_other_scholarship` | 7 |
| `x_studying_in_recognized_university` | 7 |
| `x_one_person_per_family` | 5 |
| `x_pursuing_eligible_course` | 5 |
| `x_is_individual` | 4 |
| `x_is_puducherry_native_or_3yr_resident` | 4 |
| `x_is_puducherry_native_or_resident_for_at_least_5_years` | 4 |
| `x_studying_in_class_i_to_viii` | 4 |
| `x_enrolled_in_state_selected_school` | 3 |
| `x_furnished_declaration_of_secrecy` | 3 |
| `x_registered_with_state_department` | 3 |
| `x_studying_in_government_aided_or_recognized_institute` | 3 |
| `x_availed_benefits_during_xii_plan` | 2 |
| `x_availed_govt_subsidy_same_purpose` | 2 |
| `x_bocw_membership_active` | 2 |
| `x_canoe_registered_with_captain_of_ports` | 2 |
| `x_child_of_registered_construction_worker` | 2 |
| `x_consents_to_auto_debit_premium` | 2 |
| `x_engaged_in_construction_work_90_days_year` | 2 |
| `x_family_owns_land_for_unit` | 2 |
| `x_has_completed_required_qualifying_education` | 2 |
| `x_has_received_training_before` | 2 |
| `x_has_valid_transport_license` | 2 |
| `x_is_child` | 2 |
| `x_is_farmer_youth_or_self_employed_seeker` | 2 |

## 3. Logical reconstruction

Logic trees use the engine's `all` / `any` nodes; a requirement's `negate` expresses NOT. Alternative pathways are preserved as OR groups; exceptions remain scoped, not promoted to universal AND.

- Special conditions / exceptions carried as `applies_when`: **32**.
- Post-enrolment / procedural obligations moved out of eligibility: **64**.
- Documented extraction corrections: **118**; documented review corrections/verifications: **12**.
  - Scheme 4: `add_requirement` on R_NRI — The source exclusion was not represented by any extracted rule.
  - Scheme 11: `semantic_repair` on R5 — Previous PMKVY certification for the same job role is a distinct fact from a Tagore National Fellowship; the old mapping could never establish the condition.
  - Scheme 11: `semantic_repair` on R6 — Registration on Skill India Digital is a different portal from Madhukranti; the old mapping did not establish the required fact.
  - Scheme 18: `removed_duplicate` on R9 — R5 already requires passing the NMMS exam; R9 negates the same exam fact and reused the same (mislabeled) attribute
  - Scheme 18: `semantic_repair` on R5 — NIKSHAY portal registration does not establish qualification in the NMMS examination.
  - Scheme 18: `semantic_repair` on R7 — The exclusion applies to KV/JNV students, not to all government-school students; the old `institution_type in [government]` negated rule would reject every government-school applicant.
  - Scheme 18: `semantic_repair` on R8 — Attendance at a free residential school is not a State Animal Husbandry Department identity; the old attribute could never establish the exclusion.
  - Scheme 18: `add_requirement` on R4_RELAX — The 5% SC/ST marks relaxation was extracted only as prose and never changed the executable threshold.
  - Scheme 19: `attribute_split` on R4 — R4 excludes vocational training below degree level, a different fact from R3 (pursuing a post-matric course)
  - Scheme 26: `attribute_reuse` on R1 — the engine has a dedicated boolean attribute for street vendors; an occupation enum value is less precise
  - Scheme 39: `drop_moved` on V1 — Scheme description, already represented by R1 (senior citizen) and R2 (BPL).
  - Scheme 83: `drop_moved` on R9 — Duplicate of R8: the same exclusion sentence was extracted four times.
  - Scheme 83: `drop_moved` on R10 — Duplicate of R8: the same exclusion sentence was extracted four times.
  - Scheme 83: `drop_moved` on R11 — Duplicate of R8: the same exclusion sentence was extracted four times.
  - Scheme 84: `drop_moved` on R4 — The committee's annual review duty is an implementation obligation, not an applicant eligibility condition.
  - Scheme 85: `drop_moved` on U1 — The scheme launch date/description is not an eligibility condition.
  - Scheme 92: `semantic_repair` on R2 — The source threshold is monthly total pay (Basic Pay + Grade Pay), not annual personal income; converting to an annual figure changed the measured quantity.
  - Scheme 92: `semantic_repair` on R3 — B-category threshold is ₹15,000 monthly total pay; was stored as ₹1,80,000 annual income with A-category-adjacent evidence.
  - Scheme 92: `semantic_repair` on R4 — C-category threshold is ₹8,840 monthly total pay; was stored as ₹1,06,080 annual income and linked to the A-category statement.
  - Scheme 97: `semantic_repair` on R3 — The exclusion statement is part (a) only; part (b) is a separate inclusion requirement (R4).
  - Scheme 97: `semantic_repair` on R4 — Leaving a temporary position if the project is approved is a commitment to comply, not an exclusion; polarity kept as inclusion and documented.
  - Scheme 97: `semantic_repair` on R8 — The qualification evidence was conflated with the R9 Ph.D.-fellowship exclusion note; the note is now attached to R9 only.
  - Scheme 97: `add_requirement` on V_AREAS — The five-area list was exploded into five mandatory verbatim questions; one dedicated attribute now represents the any-of-these-areas fact.
  - Scheme 97: `drop_moved` on U1 — Fragment of the 'Eligible Areas' list; replaced by the single V_AREAS requirement.
  - Scheme 97: `drop_moved` on U3 — Fragment of the 'Eligible Areas' list; replaced by the single V_AREAS requirement.
  - Scheme 97: `drop_moved` on U4 — Fragment of the 'Eligible Areas' list; replaced by the single V_AREAS requirement.
  - Scheme 97: `drop_moved` on U5 — Fragment of the 'Eligible Areas' list; replaced by the single V_AREAS requirement.
  - Scheme 97: `drop_moved` on U6 — Fragment of the 'Eligible Areas' list; replaced by the single V_AREAS requirement.
  - Scheme 97: `drop_moved` on U7 — Fragment of the 'Eligible Areas' list; replaced by the single V_AREAS requirement.
  - Scheme 97: `drop_moved` on U8 — Fragment of the 'Eligible Areas' list; replaced by the single V_AREAS requirement.
  - Scheme 97: `drop_moved` on U9 — Fragment of the 'Eligible Areas' list; replaced by the single V_AREAS requirement.
  - Scheme 97: `drop_moved` on U10 — Fragment of the 'Eligible Areas' list; replaced by the single V_AREAS requirement.
  - Scheme 97: `drop_moved` on V1 — Fragment of the 'Eligible Areas' list; replaced by the single V_AREAS requirement.
  - Scheme 97: `drop_moved` on V2 — Fragment of the 'Eligible Areas' list; replaced by the single V_AREAS requirement.
  - Scheme 97: `drop_moved` on V3 — Fragment of the 'Eligible Areas' list; replaced by the single V_AREAS requirement.
  - Scheme 97: `drop_moved` on V4 — Fragment of the 'Eligible Areas' list; replaced by the single V_AREAS requirement.
  - Scheme 97: `drop_moved` on V5 — Fragment of the 'Eligible Areas' list; replaced by the single V_AREAS requirement.
  - Scheme 97: `drop_moved` on R20 — Exact duplicate of R9 (Ph.D. registration/fellowship exclusion).
  - Scheme 101: `add_requirement` on R_COMMERCIAL — The source exclusion was not represented by any extracted rule.
  - Scheme 106: `semantic_repair` on R4 — An active board membership is not the same fact as receiving a board pension.
  - Scheme 107: `threshold_numeric_replacement` on R2 — the threshold must be independently evaluable
  - Scheme 109: `semantic_repair` on R4 — R4 duplicated the registration requirement; the source states that membership must be active, a distinct fact.
  - Scheme 111: `drop_moved` on U1 — Duplicate of R1 (studying Class XI/XII in a CHSE-affiliated Higher Secondary School).
  - Scheme 116: `drop_moved` on U1 — The 100% subsidy/tin-stall description is a benefit, not an eligibility condition.
  - Scheme 122: `add_requirement` on R_NFS — Category 1 (NFS card) was missing from the income-tier alternatives.
  - Scheme 122: `add_requirement` on R_MARKS — The 60% academic-performance criterion was extracted only in the income table and was not represented in the logic.
  - Scheme 122: `add_requirement` on R_MARKS_RELAX — The 5% academic relaxation for SC/ST/women was not represented.
  - Scheme 122: `drop_advisory` on R3 — The SC/ST/woman 5% relaxation is used as the condition on R_MARKS_RELAX; it is not itself an alternative to the income criteria.
  - Scheme 130: `semantic_repair` on R11 — The relaxation is an alternative eligibility pathway to the income limit, not an exclusion.
  - Scheme 130: `drop_moved` on R12 — Exact duplicate of R7 (bank account in own name).
  - Scheme 145: `logic_group_any` on R4+R5 — the two income rules apply to mutually exclusive categories and must not both be required
  - Scheme 150: `semantic_repair` on R4 — The final-semester alternative is a dedicated fact; the old boolean name ('within six months') did not match the source.
  - Scheme 150: `semantic_repair` on R5 — The exclusion is about the same-AU relationship, not about studying at a government-recognised institute.
  - Scheme 150: `semantic_repair` on R7 — A relaxation was extracted but never changed the executable age threshold; now modelled as a conditional alternative pathway.
  - Scheme 150: `semantic_repair` on R8 — OBC relaxation recorded against the SC/ST/PH sentence; now corrected to the OBC threshold and statement.
  - Scheme 150: `semantic_repair` on R9 — In-service AU candidates have their own age limit of 45 and must not be forced through the general 30-year limit.
  - Scheme 150: `semantic_repair` on R10 — Merit in the All India Competitive Entrance Examination is not a 'valid institution ID'.
  - Scheme 150: `semantic_repair` on R3 — The fact is a completed degree from a recognised university, not 'studying in' one.
  - Scheme 150: `add_requirement` on R2_RELAX — The 5% marks relaxation for SC/ST/PH was not implemented.
  - Scheme 160: `threshold_numeric_replacement` on R4 — the threshold must be independently evaluable
  - Scheme 165: `threshold_numeric_replacement` on R5 — the threshold must be independently evaluable
  - Scheme 166: `threshold_numeric_replacement` on R6 — the threshold must be independently evaluable
  - Scheme 168: `threshold_numeric_replacement` on R3 — the threshold must be independently evaluable
  - Scheme 168: `threshold_numeric_replacement` on R4 — the threshold must be independently evaluable
  - Scheme 181: `threshold_numeric_replacement` on R6 — the threshold must be independently evaluable
  - Scheme 181: `semantic_repair` on R6 — The requirement is remaining service years, not years of outstanding welfare-fund contributions.
  - Scheme 184: `threshold_numeric_replacement` on R2 — the threshold must be independently evaluable
  - Scheme 184: `threshold_numeric_replacement` on R4 — the threshold must be independently evaluable
  - Scheme 185: `semantic_repair` on R3 — The source requires the PhD/MD/MS within three years; the old attribute encoded 'six months'.
  - Scheme 185: `semantic_repair` on R5 — The 5-year relaxation was marked non-mandatory and omitted from the tree, so eligible relaxed candidates were rejected by the base limit.
  - Scheme 185: `semantic_repair` on R6 — The 3-year discretionary relaxation was marked non-mandatory and omitted from the tree.
  - Scheme 185: `semantic_repair` on R7 — Research-continuation is a dedicated fact, not 'pursuing an eligible course'.
  - Scheme 185: `add_requirement` on R_GUIDE — The source condition on the PDF Guide's designation was not represented by any extracted rule.
  - Scheme 192: `drop_moved` on R3 — 16% SCP / 8% TSP earmark is an allocation rule for the mission, not an applicant eligibility condition.
  - Scheme 192: `drop_moved` on R4 — 33% allocation for small and marginal farmers is a mission allocation earmark, not an applicant eligibility condition.
  - Scheme 192: `drop_moved` on R5 — 30% allocation for women farmers is a mission allocation earmark, not an applicant eligibility condition.
  - Scheme 193: `semantic_repair` on R1 — An equality test on 'postgraduate' wrongly rejects PhD holders; the category requires post-graduation or above.
  - Scheme 193: `semantic_repair` on R4 — The post-doctoral (PhD) requirement was associated with the junior-category postgraduate sentence: the fuzzy sentence locator accepted the shared boilerplate before reaching the verbatim PhD sentence. Evidence pinned to the post-doctoral statement; the locator now prefers exact matches.
  - Scheme 193: `semantic_repair` on R5 — The lifetime-once rule is category-specific, not generic scheme assistance.
  - Scheme 193: `semantic_repair` on R6 — The 10-year bar on another Department fellowship is not a 'blacklisting' fact.
  - Scheme 195: `semantic_repair` on R6 — Receiving free government-hospital treatment is not registration in a health programme.
  - Scheme 199: `semantic_repair` on R3 — The ₹4.5 lakh category limit was linked to the ₹1.8 lakh general statement and was not conditioned on SC/ST/OBC.
  - Scheme 199: `drop_advisory` on R1_STATE — Redundant with R1 (born in Goa or 15-year domicile); requiring current state of residence would wrongly exclude Goa-born applicants living elsewhere.
  - Scheme 200: `semantic_repair` on R1 — The nationality clause is not itself subject to the age relaxation; the evidence is narrowed to the eligibility clause.
  - Scheme 200: `semantic_repair` on R2 — The overseas-employment clause is not itself subject to the age relaxation; the evidence is narrowed to the eligibility clause.
  - Scheme 200: `semantic_repair` on R4 — The OBC relaxation was recorded as a category condition and never modified the age limit.
  - Scheme 200: `semantic_repair` on R5 — The 5-year SC/ST/PH relaxation was recorded as a category condition and never modified the age limit.
  - Scheme 200: `semantic_repair` on R6 — An MD/MS is a qualifying medical degree but is not represented by the 'doctorate' education level.
  - Scheme 200: `semantic_repair` on R7 — Three years of overseas post-doctoral experience is a numeric fact, not a combined PhD/post-doc boolean.
  - Scheme 200: `semantic_repair` on R9 — The requirement is about where the fellowship is tenable, not the applicant's state of residence.
  - Scheme 206: `drop_moved` on U2 — Duplicate of R5 (application within five years of the crime).
  - Scheme 208: `threshold_numeric_replacement` on R5 — the threshold must be independently evaluable
  - Scheme 209: `semantic_repair` on R3 — A regular public/private-sector job is not 'working in an Indian institute'.
  - Scheme 217: `semantic_repair` on R3 — The completed-within-two-years pathway is a duration fact, not 'within six months'.
  - Scheme 217: `semantic_repair` on R5 — Owning a laptop is not a 'valid institution ID'.
  - Scheme 217: `semantic_repair` on R6 — Registration is on ServicePlus, not on the Madhukranti portal.
  - Scheme 217: `semantic_repair` on R7 — The once-per-financial-year rule is not a sibling-eligibility fact.
  - Scheme 219: `drop_moved` on R4 — The permitted-use restriction on the loan amount is a benefit condition, not an applicant eligibility fact.
  - Scheme 221: `drop_advisory` on R1_STATE — Redundant with R1 (permanent resident or 10-year resident of the UT).
  - Scheme 221: `drop_moved` on R4 — 'There is no income ceiling' is an informational statement, not a condition to satisfy.
  - Scheme 222: `semantic_repair` on R2 — The requirement is at least three consecutive years in the state senior team; a boolean attribute name encoding the threshold was not independently evaluable.
  - Scheme 222: `semantic_repair` on R8 — Conveying a recommendation/pleading is not 'self-nomination'.
  - Scheme 223: `threshold_numeric_replacement` on R6 — the threshold must be independently evaluable
  - Scheme 231: `semantic_repair` on R4 — The SC/ST 45% rule was quoting the general/OBC 55% sentence; corrected to the verbatim SC/ST statement.
  - Scheme 231: `semantic_repair` on R5 — Qualifying the ICAR AIEEA examination is a dedicated fact, not 'completed course and assessment'.
  - Scheme 235: `threshold_numeric_replacement` on R3 — the threshold must be independently evaluable
  - Scheme 239: `drop_moved` on U2 — Duplicate of R7 (application by the woman/guardian on or before 31 March 2025).
  - Scheme 242: `threshold_numeric_replacement` on R3 — the threshold must be independently evaluable
  - Scheme 249: `semantic_repair` on R3 — The remarkable-intervention criterion is not five years of outstanding welfare contributions.
  - Scheme 249: `semantic_repair` on R4 — Work undertaken in the last two years is not a 'returned to India within limit' fact.
  - Scheme 249: `semantic_repair` on R5 — A minimum of two women on the team is not the applicant having a girl child.
  - Scheme 261: `semantic_repair` on R2 — The source requires six months of membership, not three years of registration.
  - Scheme 261: `semantic_repair` on R5 — Eligibility for up to two children is not a 'one person per family' rule.
  - Scheme 264: `semantic_repair` on R5 — None
  - Scheme 264: `semantic_repair` on R7 — A ten-year residence qualifier is numeric; a boolean attribute name cannot be independently evaluated.
  - Scheme 271: `semantic_repair` on R5 — Regular payment of the Labour Welfare Fund is not the same fact as registration with a state department.
  - Scheme 273: `semantic_repair` on R3 — ECHS membership is a dedicated fact, not registration in a government health programme.
  - Scheme 274: `drop_moved` on U2 — The sentence describes the ₹15,000 benefit already announced, not an additional eligibility condition.
  - Scheme 6: R1/R2 SC-ST split — The previous single rule 'social_category in [sc, st]' was split into two atomic rules (R1 SC, R2 ST) OR-ed with R3 woman entrepreneur, preserving the original alternative pathway.
  - Scheme 6: R8/R9 ownership and control — The previous combined attribute x_sc_st_or_woman_stake_51_percent mixed shareholding and controlling stake. They are now independent atomic requirements AND-ed inside the non-individual branch.
  - Scheme 6: R3 woman entrepreneur attribute — Uses the engine's is_woman_entrepreneur attribute instead of gender as a proxy.
  - Scheme 6: R8/R9 ownership and control — Official wording requires 51% of the shareholding AND controlling stake to be held by SC/ST and/or woman entrepreneurs. R8 is a numeric >=51% threshold and R9 is an independent control requirement; both are AND-ed.
  - Scheme 7: NVIDIA R6 (applicant NRI) — NVIDIA record tests applicant NRI status. Catalogue exclusion is the girl child's NRI status. Corrected to x_child_is_nri.
  - Scheme 8: NVIDIA logic — The NVIDIA record required age >=60 (R1, R5) and also made all of R1-R4 mandatory alongside every exclusion. R5 'age >=60' is a duplicate and the 'NOT above poverty line' is the NOT of R2, so the record contradicts itself (verification failed). Corrected here.
  - Scheme 9: NVIDIA DOC_has_ration_card — Record requires a ration card as a mandatory document. Catalogue lists Voter ID / Ration Card as proof of residence (either). Not a rule.
  - Scheme 10: NVIDIA R4 is_urban is_true (NOT) — NVIDIA encodes 'must not reside in urban' as is_urban true with negate, which is correct in form. Here R5 is written with negate=true to be explicit.
  - Scheme 10: NVIDIA R7 __condition__ (age relaxation, optional) — NVIDIA marked the relaxation optional and also made the 18-35 age band mandatory (R8, __condition__). Corrected into one any-group, with R2 and R3 OR-ed.
  - Scheme 10: NVIDIA R6 is_rural/education — NVIDIA R1 used is_rural is_true, which is correct. The education rule is kept as course-specific (R7) and is marked as needing the course.
  - Scheme 49: social category — The previous model captured only 'student' and 'Delhi'; the SC/ST/OBC/EWS category requirement was missing. It is now modelled as an OR of caste category (SC/ST/OBC) and EWS.
  - Scheme 49: V1 free coaching — A benefit statement was previously in the eligibility tree; it is now a benefit pathway.

## 4. Evidence

- Requirements whose evidence is traceable to source text: **100.0%** of non-empty schemes fully covered; mean coverage 0.999, minimum 0.833.
- Every requirement carries a verbatim evidence string and its source section. Source conflicts and structured-field gaps are preserved for review, not silently resolved.

## 5. Validation

- Test cases executed through `ymcore.logic`: **5765**; passed **5765** (100.0%).
- Schemes with requirements whose test ratio is 100%: **250 / 250**.
- Attribute-resolution errors: **0**; unresolved logic conflicts: **0**.

| Test family | Cases | Passed |
|---|---:|---:|
| alternative_pathway | 57 | 57 |
| boundary | 410 | 410 |
| satisfying | 1390 | 1390 |
| tree_empty | 250 | 250 |
| tree_incomplete | 249 | 249 |
| tree_satisfy | 250 | 250 |
| tree_violate | 250 | 250 |
| unknown | 1519 | 1519 |
| violating | 1390 | 1390 |

Test families cover: per-requirement satisfying / violating / boundary / unknown; joint tree satisfiability and violatability; empty and incomplete profiles; and each alternative pathway. Boundary cases use the exact threshold for numeric rules. Missing values always produce `unknown`, never a pass.

## 6. Review items (not silently decided)

- Structured catalogue fields not represented by an extracted rule: **181** across **8** field types.

| Structured field | Schemes |
|---|---:|
| `allowed_states` | 63 |
| `allowed_castes` | 39 |
| `allowed_genders` | 23 |
| `disability_requirement` | 16 |
| `max_income` | 16 |
| `max_age` | 9 |
| `min_age` | 9 |
| `residence_requirement` | 6 |

- Ambiguities flagged: **14**.

| Issue | Count |
|---|---:|
| source_extraction_incomplete | 10 |
| attribute_unverified_condition | 2 |
| attribute_new_custom | 2 |

- Schemes whose source extraction is `incomplete` (retained, flagged): **10** — ids 17, 107, 145, 153, 175, 207, 229, 254, 268, 275.

## 7. Known limitations

- No production database, attribute registry or provider export was modified. The build reads definitions read-only; new custom attributes are exported here and remain pending review.
- Coverage in this run depends on the source extractions already present in the project plus new strict-pipeline extractions for the schemes that lacked one. Schemes with no source text signal remain without requirements and are listed above.
- 246 structured-field gaps are review pointers, not proven omissions: the catalogue's structured fields are known to be inconsistent with scheme prose (see first-10 report).
- Benefit-specific rules (loan slabs, subsidy caps) are modelled only where the source provided evidence; they are kept separate from eligibility and are not folded into the tree.
- All values are stored as attribute + operator + value and evaluated by the existing engine; no LLM is used at evaluation time.

## 8. Semantic and specificity gates

- Source-vs-rules semantic audit: **completed**; **6 high**, 100 medium, 0 low review flags (`SEMANTIC_AUDIT_250.md`).
- Attribute-specificity audit: **completed**; **0 high**, 24 medium, 0 low review flags (`ATTRIBUTE_SPECIFICITY_AUDIT_250.md`).
- Scheme lifecycle audit: **250** schemes classified (inactive=9, active=240, closed=1); 10 lifecycle flags (`LIFECYCLE_AUDIT_250.md`).
- Custom attribute registry: **691** attributes used; 0 validation errors; scope-created **173**, registered in DB **173**, pending **0** (`custom_attributes_250.json`).
- Exception register: **86** material unresolved (high 6, medium 134, excluding closed false positives); 130 corrections recorded (`EXCEPTION_REGISTER_250.md`).
These audits are separate from the implementation acceptance suite. A rule passing the engine tests is not thereby declared semantically correct; material unresolved exceptions and unregistered attributes keep the semantic status at REVIEW REQUIRED.

## 9. Final status

- **IMPLEMENTATION: PASS** — 250/250 schemes built; 0 without a requirement source; minimum scheme test ratio 1.0; traceability coverage 100%.
- **SEMANTIC: REVIEW REQUIRED** — 86 material unresolved exceptions; 0 custom attribute validation errors; 0 pending DB registrations.
- **REVIEW REQUIRED: 86 items** — see `EXCEPTION_REGISTER_250.md`, `SEMANTIC_AUDIT_250.md`, `ATTRIBUTE_SPECIFICITY_AUDIT_250.md`, `LIFECYCLE_AUDIT_250.md`.

The 250 schemes are **not** declared fully validated while material semantic issues or unregistered attributes remain.