# Semantic Audit — Source vs Extracted Rules (First 250 Schemes)

This audit is **separate from the acceptance suite**. Passing 22/22 implementation checks proves the pipeline behaves as coded; this report asks whether the extracted rules faithfully represent the source. Flags are review pointers, not automatic corrections.

High-severity flags: **6**; medium: **100**; low: **0**.

## Flags by check

| Check | Flags |
|---|---:|
| source eligibility sentence not represented (`unrepresented_eligibility`) | 52 |
| OR group without explicit cue (`any_without_or_cue`) | 31 |
| numeric threshold absent from evidence (`threshold_not_in_evidence`) | 12 |
| OR cue inside an AND group (`or_and_mismatch`) | 5 |
| claim/post-enrolment exclusion not modelled (`claim_exclusion_not_modelled`) | 3 |
| benefit wording in eligibility (`benefit_in_eligibility`) | 2 |
| ownership/control rule incomplete (`ownership_control_incomplete`) | 1 |

## Schemes with high-severity flags (6)

| # | id | Scheme | High flags | Checks |
|---:|---:|---|---:|---|
| 60 | 85 | Aapki Beti Hamari Beti | 1 | or_and_mismatch |
| 63 | 88 | Shop Construction/Shop Operation Scheme For Rehabilitation Of PwDs | 1 | or_and_mismatch |
| 97 | 122 | Merit Cum Means Linked Financial Assistance Scheme | 1 | or_and_mismatch |
| 133 | 158 | Internship Scheme Of The Ministry Of Labour & Employment | 1 | or_and_mismatch |
| 165 | 190 | Asangathit Karmakaar Silai Machine Sahayata Yojana | 1 | or_and_mismatch |
| 240 | 265 | Biotechnology Ignition Grant Scheme | 1 | ownership_control_incomplete |

## Per-scheme findings

### 1. Pradhan Mantri Jan Dhan Yojana (PMJDY) (scheme_id 1)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `unrepresented_eligibility` | — | A source eligibility sentence is not represented by any extracted rule. | Minors (below 18) must have parental/guardian operation of the account. |
| medium | `unrepresented_eligibility` | — | A source eligibility sentence is not represented by any extracted rule. | If an existing account holder applies, the account must be converted to a PMJDY account (BSBDA). |

### 2. Pradhan Mantri Jeevan Jyoti Bima Yojana (PMJJBY) (scheme_id 2)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `claim_exclusion_not_modelled` | — | A source exclusions sentence is not represented by any extracted rule. | Death occurring during this waiting period is excluded, except death due to accident. |

### 3. Pradhan Mantri Suraksha Bima Yojana (PMSBY) (scheme_id 3)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `claim_exclusion_not_modelled` | — | A source exclusions sentence is not represented by any extracted rule. | Suicide: Death arising from suicide is generally excluded, except where it may be covered by law (typically self-inflicted injuries are excluded). |

### 5. Pradhan Mantri Mudra Yojana (PMMY) (scheme_id 5)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `unrepresented_eligibility` | — | A source eligibility sentence is not represented by any extracted rule. | Both existing enterprises seeking expansion/modernization and new enterprises are eligible, although requirements may vary by loan category (Shishu is often used for new units). |

### 8. National Social Assistance Programme (NSAP) - Old Age Pension (scheme_id 8)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `benefit_in_eligibility` | R6 | Benefit/amount wording is inside the eligibility tree. | Institutionalized Individuals: Persons residing in government-run institutions, rehabilitation centers, or old age homes where care is fully subsidized by the government. |

### 10. Deen Dayal Upadhyaya Grameen Kaushalya Yojana (DDU-GKY) (scheme_id 10)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `any_without_or_cue` | — | An OR group was created but its branch evidence contains no explicit 'or/either' cue. | Age of the applicant must be between 18 and 35 years. The upper age limit may be relaxed for women and candidates belonging to PVTGs, SC/ST, and Persons with Disabilities (PwD). |

### 14. Jal Jeevan Mission (scheme_id 14)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `unrepresented_eligibility` | — | A source eligibility sentence is not represented by any extracted rule. | All public institutions in rural areas, including schools, Anganwadi Centres, Gram Panchayat buildings, health centres, and community centres, are eligible to receive FHTCs. |

### 18. National Means-cum-Merit Scholarship (scheme_id 18)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `threshold_not_in_evidence` | R4_RELAX | Numeric target [50.0] is not literally present in the evidence quote. | Must have secured at least 55% marks (or equivalent grade) in the Class VII annual examination (5% relaxation for SC/ST students). |

### 23. Poshan Abhiyaan (scheme_id 23)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `any_without_or_cue` | — | An OR group was created but its branch evidence contains no explicit 'or/either' cue. | ["Children in the age group of 0-6 years.", "Pregnant Women and Lactating Mothers (PW&LM).", "Adolescent Girls in the age group of 14-18 years in Aspirational Districts.", "Must be registered at the nearest Anganwadi Cen |

### 45. Delhi Jai Bhim Mukhyamantri Pratibha Vikas Yojana (scheme_id 49)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `any_without_or_cue` | — | An OR group was created but its branch evidence contains no explicit 'or/either' cue. | SC/ST/OBC/EWS students in Delhi. SC/ST/OBC/EWS students in Delhi. |

### 58. Chief Minister Ekal Nari Samman Pension Yojana (scheme_id 83)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `any_without_or_cue` | — | An OR group was created but its branch evidence contains no explicit 'or/either' cue. | A native of the Rajasthan state. A native of the Rajasthan state. |
| medium | `any_without_or_cue` | — | An OR group was created but its branch evidence contains no explicit 'or/either' cue. | A widow/abandoned/divorced woman who does not have any source of regular income of her own for subsistence. Annual income from all sources should be less than Rs. 48,000/-. |

### 60. Aapki Beti Hamari Beti (scheme_id 85)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| high | `or_and_mismatch` | R9 | The same sentence explicitly connects these two mandatory requirements with OR; verify they belong in an any-group. | All parents resident of Haryana or having a Haryana domicile and at least one of the parents along with the girl child should be residing in Haryana. |

### 63. Shop Construction/Shop Operation Scheme For Rehabilitation Of PwDs (scheme_id 88)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| high | `or_and_mismatch` | R6 | The same sentence explicitly connects these two mandatory requirements with OR; verify they belong in an any-group. | Persons with Disabilities who are not convicted in any criminal or financial matters and no government money/amount should be payable against them 1. |

### 65. Gatidhara Scheme (scheme_id 90)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `any_without_or_cue` | — | An OR group was created but its branch evidence contains no explicit 'or/either' cue. | The age of the applicant should be between 25 years to 45 years (Relaxation 5 years for SC/ST & 3 years for OBC). The age of the applicant should be between 25 years to 45 years (Relaxation 5 years for SC/ST & 3 years fo |
| medium | `threshold_not_in_evidence` | R6 | Numeric target [20.0, 50.0] is not literally present in the evidence quote. | The age of the applicant should be between 25 years to 45 years (Relaxation 5 years for SC/ST & 3 years for OBC). |

### 70. Scheme For Subsidy On Interest For Establishment Of 1 To 20 Milch Animal Farm (scheme_id 95)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `unrepresented_eligibility` | — | A source eligibility sentence is not represented by any extracted rule. | Note 02: The grant made under this Act may not be used for any other purpose and shall be paid annually |

### 73. Chief Minister Divyangjan Empowerment Scheme (Sambal) (scheme_id 98)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `any_without_or_cue` | — | An OR group was created but its branch evidence contains no explicit 'or/either' cue. | The age limit will be 18-60 years for self-employment loans and more than 5 years for artificial limbs and equipment. The age limit will be 18-60 years for self-employment loans and more than 5 years for artificial limbs |

### 97. Merit Cum Means Linked Financial Assistance Scheme (scheme_id 122)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| high | `or_and_mismatch` | R1 | The same sentence explicitly connects these two mandatory requirements with OR; verify they belong in an any-group. | (1) The student should have been enrolled on an undergraduate programme in any of the Delhi State Public Universities or colleges/ institutes affiliated with Delhi State Public Universities. |
| medium | `any_without_or_cue` | — | An OR group was created but its branch evidence contains no explicit 'or/either' cue. | (2) The student should fulfil the income/ economic and academic performance criteria as specified for each category mentioned below (2) The student should fulfil the income/ economic and academic performance criteria as  |
| medium | `any_without_or_cue` | — | An OR group was created but its branch evidence contains no explicit 'or/either' cue. | Eligibility (Gross Annual Family Income of Student from all Sources)Qualifying Aggregate Percentage (Marks in All Subjects)Percentage of Financial AssistanceCategory 1: Beneficiary under National Food Security Scheme &am |
| medium | `threshold_not_in_evidence` | R_MARKS_RELAX | Numeric target [55.0] is not literally present in the evidence quote. | A relaxation of 5% in the qualifying aggregate percentage |

### 103. Sikkim Grant Of Award To Transgender (scheme_id 128)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `unrepresented_eligibility` | — | A source eligibility sentence is not represented by any extracted rule. | Note 01: The payment of a grant to the transgender shall cease from the date of the death of the beneficiary |
| medium | `unrepresented_eligibility` | — | A source eligibility sentence is not represented by any extracted rule. | The amount due up to the corresponding month of death shall be paid to the immediate members of the beneficiary and the passbook shall be surrendered to the Department |
| medium | `unrepresented_eligibility` | — | A source eligibility sentence is not represented by any extracted rule. | Note 02: In case of permanent migration of the beneficiary outside Sikkim, the payment of the grant shall cease to be made from the date of her/his migration |
| medium | `unrepresented_eligibility` | — | A source eligibility sentence is not represented by any extracted rule. | In such event, the family/ Panchayat of the beneficiary shall surrender the passbook to the Department. |

### 105. Kanyashree Prakalpa (scheme_id 130)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `any_without_or_cue` | — | An OR group was created but its branch evidence contains no explicit 'or/either' cue. | The applicant for the Annual Scholarship (K1) should be between the ages of 13 and 18 years. The applicant for the One-Time Grant (K2) should be between the ages of 18 and 19 years. |

### 109. Dr. Ambedkar Medhavi Chattar Sansodhit Yojna (scheme_id 134)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `any_without_or_cue` | — | An OR group was created but its branch evidence contains no explicit 'or/either' cue. | For Students of Backward Classes, Scheduled Castes, Nomadic, DNTs, Semi-Nomadic, Vimukt Jati, and Tapriwas Jaati - matric-(Urban 70%) (Rural 60%).,10+2-(Urban 75%) (Rural 70%) , Graduation-Urban 65%) (Rural 60%)- For Stu |

### 113. Krishak Bakri Palan Yojna (scheme_id 138)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `unrepresented_eligibility` | — | A source eligibility sentence is not represented by any extracted rule. | At least 30 percent beneficiaries should be women. 1 |

### 117. Scholarship For Cadets Of Sainik School Imphal (scheme_id 142)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `unrepresented_eligibility` | — | A source eligibility sentence is not represented by any extracted rule. | Scholarship for studying in any class will be available for only one year and renewable as per Rules/Conditions. |

### 120. Pradhan Mantri Dakshta Aur Kushalta Sampann Hitgrahi (PM-DAKSH) (scheme_id 145)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `unrepresented_eligibility` | — | A source eligibility sentence is not represented by any extracted rule. | Target Groups: - Up-skilling/Re-skilling under Recognition of Prior Learning (RPL): Up-skilling / Re-skilling under Recognition of Prior Learning (RPL) will only be applicable to Safai Mitras including waster pickers who |
| medium | `unrepresented_eligibility` | — | A source eligibility sentence is not represented by any extracted rule. | The final assessment of the candidates will be carried out after completion of OJT, and it shall be the responsibility of the training provider to ensure the presence of all eligible candidates for the assessment after c |

### 121. Post Matric Scholarship Scheme For The Students Belonging To Scheduled Tribe For Studies In India (scheme_id 146)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `unrepresented_eligibility` | — | A source eligibility sentence is not represented by any extracted rule. | If awarded any other scholarship/stipend, the student can exercise his/her option for either of the two scholarships/stipends, whichever is more beneficial to him/her, and should inform the awarding authority through the |
| medium | `unrepresented_eligibility` | — | A source eligibility sentence is not represented by any extracted rule. | NOTE 1: So long as either of the parents (or husband in the case of a married unemployed girl student) is alive, only the income of the parents/husband, as the case may be, from all sources has to be taken into account a |
| medium | `unrepresented_eligibility` | — | A source eligibility sentence is not represented by any extracted rule. | Only in the case where both the parents (or husband in the case of a married but unemployed girl student) have died, the income of the guardian who is supporting the student in his/her studies is to be taken |
| medium | `unrepresented_eligibility` | — | A source eligibility sentence is not represented by any extracted rule. | Such students whose parental income is affected due to the unfortunate death of one of their earning parents and resultantly comes within the income ceiling prescribed under the scheme shall become eligible for the schol |
| medium | `unrepresented_eligibility` | — | A source eligibility sentence is not represented by any extracted rule. | NOTE 2: House rent allowance received by the parents of a student shall be exempted from the computation of ‘income’ if the same has been permitted to be exempted for purpose of Income-tax |

### 123. Internship Programme By The Ministry Of External Affairs (scheme_id 148)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `any_without_or_cue` | — | An OR group was created but its branch evidence contains no explicit 'or/either' cue. | The internship shall generally be open to Indian citizens with a minimum educational qualification of a graduate degree from a recognized university at the time of applying. The internship shall also be open to student w |
| medium | `unrepresented_eligibility` | — | A source eligibility sentence is not represented by any extracted rule. | Note 2: Priority: Candidates from districts under the Transformation of Aspirational Districts Programme (TADP) and those belonging to SC/ST/OBC/EWS categories shall be given priority at different stages in the selection |

### 125. ICAR Senior Research Fellowship For Post-Graduate Studies In Agricultural Sciences (scheme_id 150)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `any_without_or_cue` | — | An OR group was created but its branch evidence contains no explicit 'or/either' cue. | The upper age limit would be 30 years as of the date of the examination. For SC/ST & PH categories, the upper age limit will be relaxed by 5 years. For OBC the upper age limit will be relaxed by 3 years. For in-service c |
| medium | `threshold_not_in_evidence` | R7 | Numeric target [35] is not literally present in the evidence quote. | For SC/ST & PH categories, the upper age limit will be relaxed by 5 years. |
| medium | `threshold_not_in_evidence` | R8 | Numeric target [33] is not literally present in the evidence quote. | For OBC the upper age limit will be relaxed by 3 years. |
| medium | `threshold_not_in_evidence` | R2_RELAX | Numeric target [50.0] is not literally present in the evidence quote. | For SC/ST and Physically Handicapped (PH) candidates, the minimum percentage of marks will be relaxed by 5 percent or an equivalent OGPA. |

### 126. ICAR Junior Research Fellowship For Post-Graduate Studies In Agricultural Sciences (scheme_id 151)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `unrepresented_eligibility` | — | A source eligibility sentence is not represented by any extracted rule. | Note 2: The ICAR-JRF (PGS) will NOT be available for admission in any university other than the AUs as mentioned above. |

### 128. Distress Relief Fund For The Differently Abled (Medical Treatment) (scheme_id 153)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `any_without_or_cue` | — | An OR group was created but its branch evidence contains no explicit 'or/either' cue. | Those differently-abled persons whose annual income does not exceed (₹20,000/- in Rural areas and ₹22,375/- in Urban areas) shall be eligible for financial assistance. Those differently-abled persons whose annual income  |

### 133. Internship Scheme Of The Ministry Of Labour & Employment (scheme_id 158)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| high | `or_and_mismatch` | R1 | The same sentence explicitly connects these two mandatory requirements with OR; verify they belong in an any-group. | The applicant should be pursuing law [in the last two years of degree course] or Law Graduates or students pursuing Post Graduation in Law or Research Scholars in Law or pursuing MBA / MSW / MSc / MA enrolled in a recogn |

### 134. Indirect Tax Internship Scheme In Central Board Of Indirect Taxes And Customs (CBIC) (scheme_id 159)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `unrepresented_eligibility` | — | A source eligibility sentence is not represented by any extracted rule. | Reservation / Preference / Priority Preference shall be given to students/graduates of reputed institutions. |
| medium | `claim_exclusion_not_modelled` | — | A source exclusions sentence is not represented by any extracted rule. | The selected candidates who failed to join on the date of joining may be debarred for a period of six months. |

### 143. Moovalur Ramamirtham Ammaiyar Ninaivu Marriage Assistance Scheme-1 (scheme_id 168)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `any_without_or_cue` | — | An OR group was created but its branch evidence contains no explicit 'or/either' cue. | The girl should have studied upto 10th Standard. As a special case, a bride from the Scheduled Tribe community, with a minimum education of 5th Standard, can also avail of this scheme. |

### 144. TEC Internship Scheme (scheme_id 169)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `unrepresented_eligibility` | — | A source eligibility sentence is not represented by any extracted rule. | Candidates having exposure in the area of intended internship with good academic background and having higher qualifications, based on need shall be given preference |
| medium | `unrepresented_eligibility` | — | A source eligibility sentence is not represented by any extracted rule. | NOTE: Possessing the minimum qualifications above shall not guarantee an Internship in TEC. |

### 148. Swami Vivekananda Merit-cum-Means Scholarship (scheme_id 173)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `unrepresented_eligibility` | — | A source eligibility sentence is not represented by any extracted rule. | Eligible students include those enrolled in the first year after passing the Madhyamik Pariksha or its equivalent, and those enrolled in the second year through lateral entry (after passing HS or equivalent). - Undergrad |

### 150. SERB International Research Experience (scheme_id 175)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `any_without_or_cue` | — | An OR group was created but its branch evidence contains no explicit 'or/either' cue. | Applicant should have a Ph.D. degree in the area of Science and Engineering from recognized institutions in India. Applicants having MBBS/MD degrees and Veterinary doctors are also eligible to apply. Applicants having a  |
| medium | `any_without_or_cue` | — | An OR group was created but its branch evidence contains no explicit 'or/either' cue. | The age limit for applying under this scheme shall be 40 years (as of the date of submission of application). Age relaxation of 5 years will be given to applicants belonging to SC/ST/OBC/physically challenged and women c |

### 160. ICMR- Post Doctoral Fellowship (scheme_id 185)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `any_without_or_cue` | — | An OR group was created but its branch evidence contains no explicit 'or/either' cue. | The maximum age limit is 32 years, relaxable up to 5 years in case of SC/ST/OBC/PH and women candidates, as on the last date of application. The maximum age limit is 32 years, relaxable up to 5 years in case of SC/ST/OBC |
| medium | `threshold_not_in_evidence` | R5 | Numeric target [37] is not literally present in the evidence quote. | The maximum age limit is 32 years, relaxable up to 5 years in case of SC/ST/OBC/PH and women candidates, as on the last date of application. |
| medium | `threshold_not_in_evidence` | R6 | Numeric target [35] is not literally present in the evidence quote. | For deserving candidates age can be relaxed maximum up to a maximum of 3 years based on earlier work done, publications, awards, etc. along with the request by the sponsoring Director/Director-in-Charge. |

### 164. Yuva Srujan Puraskar (Navsarjan Chetana Puraskar) (scheme_id 189)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `unrepresented_eligibility` | — | A source eligibility sentence is not represented by any extracted rule. | Only in exceptional cases, the minimum & maximum age could be relaxed by upto 5 years. |

### 165. Asangathit Karmakaar Silai Machine Sahayata Yojana (scheme_id 190)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| high | `or_and_mismatch` | R4 | The same sentence explicitly connects these two mandatory requirements with OR; verify they belong in an any-group. | Women between the ages of 18 and 50 who sew, embroider, or weave (tailor) clothes, are employed by an employer or have their own business, and earn a living for themselves and their families, in any district of the state |

### 167. National Food Security Mission NFSM (scheme_id 192)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `unrepresented_eligibility` | — | A source eligibility sentence is not represented by any extracted rule. | 1)	Districts with area more than 50,000 ha and yield below State average yield under NFSM-Rice and NFSM-Wheat have been selected. |
| medium | `unrepresented_eligibility` | — | A source eligibility sentence is not represented by any extracted rule. | 2)	All districts of north-eastern states (except Assam) with at least 5000 ha area under rice have been selected. |
| medium | `unrepresented_eligibility` | — | A source eligibility sentence is not represented by any extracted rule. | 3)	Districts with at least 15000 ha area under rice or wheat in hill states of Himachal Pradesh, Jammu & Kashmir and Uttarakhand have been selected. |
| medium | `unrepresented_eligibility` | — | A source eligibility sentence is not represented by any extracted rule. | For a Cluster Front Line Demonstration (CFLD) organised by ICAR, each cluster must be atleast 25 ha |
| medium | `unrepresented_eligibility` | — | A source eligibility sentence is not represented by any extracted rule. | For a Front Line Demonstration (FLD) organised by ICAR, each cluster must be atleast 1 ha |
| medium | `unrepresented_eligibility` | — | A source eligibility sentence is not represented by any extracted rule. | For a Demonstration organised by state government, each cluster must be atleast 100 ha (25 ha for Hilly and North East states) |

### 168. D. D. Kosambi Research Fellowship Scheme (scheme_id 193)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `any_without_or_cue` | — | An OR group was created but its branch evidence contains no explicit 'or/either' cue. | Any individual who has completed post-graduation and is upto 35 years of age shall be eligible to undertake research in the junior category. Any individual who has completed post-graduation and is above the age of 35 sha |

### 171. KSCSTE Post-Doctoral Fellowship Programme (scheme_id 196)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `any_without_or_cue` | — | An OR group was created but its branch evidence contains no explicit 'or/either' cue. | Age limit: 40 years - (relaxed for 3 years for OBC and 5 years for SC/ST candidate). Age limit: 40 years - (relaxed for 3 years for OBC and 5 years for SC/ST candidate). Age limit: 40 years - (relaxed for 3 years for OBC |
| medium | `threshold_not_in_evidence` | R6 | Numeric target [43.0] is not literally present in the evidence quote. | Age limit: 40 years - (relaxed for 3 years for OBC and 5 years for SC/ST candidate). |
| medium | `threshold_not_in_evidence` | R7 | Numeric target [45.0] is not literally present in the evidence quote. | Age limit: 40 years - (relaxed for 3 years for OBC and 5 years for SC/ST candidate). |
| medium | `unrepresented_eligibility` | — | A source eligibility sentence is not represented by any extracted rule. | Applicant should have chosen an institution as a research Centre subject to the following: - The Research Centre should not be the same as Ph.D Research Centre. - Research Centre should preferably be in Kerala, [however, |

### 174. Government of Goa State Scholarship to NDA Cadets (scheme_id 199)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `any_without_or_cue` | — | An OR group was created but its branch evidence contains no explicit 'or/either' cue. | The income limit of the cadet’s parents/ guardians shall not exceed ₹ 15,000/- per month (₹ 1,80,000 per annum). In case the cadet is SC/ST/OBC, the income limit of the cadet’s parents/ guardians shall not exceed ₹ 37,50 |

### 175. Kerala Biotechnology Re-Entry Fellowship (scheme_id 200)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `any_without_or_cue` | — | An OR group was created but its branch evidence contains no explicit 'or/either' cue. | Only candidates (Indian nationals) working overseas who are below 45 years of age are eligible; relaxable for 3 years for OBC and 5 years for SC/ST/PH candidates. Only candidates (Indian nationals) working overseas who a |
| medium | `threshold_not_in_evidence` | R4 | Numeric target [48] is not literally present in the evidence quote. | Only candidates (Indian nationals) working overseas who are below 45 years of age are eligible; relaxable for 3 years for OBC and 5 years for SC/ST/PH candidates. |
| medium | `threshold_not_in_evidence` | R5 | Numeric target [50] is not literally present in the evidence quote. | Only candidates (Indian nationals) working overseas who are below 45 years of age are eligible; relaxable for 3 years for OBC and 5 years for SC/ST/PH candidates. |

### 177. Unemployed Youth Employment Generation Programme (scheme_id 202)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `any_without_or_cue` | — | An OR group was created but its branch evidence contains no explicit 'or/either' cue. | The applicant should be a minimum of 18 years of age; and (a) for the General category: maximum of 35 years of age. (b) for Special category (SC/ ST/MBC/ BC/ Minorities/ Ex-Servicemen/ Differently abled/ Transgender): ma |
| medium | `any_without_or_cue` | — | An OR group was created but its branch evidence contains no explicit 'or/either' cue. | Project cost should not be more than ₹15 lakhs for manufacturing, and ₹5 lakhs for Trading / Service projects. Project cost should not be more than ₹15 lakhs for manufacturing, and ₹5 lakhs for Trading / Service projects |

### 179. Samagr Samajik Suraksha Pension Yojana (scheme_id 204)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `any_without_or_cue` | — | An OR group was created but its branch evidence contains no explicit 'or/either' cue. | Destitute-aged people above 60 years. Widow (Kalyani) should be above 18 years of age and should not be an income taxpayer. Unmarried women who are above 50 years of age and not an income taxpayer. Abandoned women, who a |

### 186. Usha Kiran Yojana (scheme_id 211)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `any_without_or_cue` | — | An OR group was created but its branch evidence contains no explicit 'or/either' cue. | All women of all age groups. All children under the age of 18. |

### 192. Rashtriya Gram Swaraj Abhiyan - Internship Program (scheme_id 217)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `unrepresented_eligibility` | — | A source eligibility sentence is not represented by any extracted rule. | The duration of the Internship Program shall be at least 15 days, but ‘NOT’ exceeding six (6) months. 1 |
| medium | `unrepresented_eligibility` | — | A source eligibility sentence is not represented by any extracted rule. | MoPR shall provide them working space, Internet facility, library access, and other necessary requirements for their assignment(s) and deliverables |

### 196. The Andaman & Nicobar Islands Disability Allowance Scheme (scheme_id 221)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `unrepresented_eligibility` | — | A source eligibility sentence is not represented by any extracted rule. | Director (Social Welfare) shall have the right cancel to the sanction of assistance at any stage if it is found that it was sanctioned on a mistaken ground or false information tendered or the conditions under which the  |

### 197. Laxman Award / Rani Laxmi Bai Award Scheme (scheme_id 222)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `unrepresented_eligibility` | — | A source eligibility sentence is not represented by any extracted rule. | If a player has participated in the National Senior Championship and he/she will participate in the international competitions mentioned in the government order such as the Olympic Games, World Championship/World Cup (he |
| medium | `unrepresented_eligibility` | — | A source eligibility sentence is not represented by any extracted rule. | The players who have the above eligibility will be given the Laxman Award to the male player and Rani Laxmi Bai Award to women players included in 31 sports (Swimming, Archery, Athletics, Badminton, Basketball, Boxing, C |
| medium | `unrepresented_eligibility` | — | A source eligibility sentence is not represented by any extracted rule. | The Government may cancel the name of any person from the list of awardee sportspersons and in that direction, such person shall be required to return the statue and inscription given to him |

### 204. Mukhyamantri Samajik Sahayata Prakalpa - Unorganized Workers (scheme_id 229)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `any_without_or_cue` | — | An OR group was created but its branch evidence contains no explicit 'or/either' cue. | The age of the applicant should be 55 years and above (except for ‘Greha Sahayika’). In the case of ‘Greha Shahayika’ (Female Domestic Worker), the age of the applicant should be between 23 to 59 years. |

### 206. Agriculture Academic Studies Scheme (scheme_id 231)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `any_without_or_cue` | — | An OR group was created but its branch evidence contains no explicit 'or/either' cue. | The students, general & OBC category, who should have passed 10+2 in the Science stream with 55% aggregate marks having Physics, Chemistry, Biology & English as compulsory subjects are eligible under the scheme. The stud |

### 213. Assistance to Scheduled Caste Farmers for Installation of Submersible / Centrifugal Motor Pumpsets With Accessories (scheme_id 238)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `benefit_in_eligibility` | R9 | Benefit/amount wording is inside the eligibility tree. | The farmers who have already availed themselves of the subsidy for the said purpose within 5 years are not entitled to any benefit under this scheme. |

### 223. Biju Patnaik Bravery Award (scheme_id 248)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `unrepresented_eligibility` | — | A source eligibility sentence is not represented by any extracted rule. | Cancellation & Recovery: - The award shall be cancelled in case it is found that it has been obtained by fraudulent means. - In the event of cancellation of the award, the concerned person will be asked to refund the awa |

### 234. Subsidy for the Purchase of Wooden/Fiber Reinforced Plastic/Steel Mechanised Boats (scheme_id 259)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `any_without_or_cue` | — | An OR group was created but its branch evidence contains no explicit 'or/either' cue. | The applicant must not have been a recipient of Old Age Pension, issued by the department. - The applicant should not be employed in Government/ Government Undertakings/Fishermen Co-operative Society. - The applicant mus |

### 236. Scholarship to the Ward of Beneficiary (CBOCWWB) (scheme_id 261)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `unrepresented_eligibility` | — | A source eligibility sentence is not represented by any extracted rule. | The worker/beneficiary should be working in the Establishment, registered under the Punjab Labour Welfare Fund Act, 1965 and his contribution towards labour welfare fund should regularly been received by the Board. 1 |

### 237. Amma Two Wheeler Scheme for Working Women (scheme_id 262)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `unrepresented_eligibility` | — | A source eligibility sentence is not represented by any extracted rule. | Priority will be given to working women residing in remote places, hilly regions, women-headed households, deserted women, destitute widows, differently abled women, Unmarried women aged above 35 years, Scheduled Caste/T |
| medium | `unrepresented_eligibility` | — | A source eligibility sentence is not represented by any extracted rule. | Further, she should produce the original Driving License for official verification, as and when needed. |

### 240. Biotechnology Ignition Grant Scheme (scheme_id 265)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| high | `ownership_control_incomplete` | R4 | The source states a shareholding/control rule but the requirement set does not capture both an ownership threshold and a control condition. | An individual who is a promoter shareholder of a Biotech company or one of the partners in a Biotech LLP will not be allowed to apply as an individual, irrespective of the percentage of shareholding of the applicant in t |
| medium | `unrepresented_eligibility` | — | A source eligibility sentence is not represented by any extracted rule. | Eligibility criteria for an Individual: 1 |
| medium | `unrepresented_eligibility` | — | A source eligibility sentence is not represented by any extracted rule. | The Company/LLP should be registered under the Indian Companies Act, 1956/2013. 1 |
| medium | `unrepresented_eligibility` | — | A source eligibility sentence is not represented by any extracted rule. | The incorporation date of the Company/LLP should not be earlier than 5 years from the date of closing of a particular BIG call. 1 |
| medium | `unrepresented_eligibility` | — | A source eligibility sentence is not represented by any extracted rule. | The Company/LLP must have its own in-house R&D facility that is functional and adequate to execute the project |
| medium | `unrepresented_eligibility` | — | A source eligibility sentence is not represented by any extracted rule. | If the Company/LLP does not have a functional and adequate laboratory of its own then it should be incubated at an incubator (This shall be verified and confirmed by BIG Partner ), 1 |
| medium | `unrepresented_eligibility` | — | A source eligibility sentence is not represented by any extracted rule. | The only exception to this shall be a situation wherein the latter ineligible company/LLP is operating in a non-biotech domain |
| medium | `unrepresented_eligibility` | — | A source eligibility sentence is not represented by any extracted rule. | The only exception to this shall be a situation wherein the latter ineligible LLP/company is operating in a non-biotech domain |
| medium | `unrepresented_eligibility` | — | A source eligibility sentence is not represented by any extracted rule. | Note 01: Every proposal must clearly identify a Project Leader who will take responsibility for the technical and managerial aspects of the project execution |

### 243. Bina Mulya Samajik Suraksha Yojana (scheme_id 268)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `any_without_or_cue` | — | An OR group was created but its branch evidence contains no explicit 'or/either' cue. | Applicant family income should not exceed ₹ 6, 500/- per month except construction & transport workers. For construction & transport workers family income has no upper limit. |

### 246. Full Medical Checkup Assistance Scheme- Gujarat Labour Welfare Board (scheme_id 271)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `unrepresented_eligibility` | — | A source eligibility sentence is not represented by any extracted rule. | The Gujarat Labour Welfare Board shall not be responsible for any side effects during/after physical examination. 1 |

### 247. Mumkin - Livelihood Generation Scheme (scheme_id 272)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `unrepresented_eligibility` | — | A source eligibility sentence is not represented by any extracted rule. | Applicant can get the scheme benefit only at once. |

### 250. Scheme of Encouragement to Young Artists (scheme_id 275)

| Severity | Check | Rule | Finding | Evidence / source |
|---|---|---|---|---|
| medium | `any_without_or_cue` | — | An OR group was created but its branch evidence contains no explicit 'or/either' cue. | In the case of music artist, the age should be above 16 years and within 30 years. In the case of Bharatanatyam artist, the age should be over 15 years and within 30 years. The orchestra artists such as ghatam, ganjira,  |

## Recommended manual-review order

1. High-severity `or_and_mismatch` and `ownership_control_incomplete` flags (logic and thresholds).
2. High-severity `exclusion_polarity` / `exclusion_not_in_tree` / `unrepresented_exclusion`.
3. High-severity `conditional_not_modeled` (age relaxations, category exceptions).
4. Medium `possible_subject_mismatch`, `benefit_in_eligibility`, `document_in_eligibility`.
5. Low flags are stylistic/review-only.