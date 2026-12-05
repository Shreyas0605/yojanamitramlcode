# Deduplicated extraction classification after the first 250

## Count and classification

- First scope: **250 schemes have saved rule models**; statuses in those models: 229 `ok`, 11 `curated`, 10 `incomplete`.
- Additional unique schemes with saved extraction output: **169** = **146** ledger `ok` + **23** ledger `incomplete` only.
- Therefore, first batch plus later output-bearing unique schemes: **419 schemes with saved output**. This is a count of saved extraction/rule output, not semantic approval.
- Additional unique schemes attempted but with no saved extraction: **9** provider-unavailable only.
- Duplicate attempts/retries are deduplicated by scheme ID. A scheme with any `ok` result is classified complete even if a separate retry later became incomplete.

## Were these all done today?

The ledger dates for the 169 additional output-bearing schemes are: **4** on 2026-12-03, **163** on 2026-12-04, **2** on No timestamp in ledger. Dates are Asia/Kolkata conversions of ledger timestamps; two successful records lack timestamps. The project files contain no Dec 5 extraction timestamp, so these records are from Dec 3–4 (mostly Dec 4), not a new Dec 5 run.

## Complete extraction results (`ok`)

| Scheme ID | Scheme | Recorded date (IST) | Run ledger | Attempts |
|---:|---|---|---|---:|
| 276 | Maternity Assistance Scheme- Gujarat Labour Welfare Board | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 5 |
| 277 | National Handicrafts Development Programme: Direct Benefit to Artisans - Supports to Artisans in Indigent Circumstances | 2026-12-03 | `controlled_fix4_v4_extract/llm_missing/_ledger.json` | 11 |
| 278 | Scholarship/Stipend to SC Students for ITI/Professional Courses (Swami Vivekanand Scholarship) | 2026-12-03 | `controlled_parallel_v2/251_265/llm_missing/_ledger.json` | 5 |
| 279 | Cash Grant in lieu of Sewing Machine | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 5 |
| 280 | Walk In Tunnel | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 5 |
| 281 | Tablet Assistance to Scheduled Caste Students of 12th Standard | 2026-12-03 | `controlled_parallel_v2/251_265/llm_missing/_ledger.json` | 4 |
| 282 | Meghalaya Agriculture Response Vehicle Scheme | 2026-12-03 | `controlled_fix4_extract/llm_missing/_ledger.json` | 10 |
| 283 | Go-Green Three Wheelers Scheme (GBOCWWB) | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 4 |
| 284 | Krishi Yantra | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 4 |
| 285 | Scheme of Giving Awards to Eminent Artists - Kalai Ilamani Award | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 4 |
| 286 | Relief under Natural Calamity / Pandemic Period (PBAOCWWB) | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 4 |
| 287 | Government Working Women’s Hostel | No timestamp in ledger | `controlled_fix4/251_265/llm_missing/_ledger.json` | 10 |
| 288 | Funeral Assistance Scheme (PULWS) | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 4 |
| 289 | Suraksha Laghu Evan Simant Vriddhajan Krishak Samman Pension Yojana | No timestamp in ledger | `controlled_fix4/251_265/llm_missing/_ledger.json` | 9 |
| 290 | Chief Minister’s Girl Child Protection Scheme-II | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 4 |
| 291 | Pension Plan (MBOCWWB) | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 2 |
| 292 | Lakshya Scheme | 2026-12-04 | `gemini_extractions_from_here/pilot5_20261204/_ledger.json` | 3 |
| 293 | Mukhyamantri Sports Development Scheme - Retired Person | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 2 |
| 294 | Mukhyamantri Raut, Charavaaha Evan Doodh Duhane Vaale Saayakal Sahaayata Yojana | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 2 |
| 295 | KSCSTE Emeritus Scientist Scheme | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 2 |
| 296 | Marriage Grant Scheme | 2026-12-04 | `gemini_extractions_from_here/pilot5_20261204/_ledger.json` | 3 |
| 297 | Mai Bhago Vidya Scheme | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 2 |
| 298 | Surgical Grant For The Prevention Of Disability | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 2 |
| 299 | Marriage Incentive Reward Scheme | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 2 |
| 300 | Financial Assistance for the Purchase of Lifejackets and Lifebuoys for Fishermen | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 2 |
| 301 | Supply of Insulated Boxes | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 2 |
| 302 | Financial Assistance for Purchase of Stake Net and its Accessories | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 2 |
| 303 | Bharati Scheme for Education - 1st Class to 5th Class | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 2 |
| 304 | Veda Vyasa Scheme for Vedic Education | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 2 |
| 305 | National Centre for Earth Science Studies Internship Scheme | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 2 |
| 306 | IMA Nongthangleima Yaipha Tengbang Scheme | 2026-12-04 | `gemini_extractions_from_here/pilot5_20261204/_ledger.json` | 4 |
| 307 | Scheme for Celebration of Birth/death Anniversary of Eminent Personalities | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 2 |
| 308 | Skill Development for the Construction Workers | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 2 |
| 309 | Indira Gandhi Pyari Behna Sukh-Samman Nidhi Yojana | 2026-12-04 | `controlled_parallel_v3/266_515/deepseek_batch/_ledger.json` | 2 |
| 310 | Poultry Farming Scheme (HSFDC) | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 2 |
| 311 | Partial Disability Benefit for the Construction Workers | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 2 |
| 312 | Subsidy for Disabled Young Professionals | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 2 |
| 313 | PMMSY: Establishment of Medium RAS / Biofloc culture system - Haryana | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 2 |
| 314 | National Family Benefit Scheme for BPL Families | 2026-12-04 | `gemini_extractions_from_here/pilot5_20261204/_ledger.json` | 3 |
| 315 | National Centre for Communication Security (NCCS) Research Associates Scheme | 2026-12-04 | `gemini_extractions_from_here/pilot5_20261204/_ledger.json` | 3 |
| 316 | Chhattisgarh Yuva Suchna Kranti Yojana | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 2 |
| 317 | Mukhyamantri Balika Protsahan Yojana (Matriculation) | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 2 |
| 318 | Mukhyamantri Balika Protsahan Yojana (Intermediate Pass) | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 2 |
| 319 | Mukhyamantri Balika Cycle Yojna | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 2 |
| 320 | Sanctioning of Touch Phone to Hearing Challenged – Speech Impaired | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 2 |
| 321 | Khadya Suraksha Yojana | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 1 |
| 322 | Bima Yojana - Direct Benefit to Artisan | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 2 |
| 323 | Arunachal Pradesh Entrepreneurship Challenge | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 1 |
| 324 | Development Support for Coffee in Traditional Areas, Non-Traditional Area and North Eastern Region : Farmers Producer Organizations (FPOs) | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 2 |
| 325 | Mukhyamantri Kishori Swasthya Yojna | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 1 |
| 326 | Sanction of Laptops - Andhra Pradesh | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 1 |
| 329 | RMEWF-Financial Assistance For Ex-Servicemen In Penury | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 1 |
| 330 | Loan Based Schemes For Safai Karamchari - Education Loan Scheme (ELS) | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 2 |
| 331 | Loan based Scheme for Pay and Use Community Toilets | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 1 |
| 332 | Scheme to Provide Financial Assistance for Translation of Scholarly Works | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 1 |
| 333 | Pradhan Mantri Matsya Sampada Yojana: Refrigerated Vehicles – Haryana | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 1 |
| 334 | Intensive Fisheries Development Programme - Subsidy on Commercial Four-Wheeler Vehicles | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 1 |
| 335 | Mukhya Mantri Matritva Sahayata Yojana | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 1 |
| 336 | Foreign Study Loan Scheme (GUEEDC) | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 1 |
| 337 | MICRO FINANCE (Gopalak Nigam) | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 1 |
| 338 | Punjabi Language Scholarship Scheme | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 1 |
| 339 | Chief Minister Sustainable Agriculture Irrigation Scheme - Magel Tyala Shettale (Individual Farm Pond) | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 2 |
| 341 | Inter-state Border Areas Development Programme | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 1 |
| 342 | Capacity Building For Service Providers - Entrepreneurship Programme | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 2 |
| 343 | Male Pig Distribution Scheme | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 1 |
| 344 | Paddy Transplantor Machine se Dhan Ropayee par Anudan | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 1 |
| 345 | Distribution of Horticulture Kit to Urban and Rural Areas | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 1 |
| 346 | Sabooj Sathi | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 2 |
| 347 | Scheme of Financial Assistance to New Writers of Gujarati Language and Literature for Publishing Original Works of Creative and Fine Literature | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 1 |
| 348 | Intensive Fisheries Development Programme - Subsidy on Purchase of Fishing Nets (Scheduled Caste) | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 1 |
| 349 | PMMSY: Establishment of small RAS /Biofloc culture system - Haryana | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 1 |
| 350 | Working Women Hostel | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 1 |
| 351 | PMMSY: Establishment of large RAS / Biofloc culture system - Haryana | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 1 |
| 352 | NEW SWARNIMA (Gopalak Nigam) | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 1 |
| 353 | Rajya Dairy Udhyamita Vikas Yojna | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 1 |
| 354 | State Goat Entrepreneurship Development Scheme | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 1 |
| 355 | Mukhya Mantri Balika Poshak Yojna | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 1 |
| 356 | Scholarship Scheme for Girl Children of Jute Mills / MSMEs Workers | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 1 |
| 357 | National Award For Senior Citizens (vayoshreshtha Samman): Sports And Adventure | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 1 |
| 359 | Incubation Scheme | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 1 |
| 360 | National Action for Mechanised Sanitation Ecosystem (NAMASTE) - "Emergency Response Sanitation Unit (ERSU) Formation and Functionalisation" | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 1 |
| 361 | Education Loan Scheme under NSFDC- Haryana | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 2 |
| 363 | Scheme of Grant-in-Aid to Voluntary and other Organizations Working for Scheduled Castes | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 1 |
| 366 | Pradhan Mantri Matsya Sampada Yojana (PMMSY-Inland): Large Biofloc Establishment Culture System - Gujarat | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 1 |
| 367 | Scheme for Construction of Ideal Fish Pond in Hilly Areas | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 1 |
| 368 | Pradhan Mantri Awas Yojana – Urban: Individual House Construction Component - Beneficiary Led Construction (BLC) Uttarakhand | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 1 |
| 369 | Construction of NABARD-Funded Minor Irrigation Projects - Uttarakhand | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 1 |
| 373 | Establishment of Cell for SC/ST | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 1 |
| 374 | Youth and Eco Club | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 1 |
| 382 | Scheduled Castes Unsalaried Credit Co-operative Society and Credit and Supply Co-operative Scheme for Providing Managerial Assistance and Computer–Furniture to the Society | 2026-12-04 | `nvidia_legacy_keys_15_20261204/_ledger.json` | 5 |
| 383 | COP-37 (General Area) 50% Capital Subsidy Scheme for Project of Taluka & District Co-op. Purchase Sale Union | 2026-12-04 | `nvidia_legacy_keys_15_20261204/_ledger.json` | 5 |
| 384 | Incentive Scheme for Establishment of New Super Specialty Hospital in Private Sector | 2026-12-04 | `controlled_parallel_v3/266_515/deepseek_batch/_ledger.json` | 5 |
| 389 | Fodder Development Scheme For Gram Panchayat, Gaushala And Panjarpol Having Gauchar Land | 2026-12-04 | `nvidia_legacy_keys_15_20261204/_ledger.json` | 1 |
| 391 | Assistance to Scheduled Castes for Fisheries | 2026-12-04 | `nvidia_legacy_keys_15_20261204/_ledger.json` | 1 |
| 392 | To Increase Fish Seed Production and Inland Fisheries Equipment in Non-Tribal Areas | 2026-12-04 | `nvidia_legacy_keys_15_20261204/_ledger.json` | 1 |
| 393 | Ashadeepa Scheme | 2026-12-04 | `nvidia_legacy_keys_15_20261204/_ledger.json` | 2 |
| 394 | Leather Training Scheme - Rajasthan | 2026-12-04 | `controlled_parallel_v3/266_515/deepseek_batch/_ledger.json` | 1 |
| 395 | Construction of Dudhghar/ Godown (Scheduled Caste Area) | 2026-12-04 | `controlled_parallel_v3/266_515/deepseek_batch/_ledger.json` | 1 |
| 445 | "Infrastructure Subsidy" under "Motivation of Entrepreneurs to Start Industries and Fiscal Assistance to Industries" | 2026-12-04 | `controlled_parallel_v3/266_515/deepseek_batch/_ledger.json` | 1 |
| 479 | Pradhan Mantri Matsya Sampada Yojana | 2026-12-04 | `most_important_schemes_run_20261204/_ledger.json` | 1 |
| 485 | Pradhan Mantri Formalisation Of Micro Food Processing Enterprises | 2026-12-04 | `most_important_schemes_run_20261204/_ledger.json` | 1 |
| 618 | Pradhan Mantri Jan Dhan Yojana | 2026-12-04 | `most_important_schemes_run_20261204/_ledger.json` | 1 |
| 619 | Pradhan Mantri Gram Sadak Yojana | 2026-12-04 | `most_important_schemes_run_20261204/_ledger.json` | 1 |
| 621 | Deendayal Antyodaya Yojana - National Rural Livelihoods Mission | 2026-12-04 | `most_important_schemes_run_20261204/_ledger.json` | 1 |
| 861 | National Beekeeping & Honey Mission | 2026-12-04 | `most_important_schemes_run_20261204/_ledger.json` | 1 |
| 888 | Deen Dayal Upadhyay Grameen Kaushalya Yojana | 2026-12-04 | `most_important_schemes_run_20261204/_ledger.json` | 1 |
| 1023 | Prime Minister's Employment Generation Programme | 2026-12-04 | `most_important_schemes_run_20261204/_ledger.json` | 1 |
| 1030 | Pradhan Mantri Mudra Yojana | 2026-12-04 | `most_important_schemes_run_20261204/_ledger.json` | 1 |
| 1092 | Pradhan Mantri Awaas Yojana - Gramin | 2026-12-04 | `most_important_schemes_run_20261204/_ledger.json` | 1 |
| 1093 | Pradhan Mantri Awas Yojana - Urban | 2026-12-04 | `most_important_schemes_run_20261204/_ledger.json` | 1 |
| 1094 | One Nation One Ration Card | 2026-12-04 | `most_important_schemes_run_20261204/_ledger.json` | 1 |
| 1095 | Pradhan Mantri Garib Kalyan Anna Yojana | 2026-12-04 | `most_important_schemes_run_20261204/_ledger.json` | 1 |
| 1212 | PM – Surya Ghar: Muft Bijli Yojana | 2026-12-04 | `most_important_schemes_run_20261204/_ledger.json` | 1 |
| 1227 | Bhagyalaxmi Scheme | 2026-12-04 | `most_important_schemes_run_20261204/_ledger.json` | 1 |
| 1230 | National Family Benefit Scheme | 2026-12-04 | `most_important_schemes_run_20261204/_ledger.json` | 1 |
| 1231 | Ayushman Bharat - Pradhan Mantri Jan Arogya Yojana | 2026-12-04 | `most_important_schemes_run_20261204/_ledger.json` | 1 |
| 1290 | Pradhan Mantri Shram Yogi Maan-dhan | 2026-12-04 | `most_important_schemes_run_20261204/_ledger.json` | 1 |
| 1354 | Pradhan Mantri Kisan Samman Nidhi | 2026-12-04 | `most_important_schemes_run_20261204/_ledger.json` | 1 |
| 1388 | Pradhan Mantri Kisan Maandhan Yojana | 2026-12-04 | `most_important_schemes_run_20261204/_ledger.json` | 1 |
| 1897 | Centrally Sponsored Scheme of Post-Matric Scholarship for OBC Students for studying in India | 2026-12-04 | `most_important_schemes_run_20261204/_ledger.json` | 1 |
| 1929 | Pradhan Mantri Ujjwala Yojana 2.0 | 2026-12-04 | `most_important_schemes_run_20261204/_ledger.json` | 1 |
| 1964 | Vidyasiri food And Accommodation Scholarship Scheme | 2026-12-04 | `most_important_schemes_run_20261204/_ledger.json` | 1 |
| 1990 | Kisan Credit Card | 2026-12-04 | `most_important_schemes_run_20261204/_ledger.json` | 1 |
| 2001 | AICTE – Saksham Scholarship Scheme For Specially-Abled Student (Diploma) | 2026-12-04 | `most_important_schemes_run_20261204/_ledger.json` | 1 |
| 2604 | National Fellowship & Scholarship For Higher Education Of Scheduled Tribe (ST) Students | 2026-12-04 | `most_important_schemes_run_20261204/_ledger.json` | 1 |
| 2607 | NSAP - Indira Gandhi National Old Age Pension Scheme | 2026-12-04 | `most_important_schemes_run_20261204/_ledger.json` | 1 |
| 2612 | PM Street Vendor’s AtmaNirbhar Nidhi (PM SVANidhi) | 2026-12-04 | `most_important_schemes_run_20261204/_ledger.json` | 1 |
| 2613 | National Apprenticeship Promotion Scheme-2 | 2026-12-04 | `most_important_schemes_run_20261204/_ledger.json` | 1 |
| 2614 | Janani Shishu Suraksha Karyakram | 2026-12-04 | `most_important_schemes_run_20261204/_ledger.json` | 1 |
| 2778 | Janani Suraksha Yojana (JSY) | 2026-12-04 | `most_important_schemes_run_20261204/_ledger.json` | 1 |
| 2941 | Arivu Education Loan Scheme | 2026-12-04 | `most_important_schemes_run_20261204/_ledger.json` | 1 |
| 3099 | Post-Matric Scholarship for SC students | 2026-12-04 | `most_important_schemes_run_20261204/_ledger.json` | 1 |
| 3222 | AICTE-Swanath Scholarship Scheme For Students | 2026-12-04 | `most_important_schemes_run_20261204/_ledger.json` | 1 |
| 3236 | AICTE – Saksham Scholarship Scheme For Specially-Abled Student (Degree) | 2026-12-04 | `most_important_schemes_run_20261204/_ledger.json` | 1 |
| 3780 | Central Sector Scheme of National Fellowship for Providing Fellowship to Scheduled Caste Students to Pursue M.Phil. & PhD | 2026-12-04 | `most_important_schemes_run_20261204/_ledger.json` | 1 |
| 3796 | PM Vishwakarma | 2026-12-04 | `most_important_schemes_run_20261204/_ledger.json` | 1 |
| 3852 | The Post-Matric Scholarship For Scheduled Tribes Students | 2026-12-04 | `most_important_schemes_run_20261204/_ledger.json` | 1 |
| 3879 | National Agriculture Market | 2026-12-04 | `most_important_schemes_run_20261204/_ledger.json` | 1 |
| 3893 | Atal Pension Yojana | 2026-12-04 | `most_important_schemes_run_20261204/_ledger.json` | 1 |
| 3897 | PM POSHAN - Prime Minister's Overarching Scheme For Holistic Nourishment | 2026-12-04 | `most_important_schemes_run_20261204/_ledger.json` | 1 |
| 3898 | Pragati Scholarship Scheme For Girl Students (Technical Diploma) | 2026-12-04 | `most_important_schemes_run_20261204/_ledger.json` | 1 |
| 3899 | National Overseas Scholarship For Scheduled Caste Etc. Candidates | 2026-12-04 | `most_important_schemes_run_20261204/_ledger.json` | 1 |
| 3900 | Pragati Scholarship Scheme For Girl Students (Technical Degree) | 2026-12-04 | `most_important_schemes_run_20261204/_ledger.json` | 1 |
| 4328 | Stand-Up India | 2026-12-04 | `most_important_schemes_run_20261204/_ledger.json` | 1 |
| 4408 | National Renewable Energy Fellowship Scheme | 2026-12-04 | `combined_list299_deepseek_20261204/remaining_4408/_ledger.json` | 1 |
| 4521 | Pradhan Mantri Uchchatar Shiksha Protsahan (PM-USP) Central Sector Scheme of Scholarship for College and University students | 2026-12-04 | `most_important_schemes_run_20261204/_ledger.json` | 1 |

## Partial extraction results (`incomplete` only)

| Scheme ID | Scheme | Recorded date (IST) | Run ledger | Attempts |
|---:|---|---|---|---:|
| 327 | GROUP WORKSHED SCHEME | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 2 |
| 328 | Comprehensive Handicrafts Cluster Development Programme | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 2 |
| 340 | Kisan Vikas Patra Scheme | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 2 |
| 358 | Startup India Seed Fund Scheme- For Incubators | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 2 |
| 362 | Scheme for Assistance to Micro, Small and Medium Enterprises (MSME): Assistance for Interest Subsidy (Service Sector) | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 2 |
| 364 | Ayush Oushadhi Gunvatta Evam Uttpadan Samvardhan Yojana | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 2 |
| 365 | Bharat Steel Awards | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 2 |
| 370 | IT Incubation Centre - Information Technology Development Agency | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 2 |
| 371 | House of Himalayas | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 2 |
| 372 | The Wired Internet Scheme for Information and Communication Technology Laboratory in Schools in the State of Goa | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 2 |
| 375 | Establishment of Cow Shelters | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 2 |
| 376 | Scheme of Financial Assistance to IHMs/FCIs/IITTM/ICI/NCHMCT/PSUs | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 1 |
| 377 | Akhil Bhartiya Kisan Mela and Krishi Udyog Pradarshani | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 2 |
| 378 | Assistance to Scheduled Castes for Fisheries: Scheme For Fish Sale Equipment - Gujarat | 2026-12-04 | `gemini_extractions_from_here/batch_251_500_20261204/_ledger.json` | 2 |
| 379 | Assistance to Scheduled Castes for Fisheries: Boat Net Gujarat | 2026-12-04 | `nvidia_legacy_keys_15_20261204/_ledger.json` | 4 |
| 380 | Assistance to Scheduled Castes for Fisheries: Fish Seed Stocking - Gujarat | 2026-12-04 | `nvidia_legacy_keys_15_20261204/_ledger.json` | 5 |
| 381 | Scheme for Granting Assistance to Processing Units in APMC (General Area) | 2026-12-04 | `nvidia_legacy_keys_15_20261204/_ledger.json` | 5 |
| 385 | Quality Certification Assistance Scheme | 2026-12-04 | `nvidia_legacy_keys_15_20261204/_ledger.json` | 2 |
| 386 | Construction of Sports Infrastructure Facilities (Badminton, Table Tennis, Squash, Indoor Cricket, Basketball, Volleyball, Football, Hockey, and Swimming) in Private Sector | 2026-12-04 | `nvidia_legacy_keys_15_20261204/_ledger.json` | 2 |
| 387 | Nalanda Award | 2026-12-04 | `nvidia_legacy_keys_15_20261204/_ledger.json` | 2 |
| 388 | Atma Nirbhar Pashu Palan Yojana | 2026-12-04 | `nvidia_legacy_keys_15_20261204/_ledger.json` | 1 |
| 390 | Technology Acquisition Assistance | 2026-12-04 | `nvidia_legacy_keys_15_20261204/_ledger.json` | 1 |
| 397 | Scheme to Provide Assistance to Processing Units in State Market Committees | 2026-12-04 | `controlled_parallel_v3/266_515/deepseek_batch/_ledger.json` | 1 |

## Attempts with no saved extraction

| Scheme ID | Scheme | Latest recorded date (IST) | Run ledger |
|---:|---|---|---|
| 399 | Gujarat Textile Policy: Power Tariff Subsidy (Fiscal Incentives to Labour Intensive Unit) | 2026-12-04 | `controlled_parallel_v3/266_515/deepseek_batch/_ledger.json` |
| 414 | Scheme of Assistance for Common Environment Infrastructure: Financial Assistance for Common Environmental Infrastructure Facilities | 2026-12-04 | `controlled_parallel_v3/266_515/deepseek_batch/_ledger.json` |
| 458 | Amended Technology Upgradation Fund | 2026-12-04 | `controlled_parallel_v3/266_515/deepseek_batch/_ledger.json` |
| 460 | Seed Capital Scheme | 2026-12-04 | `controlled_parallel_v3/266_515/deepseek_batch/_ledger.json` |
| 463 | Trademark Reimbursement Scheme | 2026-12-04 | `controlled_parallel_v3/266_515/deepseek_batch/_ledger.json` |
| 467 | Cultural Function And Production Grant Scheme | 2026-12-04 | `controlled_parallel_v3/266_515/deepseek_batch/_ledger.json` |
| 471 | Chief Minister's Adarsh Gram Yoiana 2017 | 2026-12-04 | `controlled_parallel_v3/266_515/deepseek_batch/_ledger.json` |
| 475 | National Handicrafts Development Programme: Infrastructure And Technology Support: URBAN HAAT | 2026-12-04 | `controlled_parallel_v3/266_515/deepseek_batch/_ledger.json` |
| 542 | Aatmanirbhar Gujarat Scheme for assistance to Large Industries and Thrust Sector: Assistance of Interest Subsidy | 2026-12-04 | `controlled_parallel_v3/266_515/deepseek_batch/_ledger.json` |

## The 64-scheme DeepSeek priority run

The run ledger `data/most_important_schemes_run_20261204/_ledger.json` records **64/64 `ok`**. I included these records in the ledger audit above. Deduplication against the first-250 scope shows **46 are additional scheme IDs** and **18 overlap the first 250**; therefore the 64 must not be added again as a separate 64 to the 169.

| Scheme ID | Scheme | Status | Count treatment |
|---:|---|---|---|
| 2 | Pradhan Mantri Jeevan Jyoti Bima Yojana (PMJJBY) | ok | Already in first 250 (deduplicated) |
| 3 | Pradhan Mantri Suraksha Bima Yojana (PMSBY) | ok | Already in first 250 (deduplicated) |
| 7 | Sukanya Samriddhi Yojana | ok | Already in first 250 (deduplicated) |
| 9 | Mahatma Gandhi National Rural Employment Guarantee Act (MGNREGA) | ok | Already in first 250 (deduplicated) |
| 11 | Pradhan Mantri Kaushal Vikas Yojana (PMKVY) | ok | Already in first 250 (deduplicated) |
| 13 | Swachh Bharat Mission (Gramin) | ok | Already in first 250 (deduplicated) |
| 14 | Jal Jeevan Mission | ok | Already in first 250 (deduplicated) |
| 15 | Pradhan Mantri Fasal Bima Yojana (PMFBY) | ok | Already in first 250 (deduplicated) |
| 17 | Soil Health Card Scheme | ok | Already in first 250 (deduplicated) |
| 18 | National Means-cum-Merit Scholarship | ok | Already in first 250 (deduplicated) |
| 22 | Pradhan Mantri Matru Vandana Yojana | ok | Already in first 250 (deduplicated) |
| 32 | Beti Bachao Beti Padhao | ok | Already in first 250 (deduplicated) |
| 43 | Karnataka Gruha Jyothi Scheme | ok | Already in first 250 (deduplicated) |
| 44 | Karnataka Gruha Lakshmi Scheme | ok | Already in first 250 (deduplicated) |
| 45 | Karnataka Shakti Scheme | ok | Already in first 250 (deduplicated) |
| 46 | Karnataka Anna Bhagya Scheme | ok | Already in first 250 (deduplicated) |
| 47 | Karnataka Yuva Nidhi Scheme | ok | Already in first 250 (deduplicated) |
| 141 | Shrama Shakthi Scheme | ok | Already in first 250 (deduplicated) |
| 479 | Pradhan Mantri Matsya Sampada Yojana | ok | Additional; included in the 169 |
| 485 | Pradhan Mantri Formalisation Of Micro Food Processing Enterprises | ok | Additional; included in the 169 |
| 618 | Pradhan Mantri Jan Dhan Yojana | ok | Additional; included in the 169 |
| 619 | Pradhan Mantri Gram Sadak Yojana | ok | Additional; included in the 169 |
| 621 | Deendayal Antyodaya Yojana - National Rural Livelihoods Mission | ok | Additional; included in the 169 |
| 861 | National Beekeeping & Honey Mission | ok | Additional; included in the 169 |
| 888 | Deen Dayal Upadhyay Grameen Kaushalya Yojana | ok | Additional; included in the 169 |
| 1023 | Prime Minister's Employment Generation Programme | ok | Additional; included in the 169 |
| 1030 | Pradhan Mantri Mudra Yojana | ok | Additional; included in the 169 |
| 1092 | Pradhan Mantri Awaas Yojana - Gramin | ok | Additional; included in the 169 |
| 1093 | Pradhan Mantri Awas Yojana - Urban | ok | Additional; included in the 169 |
| 1094 | One Nation One Ration Card | ok | Additional; included in the 169 |
| 1095 | Pradhan Mantri Garib Kalyan Anna Yojana | ok | Additional; included in the 169 |
| 1212 | PM – Surya Ghar: Muft Bijli Yojana | ok | Additional; included in the 169 |
| 1227 | Bhagyalaxmi Scheme | ok | Additional; included in the 169 |
| 1230 | National Family Benefit Scheme | ok | Additional; included in the 169 |
| 1231 | Ayushman Bharat - Pradhan Mantri Jan Arogya Yojana | ok | Additional; included in the 169 |
| 1290 | Pradhan Mantri Shram Yogi Maan-dhan | ok | Additional; included in the 169 |
| 1354 | Pradhan Mantri Kisan Samman Nidhi | ok | Additional; included in the 169 |
| 1388 | Pradhan Mantri Kisan Maandhan Yojana | ok | Additional; included in the 169 |
| 1897 | Centrally Sponsored Scheme of Post-Matric Scholarship for OBC Students for studying in India | ok | Additional; included in the 169 |
| 1929 | Pradhan Mantri Ujjwala Yojana 2.0 | ok | Additional; included in the 169 |
| 1964 | Vidyasiri food And Accommodation Scholarship Scheme | ok | Additional; included in the 169 |
| 1990 | Kisan Credit Card | ok | Additional; included in the 169 |
| 2001 | AICTE – Saksham Scholarship Scheme For Specially-Abled Student (Diploma) | ok | Additional; included in the 169 |
| 2604 | National Fellowship & Scholarship For Higher Education Of Scheduled Tribe (ST) Students | ok | Additional; included in the 169 |
| 2607 | NSAP - Indira Gandhi National Old Age Pension Scheme | ok | Additional; included in the 169 |
| 2612 | PM Street Vendor’s AtmaNirbhar Nidhi (PM SVANidhi) | ok | Additional; included in the 169 |
| 2613 | National Apprenticeship Promotion Scheme-2 | ok | Additional; included in the 169 |
| 2614 | Janani Shishu Suraksha Karyakram | ok | Additional; included in the 169 |
| 2778 | Janani Suraksha Yojana (JSY) | ok | Additional; included in the 169 |
| 2941 | Arivu Education Loan Scheme | ok | Additional; included in the 169 |
| 3099 | Post-Matric Scholarship for SC students | ok | Additional; included in the 169 |
| 3222 | AICTE-Swanath Scholarship Scheme For Students | ok | Additional; included in the 169 |
| 3236 | AICTE – Saksham Scholarship Scheme For Specially-Abled Student (Degree) | ok | Additional; included in the 169 |
| 3780 | Central Sector Scheme of National Fellowship for Providing Fellowship to Scheduled Caste Students to Pursue M.Phil. & PhD | ok | Additional; included in the 169 |
| 3796 | PM Vishwakarma | ok | Additional; included in the 169 |
| 3852 | The Post-Matric Scholarship For Scheduled Tribes Students | ok | Additional; included in the 169 |
| 3879 | National Agriculture Market | ok | Additional; included in the 169 |
| 3893 | Atal Pension Yojana | ok | Additional; included in the 169 |
| 3897 | PM POSHAN - Prime Minister's Overarching Scheme For Holistic Nourishment | ok | Additional; included in the 169 |
| 3898 | Pragati Scholarship Scheme For Girl Students (Technical Diploma) | ok | Additional; included in the 169 |
| 3899 | National Overseas Scholarship For Scheduled Caste Etc. Candidates | ok | Additional; included in the 169 |
| 3900 | Pragati Scholarship Scheme For Girl Students (Technical Degree) | ok | Additional; included in the 169 |
| 4328 | Stand-Up India | ok | Additional; included in the 169 |
| 4521 | Pradhan Mantri Uchchatar Shiksha Protsahan (PM-USP) Central Sector Scheme of Scholarship for College and University students | ok | Additional; included in the 169 |
