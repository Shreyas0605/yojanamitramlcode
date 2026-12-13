# Scope-250 Progress Report

Generated: 2026-12-03T05:33:20.639310+00:00  

Scope: the **first 250 schemes in `data/scheme_catalog.json.gz` catalogue order**. Catalogue order and scheme ids are preserved; schemes 251+ are not processed.

- Catalogue positions processed: **1–250**
- Scheme ids covered: 1–275 (250 schemes). Ids absent from the catalogue's first 250: [24, 27, 28, 31, 57, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78].

## Processing status

- Schemes with a saved rule model: **250 / 250**
- Schemes with one or more eligibility requirements: **250**
- Schemes with zero requirements: **0**
- Total eligibility requirements: **1519**

### Source of each rule model

| Source | Schemes | Meaning |
|---|---:|---|
| db_ok | 193 | existing persisted requirement set (status ok) |
| llm_missing_run | 45 | new extraction with the project's strict pipeline for this scope |
| first10_curated | 9 | hand-reviewed first-10 pilot model (authoritative) |
| manual_review | 2 |  |
| jsonl_nvidia | 1 | existing provider extraction (status incomplete; flagged) |

### Source extraction status

| Status | Schemes |
|---|---:|
| ok | 229 |
| curated | 11 |
| incomplete | 10 |

### New strict-pipeline extraction batch

| Outcome | Schemes |
|---|---:|
| ok | 35 |
| incomplete | 10 |
| already_present | 1 |

The batch ran the project's unchanged extraction/verification pipeline with persistence redirected to a no-op recorder. No production DB row, dynamic attribute definition or provider JSONL export was written.

### Per-scheme progress

| # | id | scheme | source | reqs | validation | evidence |
|---:|---:|---|---|---:|---|---:|
| 1 | 1 | Pradhan Mantri Jan Dhan Yojana (PMJDY) | first10_curated | 3 | 15/15 | 1.00 |
| 2 | 2 | Pradhan Mantri Jeevan Jyoti Bima Yojana (PMJJBY) | first10_curated | 4 | 20/20 | 1.00 |
| 3 | 3 | Pradhan Mantri Suraksha Bima Yojana (PMSBY) | first10_curated | 4 | 20/20 | 1.00 |
| 4 | 4 | Atal Pension Yojana (APY) | first10_curated | 6 | 26/26 | 1.00 |
| 5 | 5 | Pradhan Mantri Mudra Yojana (PMMY) | first10_curated | 6 | 22/22 | 1.00 |
| 6 | 6 | Stand Up India Scheme | manual_review | 13 | 49/49 | 1.00 |
| 7 | 7 | Sukanya Samriddhi Yojana | first10_curated | 7 | 30/30 | 1.00 |
| 8 | 8 | National Social Assistance Programme (NSAP) - Old Age Pension | first10_curated | 6 | 24/24 | 1.00 |
| 9 | 9 | Mahatma Gandhi National Rural Employment Guarantee Act (MGNREGA) | first10_curated | 4 | 18/18 | 1.00 |
| 10 | 10 | Deen Dayal Upadhyaya Grameen Kaushalya Yojana (DDU-GKY) | first10_curated | 7 | 26/26 | 1.00 |
| 11 | 11 | Pradhan Mantri Kaushal Vikas Yojana (PMKVY) | db_ok | 6 | 22/22 | 1.00 |
| 12 | 12 | Ujjwala Yojana 2.0 | db_ok | 5 | 21/21 | 1.00 |
| 13 | 13 | Swachh Bharat Mission (Gramin) | llm_missing_run | 9 | 27/27 | 1.00 |
| 14 | 14 | Jal Jeevan Mission | db_ok | 5 | 19/19 | 1.00 |
| 15 | 15 | Pradhan Mantri Fasal Bima Yojana (PMFBY) | llm_missing_run | 6 | 18/18 | 1.00 |
| 16 | 16 | Kisan Credit Card (KCC) | db_ok | 9 | 31/31 | 1.00 |
| 17 | 17 | Soil Health Card Scheme | llm_missing_run | 7 | 19/19 | 1.00 |
| 18 | 18 | National Means-cum-Merit Scholarship | db_ok | 9 | 38/38 | 1.00 |
| 19 | 19 | Post Matric Scholarship for SC Students | db_ok | 10 | 36/36 | 1.00 |
| 20 | 20 | Pre Matric Scholarship for OBC Students | db_ok | 13 | 45/45 | 1.00 |
| 21 | 21 | Ayushman Bharat Digital Mission | llm_missing_run | 4 | 12/12 | 1.00 |
| 22 | 22 | Pradhan Mantri Matru Vandana Yojana | db_ok | 2 | 10/10 | 1.00 |
| 23 | 23 | Poshan Abhiyaan | db_ok | 5 | 20/20 | 1.00 |
| 24 | 25 | AMRUT Mission | llm_missing_run | 2 | 10/10 | 1.00 |
| 25 | 26 | PM SVANidhi | llm_missing_run | 2 | 10/10 | 1.00 |
| 26 | 29 | FAME India Scheme | llm_missing_run | 1 | 7/7 | 1.00 |
| 27 | 30 | Khelo India | db_ok | 2 | 5/5 | 1.00 |
| 28 | 32 | Beti Bachao Beti Padhao | db_ok | 2 | 10/10 | 1.00 |
| 29 | 33 | One Rank One Pension (OROP) | db_ok | 1 | 7/7 | 1.00 |
| 30 | 34 | Agnipath Scheme | db_ok | 2 | 10/10 | 1.00 |
| 31 | 35 | PM Vishwakarma Yojana | db_ok | 1 | 7/7 | 1.00 |
| 32 | 36 | Lakhpati Didi | db_ok | 2 | 10/10 | 1.00 |
| 33 | 37 | PM POSHAN | db_ok | 1 | 7/7 | 1.00 |
| 34 | 38 | Samagra Shiksha Abhiyan | db_ok | 1 | 7/7 | 1.00 |
| 35 | 39 | Rashtriya Vayoshri Yojana | db_ok | 2 | 12/12 | 1.00 |
| 36 | 40 | Accessible India Campaign | db_ok | 1 | 7/7 | 1.00 |
| 37 | 41 | DDRS Scheme | db_ok | 1 | 7/7 | 1.00 |
| 38 | 42 | Scholarships for Students with Disabilities | llm_missing_run | 8 | 30/30 | 1.00 |
| 39 | 43 | Karnataka Gruha Jyothi Scheme | db_ok | 3 | 9/9 | 1.00 |
| 40 | 44 | Karnataka Gruha Lakshmi Scheme | db_ok | 4 | 16/16 | 1.00 |
| 41 | 45 | Karnataka Shakti Scheme | db_ok | 2 | 10/10 | 1.00 |
| 42 | 46 | Karnataka Anna Bhagya Scheme | db_ok | 2 | 10/10 | 1.00 |
| 43 | 47 | Karnataka Yuva Nidhi Scheme | db_ok | 1 | 7/7 | 1.00 |
| 44 | 48 | Delhi Ladli Scheme | db_ok | 2 | 12/12 | 1.00 |
| 45 | 49 | Delhi Jai Bhim Mukhyamantri Pratibha Vikas Yojana | manual_review | 4 | 17/17 | 1.00 |
| 46 | 50 | Maharashtra Jyotirao Phule Shetkari Karjmukti Yojana | db_ok | 2 | 10/10 | 1.00 |
| 47 | 51 | Maharashtra Shiv Bhojan Thali | db_ok | 2 | 10/10 | 1.00 |
| 48 | 52 | UP Kanya Sumangala Yojana | db_ok | 1 | 7/7 | 1.00 |
| 49 | 53 | UP Abhyudaya Yojana | db_ok | 1 | 7/7 | 1.00 |
| 50 | 54 | Gujarat Vahli Dikri Yojana | db_ok | 3 | 13/13 | 1.00 |
| 51 | 55 | Tamil Nadu Moovalur Ramamirtham Ammaiyar Higher Education Assurance Scheme | db_ok | 4 | 16/16 | 1.00 |
| 52 | 56 | Tamil Nadu Naan Mudhalvan Scheme | db_ok | 2 | 10/10 | 1.00 |
| 53 | 58 | Detailed Test Scholarship Scheme | db_ok | 9 | 35/35 | 1.00 |
| 54 | 79 | Financial Assistance To Non-School Going Disabled Children Scheme | db_ok | 14 | 45/45 | 1.00 |
| 55 | 80 | Financial Assistance To Destitute Children Scheme | db_ok | 9 | 34/34 | 1.00 |
| 56 | 81 | Rajiv Gandhi Swavlamban Rojgar Yojna | db_ok | 6 | 18/18 | 1.00 |
| 57 | 82 | Scheme For Study In Abroad | db_ok | 5 | 19/19 | 1.00 |
| 58 | 83 | Chief Minister Ekal Nari Samman Pension Yojana | llm_missing_run | 8 | 28/28 | 1.00 |
| 59 | 84 | Persons With Disabilities Scheme In Colleges: Higher Education For Persons With Special Needs | db_ok | 4 | 14/14 | 1.00 |
| 60 | 85 | Aapki Beti Hamari Beti | db_ok | 20 | 67/67 | 1.00 |
| 61 | 86 | Legal Aid To Scheduled Castes And Vimukat Jatis Scheme | db_ok | 5 | 17/17 | 1.00 |
| 62 | 87 | Incentive To Owners Of Artificial Insemination Born Female Calf Through Pure Breeding In Indigenous Cow | db_ok | 5 | 21/21 | 1.00 |
| 63 | 88 | Shop Construction/Shop Operation Scheme For Rehabilitation Of PwDs | db_ok | 10 | 36/36 | 1.00 |
| 64 | 89 | Subsidy Scheme On Establishment Of - 25 Kadaknath/R.I.R. Birds Unit To Scheduled Tribes | db_ok | 6 | 22/22 | 1.00 |
| 65 | 90 | Gatidhara Scheme | llm_missing_run | 8 | 25/25 | 1.00 |
| 66 | 91 | Bihar Student Credit Card Scheme | db_ok | 5 | 21/21 | 1.00 |
| 67 | 92 | Pratyasha Scheme- West Bengal | db_ok | 6 | 29/29 | 1.00 |
| 68 | 93 | Shaikshanik Chatravriti Yojana | db_ok | 4 | 18/18 | 1.00 |
| 69 | 94 | National Award For Senior Citizens (vayoshreshtha Samman): Iconic Mother | db_ok | 17 | 42/42 | 1.00 |
| 70 | 95 | Scheme For Subsidy On Interest For Establishment Of 1 To 20 Milch Animal Farm | db_ok | 5 | 19/19 | 1.00 |
| 71 | 96 | National Award For Senior Citizens (Vayoshreshtha Samman): Lifetime Achievement | db_ok | 8 | 16/16 | 1.00 |
| 72 | 97 | Biotechnology Career Advancement And Re-orientation (BioCARe) Programme For Women Scientists | db_ok | 32 | 99/99 | 1.00 |
| 73 | 98 | Chief Minister Divyangjan Empowerment Scheme (Sambal) | db_ok | 5 | 18/18 | 1.00 |
| 74 | 99 | Uttam Pashu Puraskar Yojana | db_ok | 3 | 13/13 | 1.00 |
| 75 | 100 | Community Canning & Training On Fruit Preservation | db_ok | 4 | 16/16 | 1.00 |
| 76 | 101 | Madilu Kit | db_ok | 5 | 19/19 | 1.00 |
| 77 | 102 | Pratibha Kiran Scholarship | db_ok | 5 | 19/19 | 1.00 |
| 78 | 103 | Residential School For Blinds | db_ok | 8 | 28/28 | 1.00 |
| 79 | 104 | Chief Minister’s Free Cancer Chemotherapy Scheme | db_ok | 1 | 7/7 | 1.00 |
| 80 | 105 | Saraswati Cycle Yojana | db_ok | 7 | 25/25 | 1.00 |
| 81 | 106 | Medical Assistance (APB&OCWWB) | db_ok | 5 | 19/19 | 1.00 |
| 82 | 107 | Interest Subvention Scheme For Housing Loan For Regular State Government Employee Under APUN GHAR | jsonl_nvidia | 8 | 18/18 | 1.00 |
| 83 | 108 | Exposure Visits To The Assam Legislative Assembly | db_ok | 9 | 17/17 | 1.00 |
| 84 | 109 | Cash Award (APB&OCWWB) | db_ok | 6 | 22/22 | 1.00 |
| 85 | 110 | Transgender Pension Scheme | db_ok | 5 | 21/21 | 1.00 |
| 86 | 111 | Pathani Samanta Mathematics Talent (Class - 11 To 12) | db_ok | 16 | 26/26 | 1.00 |
| 87 | 112 | Direct Lending Scheme | db_ok | 9 | 31/31 | 1.00 |
| 88 | 113 | State Post-metric Scholarship For Disabled | db_ok | 12 | 42/42 | 1.00 |
| 89 | 114 | Industrial Skill Development Allowance To The New Employees Employed In Industries In H.p | db_ok | 9 | 29/29 | 1.00 |
| 90 | 115 | Merit Awards | db_ok | 7 | 25/25 | 1.00 |
| 91 | 116 | LIDCOM Gattai Stall Scheme | db_ok | 8 | 28/28 | 1.00 |
| 92 | 117 | Opening And Running Junior Colleges For VJNT Students Run By Voluntary Agencies | db_ok | 9 | 33/33 | 1.00 |
| 93 | 118 | Unemployment Allowance Scheme | llm_missing_run | 18 | 54/54 | 1.00 |
| 94 | 119 | Mukhyamantri Yuba Yogayog Yojana-Special | db_ok | 7 | 25/25 | 1.00 |
| 95 | 120 | The Scheme Of State Award For Disabled | db_ok | 8 | 30/30 | 1.00 |
| 96 | 121 | Post-Matric Scholarship To VJNT Students - Maharashtra | db_ok | 21 | 63/63 | 1.00 |
| 97 | 122 | Merit Cum Means Linked Financial Assistance Scheme | db_ok | 8 | 36/36 | 1.00 |
| 98 | 123 | Delhi Arogya Kosh | db_ok | 8 | 32/32 | 1.00 |
| 99 | 124 | Chief Minister’s Health Insurance Scheme - Nagaland | db_ok | 8 | 27/27 | 1.00 |
| 100 | 125 | Mukhya Mantri Krishi Sa Sajuli Yozana - Assam | db_ok | 8 | 32/32 | 1.00 |
| 101 | 126 | Higher Education And Skill Development Guarantee Scheme | db_ok | 5 | 20/20 | 1.00 |
| 102 | 127 | Chief Ministergi Artistesinggi Tengbang (CMAT): Support For Purchase Of Instruments / Equipment | llm_missing_run | 7 | 27/27 | 1.00 |
| 103 | 128 | Sikkim Grant Of Award To Transgender | db_ok | 5 | 19/19 | 1.00 |
| 104 | 129 | Indira Gandhi National Old Age Pension Scheme - Sikkim | llm_missing_run | 8 | 26/26 | 1.00 |
| 105 | 130 | Kanyashree Prakalpa | llm_missing_run | 11 | 41/41 | 1.00 |
| 106 | 131 | Aponar Apon Ghar | db_ok | 8 | 32/32 | 1.00 |
| 107 | 132 | Biju Yuva Sashaktikaran Yojana | db_ok | 3 | 13/13 | 1.00 |
| 108 | 133 | Chikitsa Pratipoorti Yojana | db_ok | 5 | 21/21 | 1.00 |
| 109 | 134 | Dr. Ambedkar Medhavi Chattar Sansodhit Yojna | db_ok | 10 | 35/35 | 1.00 |
| 110 | 135 | Aamar Dukan On Wheels | db_ok | 5 | 21/21 | 1.00 |
| 111 | 136 | Assam Abhinandan Education Loan Subsidy Scheme | db_ok | 3 | 15/15 | 1.00 |
| 112 | 137 | Mukhyamantri Mahila Utkarsh Yojana | db_ok | 6 | 24/24 | 1.00 |
| 113 | 138 | Krishak Bakri Palan Yojna | db_ok | 5 | 21/21 | 1.00 |
| 114 | 139 | Old Age Samman Allowance | db_ok | 4 | 20/20 | 1.00 |
| 115 | 140 | Skilled Youth Startup Scheme | db_ok | 11 | 39/39 | 1.00 |
| 116 | 141 | Shrama Shakthi Scheme | db_ok | 7 | 27/27 | 1.00 |
| 117 | 142 | Scholarship For Cadets Of Sainik School Imphal | db_ok | 4 | 16/16 | 1.00 |
| 118 | 143 | Modular Employable Skills | db_ok | 4 | 16/16 | 1.00 |
| 119 | 144 | Udyogini Scheme | llm_missing_run | 10 | 31/31 | 1.00 |
| 120 | 145 | Pradhan Mantri Dakshta Aur Kushalta Sampann Hitgrahi (PM-DAKSH) | llm_missing_run | 8 | 25/25 | 1.00 |
| 121 | 146 | Post Matric Scholarship Scheme For The Students Belonging To Scheduled Tribe For Studies In India | db_ok | 9 | 33/33 | 1.00 |
| 122 | 147 | Kalpana Chawla Chatravriti Yojana | db_ok | 5 | 19/19 | 1.00 |
| 123 | 148 | Internship Programme By The Ministry Of External Affairs | db_ok | 4 | 19/19 | 1.00 |
| 124 | 149 | Pre-Matric Scholarship | db_ok | 4 | 18/18 | 1.00 |
| 125 | 150 | ICAR Senior Research Fellowship For Post-Graduate Studies In Agricultural Sciences | db_ok | 11 | 52/52 | 1.00 |
| 126 | 151 | ICAR Junior Research Fellowship For Post-Graduate Studies In Agricultural Sciences | db_ok | 5 | 26/26 | 1.00 |
| 127 | 152 | Marriage Assistance For Legally Married Transgender Couples | db_ok | 6 | 22/22 | 1.00 |
| 128 | 153 | Distress Relief Fund For The Differently Abled (Medical Treatment) | llm_missing_run | 7 | 26/26 | 1.00 |
| 129 | 154 | Foster Care Scheme (Vatsalaya) | db_ok | 13 | 43/43 | 1.00 |
| 130 | 155 | Matru Jyothi - Financial Assistance For PwD Mothers | llm_missing_run | 6 | 24/24 | 1.00 |
| 131 | 156 | Allowance To Eunuchs Scheme | db_ok | 5 | 23/23 | 1.00 |
| 132 | 157 | Grant For Purchase Of Tools (HBOCWWB) | db_ok | 3 | 13/13 | 1.00 |
| 133 | 158 | Internship Scheme Of The Ministry Of Labour & Employment | db_ok | 3 | 13/13 | 1.00 |
| 134 | 159 | Indirect Tax Internship Scheme In Central Board Of Indirect Taxes And Customs (CBIC) | db_ok | 5 | 20/20 | 1.00 |
| 135 | 160 | National Solar Science Fellowship Programme | db_ok | 6 | 24/24 | 1.00 |
| 136 | 161 | National AIDS Control Organisation (NACO) Internship Programme | db_ok | 3 | 13/13 | 1.00 |
| 137 | 162 | Incentive To Girls | db_ok | 5 | 19/19 | 1.00 |
| 138 | 163 | Persons With Disabilities Scheme In Colleges: Financial Assistance To Visually Challenged Teachers | llm_missing_run | 4 | 16/16 | 1.00 |
| 139 | 164 | Devnarayan Pre-Matric Scholarship Scheme | db_ok | 7 | 27/27 | 1.00 |
| 140 | 165 | Summer Internship Scheme Of DGFT | db_ok | 10 | 28/28 | 1.00 |
| 141 | 166 | Widow B.Ed Scheme-Rajasthan | db_ok | 7 | 27/27 | 1.00 |
| 142 | 167 | Vijayamritham Scheme - Cash Award For Meritorious Children With Disabilities | llm_missing_run | 9 | 29/29 | 1.00 |
| 143 | 168 | Moovalur Ramamirtham Ammaiyar Ninaivu Marriage Assistance Scheme-1 | llm_missing_run | 8 | 35/35 | 1.00 |
| 144 | 169 | TEC Internship Scheme | db_ok | 5 | 20/20 | 1.00 |
| 145 | 170 | Financial Assistance to Purchase/Construct New Fishing Craft less than 26 feet for Fishing in Inland Waters of Goa | db_ok | 3 | 13/13 | 1.00 |
| 146 | 171 | Financial Assistance to Purchase Outboard Motor of 2HP to 5 HP for Fitting to the Fishing Canoe | db_ok | 3 | 13/13 | 1.00 |
| 147 | 172 | Vocational Education and Training Loan Scheme | db_ok | 4 | 20/20 | 1.00 |
| 148 | 173 | Swami Vivekananda Merit-cum-Means Scholarship | db_ok | 12 | 53/53 | 1.00 |
| 149 | 174 | Prime Minister’s Fellowship for Doctoral Research | db_ok | 5 | 19/19 | 1.00 |
| 150 | 175 | SERB International Research Experience | llm_missing_run | 11 | 33/33 | 1.00 |
| 151 | 176 | Grant Of Retention Scholarship to Scheduled Caste Girl Students | llm_missing_run | 8 | 31/31 | 1.00 |
| 152 | 177 | Award of Adhoc Merit Grant (Special Incentive) to Scheduled Caste Students | db_ok | 4 | 18/18 | 1.00 |
| 153 | 178 | Financial Assistance To Purchase Singel Net / Small Rampon Net & Its Accessories | db_ok | 6 | 22/22 | 1.00 |
| 154 | 179 | Technology Fellowship and Patent Promotion Scheme | db_ok | 1 | 7/7 | 1.00 |
| 155 | 180 | Coffee Development Programme in North Eastern Region: Quality Upgradation / Certification: Drying Yards | db_ok | 2 | 10/10 | 1.00 |
| 156 | 181 | Abdul Kalam Technology Innovation National Fellowship | db_ok | 7 | 27/27 | 1.00 |
| 157 | 182 | Long Term Fellowship under the Human Resource Development Programme for Health Research | db_ok | 6 | 24/24 | 1.00 |
| 158 | 183 | Coffee Development Programme in North Eastern Region: Quality Upgradation / Certification: Supply of Baby Pulpers | db_ok | 3 | 13/13 | 1.00 |
| 159 | 184 | Swatantrata Sainik Samman Pension Scheme | db_ok | 13 | 48/48 | 1.00 |
| 160 | 185 | ICMR- Post Doctoral Fellowship | db_ok | 9 | 40/40 | 1.00 |
| 161 | 186 | Safai Karmakar Bahay Rogi Chikitsa Sahayata Yojana | db_ok | 5 | 21/21 | 1.00 |
| 162 | 187 | OEC Pre-matric Educational Assistance | db_ok | 4 | 16/16 | 1.00 |
| 163 | 188 | Development of Choir Industries | db_ok | 2 | 10/10 | 1.00 |
| 164 | 189 | Yuva Srujan Puraskar (Navsarjan Chetana Puraskar) | db_ok | 5 | 21/21 | 1.00 |
| 165 | 190 | Asangathit Karmakaar Silai Machine Sahayata Yojana | db_ok | 8 | 28/28 | 1.00 |
| 166 | 191 | Nirmaan Shramik Mrtyu Evan Divyaang Sahaayata Yojana | db_ok | 4 | 16/16 | 1.00 |
| 167 | 192 | National Food Security Mission NFSM | db_ok | 2 | 12/12 | 1.00 |
| 168 | 193 | D. D. Kosambi Research Fellowship Scheme | db_ok | 6 | 27/27 | 1.00 |
| 169 | 194 | Mukhmantri Sehat Bima Yojana | db_ok | 2 | 10/10 | 1.00 |
| 170 | 195 | Cancer Suraksha Scheme | db_ok | 7 | 29/29 | 1.00 |
| 171 | 196 | KSCSTE Post-Doctoral Fellowship Programme | db_ok | 9 | 40/40 | 1.00 |
| 172 | 197 | Ashraya Adhar Scheme | llm_missing_run | 7 | 29/29 | 1.00 |
| 173 | 198 | Eklavya Prashikshan Yojana - Coaching To Scheduled Tribe Student Studying In Class Xth, XIth & XIIth | db_ok | 5 | 19/19 | 1.00 |
| 174 | 199 | Government of Goa State Scholarship to NDA Cadets | llm_missing_run | 6 | 27/27 | 1.00 |
| 175 | 200 | Kerala Biotechnology Re-Entry Fellowship | db_ok | 9 | 40/40 | 1.00 |
| 176 | 201 | Hiv / Aids Pension Scheme | db_ok | 3 | 13/13 | 1.00 |
| 177 | 202 | Unemployed Youth Employment Generation Programme | db_ok | 11 | 48/48 | 1.00 |
| 178 | 203 | Financial Assistance To Ex-Convicts | db_ok | 3 | 13/13 | 1.00 |
| 179 | 204 | Samagr Samajik Suraksha Pension Yojana | llm_missing_run | 8 | 31/31 | 1.00 |
| 180 | 205 | Super 5000 | db_ok | 6 | 22/22 | 1.00 |
| 181 | 206 | Jeevanam Self-Employment Scheme To Dependents Of Crime Victims | llm_missing_run | 6 | 22/22 | 1.00 |
| 182 | 207 | Educational Assistance To Children Of Prisoners (Pursuing Professional Course) | llm_missing_run | 9 | 31/31 | 1.00 |
| 183 | 208 | Award Of Scholarships To Young Artists In Different Cultural Fields | db_ok | 9 | 33/33 | 1.00 |
| 184 | 209 | Internship Programme Of The Wildlife Crime Control Bureau (MoEFCC) | db_ok | 4 | 18/18 | 1.00 |
| 185 | 210 | Central Vigilance Commission (CVC) Internship Scheme | db_ok | 4 | 16/16 | 1.00 |
| 186 | 211 | Usha Kiran Yojana | db_ok | 2 | 13/13 | 1.00 |
| 187 | 212 | Marriage Assistance To Daughters Of Differently Abled Parents (Parinayam-I) | llm_missing_run | 11 | 35/35 | 1.00 |
| 188 | 213 | Skill Development Scheme (PBAOCWWB) | db_ok | 6 | 26/26 | 1.00 |
| 189 | 214 | Indira Mahila Shakti Prashikshan Evam Kaushal Sanvardhan Yojna -RS-CIT | db_ok | 7 | 25/25 | 1.00 |
| 190 | 215 | Disability Pension (MBOCWWB) | db_ok | 5 | 19/19 | 1.00 |
| 191 | 216 | Assistance For Purchase of Aids/Appliances | llm_missing_run | 4 | 22/22 | 1.00 |
| 192 | 217 | Rashtriya Gram Swaraj Abhiyan - Internship Program | db_ok | 7 | 28/28 | 1.00 |
| 193 | 218 | Scheme for Pension Benefits to the Journalists/Photojournalists | db_ok | 5 | 25/25 | 1.00 |
| 194 | 219 | Nirman Shramikon ke Liye Vyavsayik Rin Par Byaj ki Punarbharan Yojana | db_ok | 5 | 19/19 | 1.00 |
| 195 | 220 | Free Medical Card for Media Persons | db_ok | 3 | 13/13 | 1.00 |
| 196 | 221 | The Andaman & Nicobar Islands Disability Allowance Scheme | llm_missing_run | 5 | 21/21 | 1.00 |
| 197 | 222 | Laxman Award / Rani Laxmi Bai Award Scheme | db_ok | 8 | 30/30 | 1.00 |
| 198 | 223 | Pension Benefit (ANBOCWWB) | db_ok | 6 | 26/26 | 1.00 |
| 199 | 224 | Nirman Shramik Avm Unke Aashrit Bacchon Dwara Bhartiya Rajasthan Prashasnik Seva Hetu Aayojit Pratibhabhik Yojana | db_ok | 6 | 24/24 | 1.00 |
| 200 | 225 | Supply of Agriculture Machineries Scheme | db_ok | 2 | 10/10 | 1.00 |
| 201 | 226 | “Training in Coir” Component of the "Development of Coir" Scheme | db_ok | 4 | 16/16 | 1.00 |
| 202 | 227 | "Advanced Training in Handicrafts" Component of the "Development of Handicrafts" Scheme | db_ok | 3 | 13/13 | 1.00 |
| 203 | 228 | Organic Manure Scheme | db_ok | 3 | 13/13 | 1.00 |
| 204 | 229 | Mukhyamantri Samajik Sahayata Prakalpa - Unorganized Workers | llm_missing_run | 14 | 49/49 | 1.00 |
| 205 | 230 | Agriculture Research Stations and Laboratories Scheme | db_ok | 2 | 10/10 | 1.00 |
| 206 | 231 | Agriculture Academic Studies Scheme | db_ok | 5 | 24/24 | 1.00 |
| 207 | 232 | Nirman Shramik Auzaar Toolkit Sahayata Yojana | db_ok | 4 | 16/16 | 1.00 |
| 208 | 233 | Indira Mahila Shakti Udyam Protsahan Yojana | db_ok | 6 | 24/24 | 1.00 |
| 209 | 234 | Indira Gandhi National Widow Pension Scheme-Madhya Pradesh | db_ok | 3 | 13/13 | 1.00 |
| 210 | 235 | Maintenance of Horti Hubs | db_ok | 3 | 15/15 | 1.00 |
| 211 | 236 | 6 Varsh Se Adhik Aayu Ke Bahuviklang Aur Mansik Roop Se Aviksit Nisaktjan Ke Liye Sahayata Anudan Yojana | llm_missing_run | 6 | 24/24 | 1.00 |
| 212 | 237 | Grant of Transport Allowance to Differently Abled Persons | llm_missing_run | 9 | 35/35 | 1.00 |
| 213 | 238 | Assistance to Scheduled Caste Farmers for Installation of Submersible / Centrifugal Motor Pumpsets With Accessories | db_ok | 10 | 36/36 | 1.00 |
| 214 | 239 | Mahila Samman Savings Certificate | db_ok | 8 | 24/24 | 1.00 |
| 215 | 240 | Aravanaippu Illam | db_ok | 3 | 15/15 | 1.00 |
| 216 | 241 | Divyang Shiksha Protsahan Yojana | llm_missing_run | 6 | 24/24 | 1.00 |
| 217 | 242 | Post Harvest Marketing Scheme | db_ok | 3 | 15/15 | 1.00 |
| 218 | 243 | “Medical Camps (Allopathy and Indian systems of Medicine)" under Grant-in-Aid to Pondicherry Society for the Care of the Aged (PONCARE) | db_ok | 3 | 17/17 | 1.00 |
| 219 | 244 | SERB - POWER Research Grants | db_ok | 7 | 25/25 | 1.00 |
| 220 | 245 | Awasiya Vidyala Yojana | db_ok | 3 | 13/13 | 1.00 |
| 221 | 246 | Financial Assistance to Poor Scheduled Caste People Suffering From Prolonged Diseases | db_ok | 5 | 25/25 | 1.00 |
| 222 | 247 | Award of Pre-matric Scholarship to the Students Whose Parents Are Engaged in Unclean Occupation | db_ok | 5 | 19/19 | 1.00 |
| 223 | 248 | Biju Patnaik Bravery Award | db_ok | 5 | 19/19 | 1.00 |
| 224 | 249 | AICTE-LILAVATI AWARD | db_ok | 5 | 19/19 | 1.00 |
| 225 | 250 | Supply of Prosthetic Appliances to Differently Abled Persons | llm_missing_run | 4 | 20/20 | 1.00 |
| 226 | 251 | Supply of Invalid Carriages (Motorized Tri-cycles) to the Persons With Disabilities | llm_missing_run | 7 | 25/25 | 1.00 |
| 227 | 252 | Rashtriya Vigyan Puraskar | db_ok | 6 | 20/20 | 0.83 |
| 228 | 253 | Grant of Financial Assistance to Differently Abled Person | llm_missing_run | 6 | 26/26 | 1.00 |
| 229 | 254 | Opening and Maintenance of Boys and Girls Hostels | llm_missing_run | 6 | 20/20 | 1.00 |
| 230 | 255 | National Grassroots Innovation and Outstanding Traditional Knowledge Awards | db_ok | 6 | 22/22 | 1.00 |
| 231 | 256 | Balika Samrithi Yojana | llm_missing_run | 7 | 25/25 | 1.00 |
| 232 | 257 | Educational Allowances to the Children of Widows | llm_missing_run | 7 | 25/25 | 1.00 |
| 233 | 258 | Grant of Subsidy for Procurement of Vehicle | db_ok | 8 | 28/28 | 1.00 |
| 234 | 259 | Subsidy for the Purchase of Wooden/Fiber Reinforced Plastic/Steel Mechanised Boats | db_ok | 11 | 44/44 | 1.00 |
| 235 | 260 | Widow Pension (CBOCWWB) | db_ok | 10 | 34/34 | 1.00 |
| 236 | 261 | Scholarship to the Ward of Beneficiary (CBOCWWB) | db_ok | 6 | 24/24 | 1.00 |
| 237 | 262 | Amma Two Wheeler Scheme for Working Women | db_ok | 8 | 30/30 | 1.00 |
| 238 | 263 | Mukhya mantri Krishak Udyami Yojana | db_ok | 5 | 19/19 | 1.00 |
| 239 | 264 | Widow Pension-West Bengal | llm_missing_run | 9 | 33/33 | 1.00 |
| 240 | 265 | Biotechnology Ignition Grant Scheme | db_ok | 9 | 31/31 | 1.00 |
| 241 | 266 | Green Business Scheme | db_ok | 2 | 10/10 | 1.00 |
| 242 | 267 | Mukhyamantri Shramik Siyaan Sahayata Yojana | db_ok | 3 | 13/13 | 1.00 |
| 243 | 268 | Bina Mulya Samajik Suraksha Yojana | llm_missing_run | 8 | 21/21 | 1.00 |
| 244 | 269 | Thakur Sen Negi Utkrisht Chatravriti Yojana | db_ok | 7 | 25/25 | 1.00 |
| 245 | 270 | Anti Bird Net | db_ok | 4 | 16/16 | 1.00 |
| 246 | 271 | Full Medical Checkup Assistance Scheme- Gujarat Labour Welfare Board | db_ok | 5 | 24/24 | 1.00 |
| 247 | 272 | Mumkin - Livelihood Generation Scheme | db_ok | 5 | 19/19 | 1.00 |
| 248 | 273 | Spectacle Grant (Sainik Welfare) | db_ok | 5 | 19/19 | 1.00 |
| 249 | 274 | Scheme of Awarding Porkizhi to the Indigent Kalaimamani Awardee Artists | llm_missing_run | 6 | 24/24 | 1.00 |
| 250 | 275 | Scheme of Encouragement to Young Artists | llm_missing_run | 7 | 20/20 | 1.00 |

### Artifacts written

| File | Contents |
|---|---|
| `data/scope250/rules_250.json` | all 250 final rule models |
| `data/scope250/rules/<id>.json` | one file per scheme |
| `data/scope250/attributes_250.json` | attribute classification and reuse |
| `data/scope250/validation_250.json` | full test-case results per scheme |
| `data/scope250/scheme_summary_250.json` | per-scheme counts |
| `data/scope250/TRACEABILITY_250.md` | source-to-extraction tables |
| `data/scope250/traceability_250.json` | machine-readable traceability |
| `data/scope250/SEMANTIC_AUDIT_250.md` | source-vs-rules semantic review flags |
| `data/scope250/ATTRIBUTE_SPECIFICITY_AUDIT_250.md` | attribute-specificity review flags |
| `data/scope250/LIFECYCLE_AUDIT_250.md` | active/closed/expired status and dates |
| `data/scope250/EXCEPTION_REGISTER_250.md` | unresolved high/medium issues and actions |
| `data/scope250/custom_attributes_250.json` | custom registry, types, DB registration |
| `data/scope250/manifest.json` | provenance, catalogue hash, totals |
| `data/scope250/llm_missing/` | new extractions + ledger + new attribute definitions |