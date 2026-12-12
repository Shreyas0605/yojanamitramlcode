"""
Canonical attribute registry.

Every piece of information YojanaMitra knows about a citizen is an *attribute* with a
stable identifier. Static attributes are defined here; dynamic attributes (discovered
while reading scheme text, e.g. "holds a Nagaland Indigenous Inhabitant Certificate")
are stored in the `ym_attribute_definition` table and share the same shape.

For each attribute the registry defines:
  * data type and allowed options (with display labels and synonyms)
  * the plain-language question used when it must be asked
  * freshness (ttl_days: None = effectively permanent)
  * the legacy `user` table column it is mirrored to (write-through), if any
  * applicability (e.g. ration_card_type only applies if has_ration_card is true)
  * profile-form visibility rules (e.g. children questions hidden for never-married users)
  * `ask_via`: for derived attributes, the attribute to ask instead
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any, Iterable, Optional

BOOL, INT, FLOAT, ENUM, MULTI, DATE, TEXT = "bool", "int", "float", "enum", "multi_enum", "date", "text"
TYPES = {BOOL, INT, FLOAT, ENUM, MULTI, DATE, TEXT}

PERMANENT = None
YEAR = 365
TWO_YEARS = 730
THREE_YEARS = 1095


_DASH_RE = re.compile(r"[–—]")
_KEEP_RE = re.compile(r"[^a-z0-9&+.\- ]+")
_WS_RE = re.compile(r"\s+")
_KEY_CACHE: dict = {}


def _key(s: Any) -> str:
    """Normalisation key for synonym lookup."""
    if isinstance(s, str):
        hit = _KEY_CACHE.get(s)
        if hit is not None:
            return hit
    raw = s
    s = str(s).strip().lower()
    s = s.replace("₹", "").replace("&amp;", "&")
    s = _DASH_RE.sub("-", s)
    s = _KEEP_RE.sub(" ", s)
    s = _WS_RE.sub(" ", s).strip()
    if isinstance(raw, str) and len(_KEY_CACHE) < 50000:
        _KEY_CACHE[raw] = s
    return s


@dataclass(frozen=True)
class Option:
    value: str
    label: str
    synonyms: tuple = ()


@dataclass(frozen=True)
class Attr:
    id: str
    label: str
    type: str
    question: str
    category: str = "other"
    options: tuple = ()                 # tuple[Option]
    unit: Optional[str] = None
    min: Optional[float] = None
    max: Optional[float] = None
    ttl_days: Optional[int] = PERMANENT
    column: Optional[str] = None        # legacy user column (write-through)
    codec: Optional[str] = None         # yesno | int | float | text | enum | date | json_list | int_text
    applicable_if: Optional[dict] = None  # {"attr", "op", "value"}
    na_value: Any = None                # implied value when not applicable
    form_hidden_if: Optional[dict] = None  # profile-form rule; hidden => profile value invalidated
    ask_via: Optional[str] = None       # derived attribute: ask this attribute instead
    askable: bool = True
    inferable: bool = False             # may be inferred from other facts by the LLM
    help: str = ""
    ordinal: Optional[dict] = None      # enum value -> rank (ordered enums)
    dynamic: bool = False

    # ------------------------------------------------------------------ helpers
    def option_values(self) -> list[str]:
        return [o.value for o in self.options]

    def option_label(self, value: Any) -> str:
        for o in self.options:
            if o.value == value:
                return o.label
        return str(value)

    def public(self) -> dict:
        d = {
            "id": self.id, "label": self.label, "type": self.type, "question": self.question,
            "category": self.category, "unit": self.unit, "min": self.min, "max": self.max,
            "help": self.help, "dynamic": self.dynamic,
        }
        if self.options:
            d["options"] = [{"value": o.value, "label": o.label} for o in self.options]
        return d


def _opts(*items) -> tuple:
    out = []
    for it in items:
        value, label, *syn = it
        out.append(Option(value, label, tuple(syn[0]) if syn else ()))
    return tuple(out)


# --------------------------------------------------------------------------- #
# Vocabularies
# --------------------------------------------------------------------------- #
STATES = [
    ("andhra_pradesh", "Andhra Pradesh", ["ap", "andhra"]),
    ("arunachal_pradesh", "Arunachal Pradesh", ["ar", "arunachal"]),
    ("assam", "Assam", ["as"]),
    ("bihar", "Bihar", ["br"]),
    ("chhattisgarh", "Chhattisgarh", ["cg", "ct", "chattisgarh"]),
    ("goa", "Goa", ["ga"]),
    ("gujarat", "Gujarat", ["gj"]),
    ("haryana", "Haryana", ["hr"]),
    ("himachal_pradesh", "Himachal Pradesh", ["hp", "himachal"]),
    ("jharkhand", "Jharkhand", ["jh"]),
    ("karnataka", "Karnataka", ["ka"]),
    ("kerala", "Kerala", ["kl"]),
    ("madhya_pradesh", "Madhya Pradesh", ["mp"]),
    ("maharashtra", "Maharashtra", ["mh"]),
    ("manipur", "Manipur", ["mn"]),
    ("meghalaya", "Meghalaya", ["ml"]),
    ("mizoram", "Mizoram", ["mz"]),
    ("nagaland", "Nagaland", ["nl"]),
    ("odisha", "Odisha", ["od", "or", "orissa"]),
    ("punjab", "Punjab", ["pb"]),
    ("rajasthan", "Rajasthan", ["rj"]),
    ("sikkim", "Sikkim", ["sk"]),
    ("tamil_nadu", "Tamil Nadu", ["tn", "tamilnadu"]),
    ("telangana", "Telangana", ["ts", "tg"]),
    ("tripura", "Tripura", ["tr"]),
    ("uttar_pradesh", "Uttar Pradesh", ["up"]),
    ("uttarakhand", "Uttarakhand", ["uk", "ut", "uttaranchal"]),
    ("west_bengal", "West Bengal", ["wb", "bengal"]),
    ("andaman_nicobar", "Andaman & Nicobar Islands", ["an", "andaman and nicobar islands", "andaman and nicobar", "andaman & nicobar"]),
    ("chandigarh", "Chandigarh", ["ch"]),
    ("dnh_dd", "Dadra & Nagar Haveli and Daman & Diu", ["dn", "dd", "dadra and nagar haveli", "daman and diu", "dadra and nagar haveli and daman and diu", "daman & diu", "dadra & nagar haveli"]),
    ("delhi", "Delhi", ["dl", "nct of delhi", "new delhi", "national capital territory of delhi"]),
    ("jammu_kashmir", "Jammu & Kashmir", ["jk", "j&k", "jammu and kashmir"]),
    ("ladakh", "Ladakh", ["la"]),
    ("lakshadweep", "Lakshadweep", ["ld"]),
    ("puducherry", "Puducherry", ["py", "pondicherry"]),
]

GENDER = _opts(("male", "Male", ["m", "man", "men", "boy", "boys"]),
               ("female", "Female", ["f", "woman", "women", "girl", "girls", "lady", "ladies"]),
               ("transgender", "Transgender", ["tg", "third gender", "trans", "transgender person"]),
               ("other", "Other", []))

MARITAL = _opts(("never_married", "Single (unmarried)", ["unmarried", "never married", "single", "not married", "bachelor", "spinster"]),
                ("married", "Married", ["remarried"]),
                ("married_single_parent", "Married, single parent", ["married but single", "married single parent", "married, single parent"]),
                ("widowed", "Widowed", ["widow", "widower"]),
                ("divorced", "Divorced", ["divorcee"]),
                ("separated", "Separated", ["judicially separated"]),
                ("abandoned", "Abandoned / Deserted", ["deserted", "abandoned", "destitute woman"]))

SOCIAL_CATEGORY = _opts(("general", "General", ["gen", "open", "unreserved", "general category", "oc", "ur"]),
                        ("obc", "OBC", ["other backward class", "other backward classes", "bc", "backward class", "backward classes", "obc-i", "obc i", "sebc"]),
                        ("obc_ii", "OBC-II", ["obc ii", "obc-2", "obc 2"]),
                        ("sc", "SC", ["scheduled caste", "scheduled castes", "dalit"]),
                        ("st", "ST", ["scheduled tribe", "scheduled tribes", "adivasi"]),
                        ("nt", "NT (Nomadic Tribe)", ["nomadic tribe", "nomadic tribes", "nt nomadic tribe"]),
                        ("vjnt", "VJNT", ["vimukta jati", "vjnt"]),
                        ("dnc", "DNC", ["denotified", "denotified tribe", "dnt"]))
# Which user categories satisfy a required category (subset semantics).
CATEGORY_SATISFIES = {"obc": {"obc", "obc_ii"}}
# Categories whose relationship to OBC differs between states -> unknown, not a mismatch.
CATEGORY_AMBIGUOUS_FOR = {"obc": {"nt", "vjnt", "dnc"}}

RELIGION = _opts(("hindu", "Hindu", ["hinduism"]), ("muslim", "Muslim", ["islam", "muslims"]),
                 ("christian", "Christian", ["christianity", "christians"]), ("sikh", "Sikh", ["sikhism", "sikhs"]),
                 ("buddhist", "Buddhist", ["buddhism", "neo-buddhist", "neo buddhist", "buddhists"]),
                 ("jain", "Jain", ["jainism", "jains"]), ("parsi", "Parsi", ["zoroastrian", "parsis"]),
                 ("other", "Other", []))
MINORITY_RELIGIONS = {"muslim", "christian", "sikh", "buddhist", "jain", "parsi"}

RESIDENCE = _opts(("urban", "Urban", ["city", "town", "urban area"]), ("rural", "Rural", ["village", "rural area"]),
                  ("semi_urban", "Semi-Urban", ["semi urban", "semi-urban", "peri-urban"]))

OCCUPATION = _opts(("farmer", "Farmer", ["farmers", "agriculturist", "cultivator", "kisan"]),
                   ("agricultural_labourer", "Agricultural Labourer", ["farm labourer", "agricultural labour", "agricultural labor", "agricultural worker", "farm worker"]),
                   ("self_employed", "Self-Employed", ["self employed"]),
                   ("private_employee", "Private Employee", ["private job", "salaried", "private sector employee"]),
                   ("government_employee", "Government Employee", ["govt employee", "government servant", "government_employee", "public servant", "govt servant", "state government employee", "central government employee"]),
                   ("business_owner", "Business Owner", ["entrepreneur", "business", "businessman", "trader"]),
                   ("daily_wage_worker", "Daily Wage Worker", ["daily wage", "daily wager", "labourer", "casual labourer", "unorganised worker", "unorganized worker"]),
                   ("construction_worker", "Construction Worker", ["construction_worker", "building worker", "building and construction worker"]),
                   ("student", "Student", ["students"]),
                   ("homemaker", "Homemaker", ["housewife", "home maker"]),
                   ("unemployed", "Unemployed", ["jobless", "job seeker"]),
                   ("retired", "Retired", ["pensioner"]),
                   ("artisan", "Artisan / Craftsperson", ["craftsperson", "craftsman", "artisans", "handicraft artisan"]),
                   ("fisherman", "Fisherman", ["fisher", "fisherfolk", "fishermen", "fisher folk", "fish farmer"]),
                   ("weaver", "Weaver", ["handloom weaver", "weavers"]),
                   ("street_vendor", "Street Vendor", ["vendor", "hawker", "street vendors"]),
                   ("domestic_worker", "Domestic Worker", ["domestic help", "maid"]),
                   ("driver", "Driver", ["auto driver", "taxi driver", "drivers"]),
                   ("other", "Other", []))

EMPLOYMENT_STATUS = _opts(("full_time", "Full-Time Employed", ["full-time employed", "full time", "employed", "full-time"]),
                          ("part_time", "Part-Time Employed", ["part-time employed", "part time", "part-time"]),
                          ("self_employed", "Self-Employed", ["self employed"]),
                          ("unemployed", "Unemployed", []),
                          ("student", "Student", []),
                          ("retired", "Retired", []),
                          ("homemaker", "Homemaker", ["housewife"]))

EDUCATION_LEVEL = _opts(("none", "No Formal Education", ["no formal education", "illiterate", "no education", "nil"]),
                        ("primary", "Primary (1st-5th)", ["primary", "5th", "class 5", "5th pass", "primary school"]),
                        ("upper_primary", "Upper Primary (6th-8th)", ["upper primary", "middle school", "8th", "class 8", "8th pass", "6th-8th"]),
                        ("secondary", "Secondary (10th Pass)", ["10th", "10th pass", "class 10", "sslc", "matric", "matriculation", "secondary", "high school", "x"]),
                        ("higher_secondary", "Higher Secondary (12th Pass)", ["12th", "12th pass", "class 12", "puc", "hsc", "intermediate", "higher secondary", "senior secondary", "xii", "plus two", "+2"]),
                        ("diploma", "Diploma / ITI", ["diploma", "iti", "polytechnic", "diploma iti"]),
                        ("graduate", "Graduation (UG)", ["graduate", "graduation", "ug", "undergraduate", "under graduate", "bachelor", "bachelors", "degree", "bachelor's degree", "graduation ug"]),
                        ("postgraduate", "Post Graduation (PG)", ["postgraduate", "post graduate", "post graduation", "pg", "masters", "master's degree", "master", "post graduation pg"]),
                        ("doctorate", "PhD / Doctorate", ["phd", "ph.d", "doctorate", "phd doctorate", "doctoral"]))
EDUCATION_RANK = {"none": 0, "primary": 1, "upper_primary": 2, "secondary": 3, "higher_secondary": 4,
                  "diploma": 4.5, "graduate": 5, "postgraduate": 6, "doctorate": 7}

EDUCATION_STATUS = _opts(("pursuing", "Currently Studying", ["currently studying", "studying", "enrolled", "pursuing", "student"]),
                         ("completed", "Passed Out", ["passed out", "passed", "completed", "graduated"]),
                         ("dropped_out", "Dropped Out", ["dropped out", "dropout", "discontinued"]),
                         ("never_enrolled", "Never Enrolled", ["never enrolled", "never attended"]))

INSTITUTION_TYPE = _opts(("government", "Government", ["govt", "government institution", "public"]),
                         ("private_aided", "Private (Aided)", ["aided", "private aided"]),
                         ("private_unaided", "Private (Unaided)", ["unaided", "private unaided", "private"]),
                         ("open_distance", "Open / Distance", ["distance", "open", "correspondence", "open university"]),
                         ("not_applicable", "Not Applicable", ["na", "n/a"]))

WORK_SECTOR = _opts(("government", "Government", ["public sector", "government sector"]),
                    ("private", "Private", ["private sector"]),
                    ("unorganised", "Unorganised / informal", ["informal", "unorganised sector", "unorganized"]),
                    ("agriculture", "Agriculture", ["farming", "agricultural"]),
                    ("not_working", "Not working", ["not employed", "not applicable"]))

DISABILITY_TYPE = _opts(("visual", "Visual Impairment", ["blind", "blindness", "low vision", "visual"]),
                        ("hearing", "Hearing Impairment", ["deaf", "hearing"]),
                        ("locomotor", "Locomotor Disability", ["locomotor", "orthopedic", "orthopaedic"]),
                        ("intellectual", "Intellectual Disability", ["intellectual", "mental retardation"]),
                        ("mental_illness", "Mental Illness", ["mental illness"]),
                        ("multiple", "Multiple Disabilities", ["multiple"]),
                        ("other", "Other", []))

RATION_CARD_TYPE = _opts(("apl", "APL", ["above poverty line"]), ("bpl", "BPL", ["below poverty line"]),
                         ("aay", "Antyodaya (AAY)", ["antyodaya", "aay", "antyodaya anna yojana"]),
                         ("phh", "Priority Household", ["priority household", "phh", "nfsa"]),
                         ("none", "No ration card", ["none", "no card"]))

INCOME_SLAB = _opts(("below_1l", "Below ₹1 Lakh", ["below 1 lakh", "below rs 1 lakh", "below 1l"]),
                    ("1l_2_5l", "₹1L–2.5L", ["1-2.5 lakhs", "1-2.5 lakh", "1l-2.5l"]),
                    ("1l_3l", "₹1L–3L", ["1l-3l", "1-3 lakh", "1-3 lakhs"]),
                    ("3l_5l", "₹3L–5L", ["3l-5l", "3-5 lakh", "3-5 lakhs"]),
                    ("5l_8l", "₹5L–8L", ["5l-8l", "5-8 lakh", "5-8 lakhs"]),
                    ("above_8l", "Above ₹8 Lakh", ["above 8 lakh", "above rs 8 lakh", "above 8l"]))
INCOME_SLAB_RANGE = {"below_1l": (0, 99_999), "1l_2_5l": (100_000, 250_000), "1l_3l": (100_000, 300_000),
                     "3l_5l": (300_000, 500_000), "5l_8l": (500_000, 800_000), "above_8l": (800_001, None)}

FAMILY_TYPE = _opts(("nuclear", "Nuclear", []), ("joint", "Joint", []), ("single_parent", "Single Parent", ["single parent"]),
                    ("orphan", "Orphan", []))
HOUSE_TYPE = _opts(("kutcha", "Kutcha (temporary/thatched)", ["kutcha", "kachha", "temporary", "thatched"]),
                   ("semi_permanent", "Semi-permanent", ["semi-permanent", "semi pucca", "semi-pucca"]),
                   ("pucca", "Pucca (permanent)", ["pucca", "permanent", "pakka"]))

DOCUMENTS = _opts(("aadhaar", "Aadhaar Card", ["aadhaar", "aadhar", "aadhar card", "uid"]),
                  ("pan", "PAN Card", ["pan"]),
                  ("ration_card", "Ration Card", ["ration"]),
                  ("income_certificate", "Income Certificate", []),
                  ("caste_certificate", "Caste Certificate", ["community certificate"]),
                  ("bank_passbook", "Bank Passbook", ["bank account", "passbook", "bank account details"]),
                  ("land_records", "Land Records", ["land record", "rtc", "pahani", "khatauni", "7/12 extract"]),
                  ("disability_certificate", "Disability Certificate", ["udid", "udid card", "disability card"]),
                  ("domicile_certificate", "Domicile Certificate", ["residence certificate", "domicile", "nativity certificate"]),
                  ("voter_id", "Voter ID", ["epic", "voter card", "election card"]),
                  ("marks_card", "Marks Card / Degree", ["marks card", "marksheet", "degree certificate", "mark sheet"]))

ACHIEVEMENTS = _opts(("sports_certificate", "Sports Certificate", []), ("arts_certificate", "Arts / Cultural Certificate", []),
                     ("ncc_certificate", "NCC Certificate", []), ("nss_certificate", "NSS Certificate", []),
                     ("merit_certificate", "Merit / Scholarship Certificate", []),
                     ("participation_certificate", "Participation Certificate", []),
                     ("ex_serviceman_certificate", "Ex-Serviceman Certificate", []),
                     ("freedom_fighter_certificate", "Freedom Fighter Certificate", []))

PARENT_OCCUPATION = _opts(("farmer", "Farmer", []), ("agricultural_labourer", "Agricultural Labourer", []),
                          ("government_employee", "Government Employee", ["govt employee"]),
                          ("private_employee", "Private Employee", []), ("self_employed", "Self-Employed", []),
                          ("daily_wage_worker", "Daily Wage Worker", []), ("homemaker", "Homemaker", []),
                          ("deceased_na", "Deceased / Not Applicable", ["deceased", "not applicable", "na"]),
                          ("other", "Other", []))

STATE_OPTIONS = _opts(*STATES)

# --------------------------------------------------------------------------- #
# Static attributes
# --------------------------------------------------------------------------- #
_F = {"attr": "gender", "op": "eq", "value": "female"}
_NOT_SINGLE = {"attr": "marital_status", "op": "eq", "value": "never_married"}

_ATTRS: list[Attr] = [
    # ---------------------------------------------------------------- personal
    Attr("date_of_birth", "Date of birth", DATE, "What is your date of birth?", "personal",
         column="dob", codec="date"),
    Attr("pin_code", "PIN code", TEXT, "What is your PIN code?", "location"),
    Attr("address", "Residential address", TEXT, "What is your residential address?", "location"),
    Attr("age", "Age", INT, "How old are you (in completed years)?", "personal", unit="years", min=0, max=120,
         ttl_days=YEAR, column="age", codec="int", ask_via="date_of_birth"),
    Attr("gender", "Gender", ENUM, "What is your gender?", "personal", GENDER, column="gender", codec="enum"),
    Attr("marital_status", "Marital status", ENUM, "What is your marital status?", "personal", MARITAL,
         ttl_days=TWO_YEARS, column="marital_status", codec="enum"),
    Attr("is_widow", "Widow / widower", BOOL, "Are you a widow or widower?", "personal", ask_via="marital_status"),
    Attr("is_single_woman", "Widow / single woman", BOOL,
         "Are you a widow, divorced, separated or otherwise single woman?", "personal",
         ttl_days=TWO_YEARS, column="is_widow_single_woman", codec="yesno", applicable_if=_F, na_value=False),
    Attr("is_transgender", "Transgender", BOOL, "Are you a transgender person?", "personal", ask_via="gender"),
    Attr("is_senior_citizen", "Senior citizen (60+)", BOOL, "Are you 60 years of age or older?", "personal",
         ask_via="date_of_birth"),
    Attr("is_minor", "Below 18 years", BOOL, "Are you below 18 years of age?", "personal", ask_via="date_of_birth"),
    Attr("is_citizen", "Indian citizen", BOOL, "Are you a citizen of India?", "personal",
         column="is_citizen", codec="yesno"),
    Attr("is_orphan", "Orphan", BOOL, "Are you an orphan (both parents deceased)?", "family",
         column="is_orphan", codec="yesno"),

    # ---------------------------------------------------------------- social
    Attr("social_category", "Social category", ENUM, "Which social category do you belong to?", "social",
         SOCIAL_CATEGORY, column="caste", codec="enum"),
    Attr("sub_caste", "Caste / sub-caste name", TEXT, "What is the name of your caste or sub-caste?", "social",
         column="sub_caste", codec="text"),
    Attr("is_ews", "Economically Weaker Section (EWS)", BOOL,
         "Do you belong to the Economically Weaker Section (EWS) category?", "social", ttl_days=YEAR,
         column="ews_status", codec="yesno"),
    Attr("is_tribal", "Tribal community", BOOL, "Do you belong to a tribal (Scheduled Tribe) community?", "social",
         column="is_tribal", codec="yesno"),
    Attr("religion", "Religion", ENUM, "What is your religion?", "social", RELIGION, column="religion", codec="enum"),
    Attr("is_minority", "Religious minority", BOOL,
         "Do you belong to a notified religious minority (Muslim, Christian, Sikh, Buddhist, Jain or Parsi)?",
         "social", column="minority_status", codec="yesno"),

    # ---------------------------------------------------------------- location
    Attr("state", "State of residence", ENUM, "Which state or union territory do you live in?", "location",
         STATE_OPTIONS, ttl_days=TWO_YEARS, column="state", codec="enum"),
    Attr("district", "District", TEXT, "Which district do you live in?", "location", ttl_days=TWO_YEARS,
         column="district", codec="text"),
    Attr("block_taluk", "Block / taluk", TEXT, "Which block or taluk do you live in?", "location",
         ttl_days=TWO_YEARS, column="block_taluk", codec="text"),
    Attr("residence_area", "Area type", ENUM, "Do you live in a rural, urban or semi-urban area?", "location",
         RESIDENCE, ttl_days=TWO_YEARS, column="residence", codec="enum"),
    Attr("has_senior_citizen_at_home", "Senior citizen at home", BOOL,
         "Does your household include a senior citizen?", "family"),
    Attr("is_rural", "Lives in a rural area", BOOL, "Do you live in a rural area (village)?", "location",
         ask_via="residence_area"),
    Attr("is_urban", "Lives in an urban area", BOOL, "Do you live in an urban area (town or city)?", "location",
         ask_via="residence_area"),
    Attr("is_domicile_of_state", "Permanent resident (domicile) of state", BOOL,
         "Are you a permanent resident (domicile) of the state you live in?", "location", ttl_days=TWO_YEARS),
    Attr("has_domicile_certificate", "Domicile certificate", BOOL,
         "Do you have a domicile / residence certificate for your state?", "documents", ttl_days=THREE_YEARS,
         column="domicile_status", codec="yesno"),
    Attr("years_in_state", "Years lived in current state", INT,
         "For how many years have you lived in your current state?", "location", unit="years", min=0, max=120,
         ttl_days=YEAR, column="years_in_current_state", codec="int"),

    # ---------------------------------------------------------------- economic
    Attr("annual_income", "Personal annual income", INT, "What is your own annual income (in rupees)?",
         "economic", unit="₹ per year", min=0, max=1e10, ttl_days=YEAR, column="income", codec="int"),
    Attr("annual_family_income", "Annual family income", INT,
         "What is your family's total annual income from all sources (in rupees)?", "economic",
         unit="₹ per year", min=0, max=1e10, ttl_days=YEAR, column="annual_family_income", codec="int"),
    Attr("income_slab", "Family income range", ENUM, "Which range does your family's annual income fall in?",
         "economic", INCOME_SLAB, ttl_days=YEAR, column="income_slab", codec="enum"),
    Attr("is_bpl", "Below Poverty Line (BPL)", BOOL, "Is your family classified as Below Poverty Line (BPL)?",
         "economic", ttl_days=YEAR, column="is_bpl", codec="yesno"),
    Attr("has_ration_card", "Has a ration card", BOOL, "Does your family have a ration card?", "economic",
         ttl_days=TWO_YEARS, column="ration_card_available", codec="yesno"),
    Attr("ration_card_type", "Ration card type", ENUM, "What type of ration card does your family have?",
         "economic", RATION_CARD_TYPE, ttl_days=TWO_YEARS, column="ration_card_type", codec="enum",
         applicable_if={"attr": "has_ration_card", "op": "is_true"}, na_value="none"),
    Attr("has_bank_account", "Has a bank account", BOOL, "Do you have a bank account in your own name?",
         "economic", ttl_days=THREE_YEARS, column="bank_account_available", codec="yesno"),
    Attr("aadhaar_bank_linked", "Bank account linked (seeded) with Aadhaar", BOOL,
         "Is your bank account linked (seeded) with your Aadhaar number?", "economic", ttl_days=THREE_YEARS),
    Attr("has_aadhaar", "Has Aadhaar", BOOL, "Do you have an Aadhaar card?", "documents",
         column="aadhaar_available", codec="yesno"),
    Attr("has_income_certificate", "Has an income certificate", BOOL,
         "Do you have a valid income certificate?", "documents", ttl_days=YEAR,
         column="income_certificate_available", codec="yesno"),
    Attr("is_income_tax_payer", "Pays income tax", BOOL, "Do you pay income tax?", "economic", ttl_days=YEAR),
    Attr("family_member_income_tax_payer", "Family member pays income tax", BOOL,
         "Does any member of your family pay income tax?", "economic", ttl_days=YEAR),
    Attr("loan_default_history", "Has defaulted on a loan", BOOL,
         "Have you ever been declared a defaulter on a bank loan?", "economic", ttl_days=YEAR),
    Attr("has_pucca_house", "Owns a pucca house", BOOL, "Do you or your family own a pucca (permanent) house?",
         "property", ttl_days=TWO_YEARS, column="has_pucca_house", codec="yesno"),
    Attr("house_type", "House type", ENUM, "What type of house do you live in?", "property", HOUSE_TYPE,
         ttl_days=TWO_YEARS, column="house_type", codec="enum"),
    Attr("owns_agricultural_land", "Owns agricultural land", BOOL,
         "Do you or your family own agricultural land?", "property", ttl_days=TWO_YEARS,
         column="own_agricultural_land", codec="yesno"),
    Attr("land_size_acres", "Agricultural land size", FLOAT, "How much agricultural land do you own (in acres)?",
         "property", unit="acres", min=0, max=100000, ttl_days=TWO_YEARS, column="land_size_acres", codec="float",
         applicable_if={"attr": "owns_agricultural_land", "op": "is_true"}, na_value=0.0),
    Attr("is_landless", "Landless", BOOL, "Are you landless (no agricultural land at all)?", "property",
         ttl_days=TWO_YEARS, column="is_landless", codec="yesno"),
    Attr("has_tractor", "Owns a tractor", BOOL, "Do you own a tractor?", "property", ttl_days=TWO_YEARS,
         column="has_tractor", codec="yesno"),

    # ---------------------------------------------------------------- occupation
    Attr("occupation", "Occupation", ENUM, "What is your main occupation?", "occupation", OCCUPATION,
         ttl_days=YEAR, column="occupation", codec="enum"),
    Attr("employment_status", "Employment status", ENUM, "What is your current employment status?",
         "occupation", EMPLOYMENT_STATUS, ttl_days=YEAR, column="employment_status", codec="enum"),
    Attr("work_sector", "Work sector", ENUM, "Which sector do you work in?", "occupation", WORK_SECTOR),
    Attr("is_student", "Currently a student", BOOL, "Are you currently studying (enrolled as a student)?",
         "education", ttl_days=YEAR, ask_via="education_status"),
    Attr("is_farmer", "Farmer", BOOL, "Are you a farmer (do you cultivate land)?", "occupation",
         ttl_days=TWO_YEARS, column="is_farmer", codec="yesno"),
    Attr("is_tenant_farmer", "Tenant farmer / sharecropper", BOOL,
         "Do you cultivate land taken on lease or as a sharecropper?", "occupation", ttl_days=YEAR,
         column="is_tenant_farmer", codec="yesno",
         applicable_if={"attr": "is_farmer", "op": "is_true"}, na_value=False),
    Attr("is_agricultural_labourer", "Agricultural labourer", BOOL,
         "Do you work as an agricultural labourer on others' farms?", "occupation", ttl_days=YEAR),
    Attr("is_government_employee", "Government employee", BOOL,
         "Are you a government employee (central, state or public sector)?", "occupation", ttl_days=YEAR),
    Attr("govt_employee_in_family", "Government employee in family", BOOL,
         "Is any member of your family a government employee?", "family", ttl_days=YEAR,
         column="govt_employee_in_family", codec="yesno"),
    Attr("is_self_employed", "Self-employed", BOOL, "Are you self-employed or running your own business?",
         "occupation", ttl_days=YEAR),
    Attr("is_unemployed", "Unemployed", BOOL, "Are you currently unemployed?", "occupation", ttl_days=YEAR,
         column="is_unemployed", codec="yesno"),
    Attr("is_construction_worker", "Construction worker", BOOL,
         "Do you work as a building or construction worker?", "occupation", ttl_days=YEAR,
         column="is_construction_worker", codec="yesno"),
    Attr("is_bocw_registered", "Registered construction worker (BOCW)", BOOL,
         "Are you registered with the Building & Other Construction Workers (BOCW) welfare board?",
         "occupation", ttl_days=YEAR, column="is_bocw_registered", codec="yesno"),
    Attr("is_industrial_worker", "Industrial / factory worker", BOOL,
         "Do you work in a factory or other industrial establishment?", "occupation", ttl_days=YEAR),
    Attr("is_fisherman", "Fisher", BOOL, "Do you earn your living from fishing?", "occupation", ttl_days=YEAR,
         column="is_fisherman", codec="yesno"),
    Attr("is_artisan", "Artisan / craftsperson", BOOL, "Do you work as an artisan or craftsperson?",
         "occupation", ttl_days=YEAR),
    Attr("is_weaver", "Weaver", BOOL, "Do you work as a weaver (handloom or powerloom)?", "occupation",
         ttl_days=YEAR),
    Attr("is_artist", "Artist / performer", BOOL, "Are you a practising artist or performer (art, music, dance, theatre)?",
         "occupation", ttl_days=YEAR, column="is_artist", codec="yesno"),
    Attr("is_street_vendor", "Street vendor", BOOL, "Do you work as a street vendor or hawker?", "occupation",
         ttl_days=YEAR),
    Attr("has_vending_certificate", "Street vending certificate", BOOL,
         "Do you have a street vending certificate or ID card issued by your local body?", "documents",
         ttl_days=YEAR),
    Attr("is_daily_wage_worker", "Daily wage / unorganised worker", BOOL,
         "Do you work as a daily wage or unorganised-sector worker?", "occupation", ttl_days=YEAR),
    Attr("is_migrant_worker", "Migrant worker", BOOL, "Are you a migrant worker (working away from your home state/district)?",
         "occupation", ttl_days=YEAR, column="is_migrant_worker", codec="yesno"),
    Attr("is_shg_member", "Self-help group member", BOOL, "Are you a member of a Self-Help Group (SHG)?",
         "occupation", ttl_days=YEAR, column="is_shg_member", codec="yesno"),
    Attr("is_woman_entrepreneur", "Woman entrepreneur", BOOL, "Do you own or run a business as a woman entrepreneur?",
         "occupation", ttl_days=YEAR, column="is_woman_entrepreneur", codec="yesno", applicable_if=_F, na_value=False),
    Attr("is_pensioner", "Receives a pension", BOOL, "Are you currently receiving any pension?", "occupation",
         ttl_days=YEAR, column="is_pensioner", codec="yesno"),
    Attr("applies_as_organisation", "Applying for an organisation", BOOL,
         "Are you applying on behalf of an organisation — such as a company, startup, NGO, cooperative, school, "
         "institution or government body — rather than as an individual?", "occupation", ttl_days=YEAR),
    Attr("is_ex_serviceman_or_dependent", "Ex-serviceman or dependant", BOOL,
         "Are you an ex-serviceman or a dependant of an ex-serviceman?", "family",
         column="is_ex_serviceman_or_dependent", codec="yesno"),
    Attr("is_freedom_fighter_or_dependent", "Freedom fighter or dependant", BOOL,
         "Are you a freedom fighter or a dependant of a freedom fighter?", "family",
         column="is_freedom_fighter_or_dependent", codec="yesno"),
    Attr("father_occupation", "Father's occupation", ENUM, "What is your father's occupation?", "family",
         PARENT_OCCUPATION, ttl_days=TWO_YEARS, column="father_occupation", codec="enum"),
    Attr("mother_occupation", "Mother's occupation", ENUM, "What is your mother's occupation?", "family",
         PARENT_OCCUPATION, ttl_days=TWO_YEARS, column="mother_occupation", codec="enum"),

    # ---------------------------------------------------------------- education
    Attr("education_level", "Education level", ENUM,
         "What is your highest education level (or the level you are currently studying at)?", "education",
         EDUCATION_LEVEL, ttl_days=YEAR, column="highest_education_level", codec="enum", ordinal=EDUCATION_RANK),
    Attr("education_status", "Education status", ENUM, "Are you currently studying?", "education",
         EDUCATION_STATUS, ttl_days=YEAR, column="education_status", codec="enum"),
    Attr("current_course", "Current course", TEXT, "Which course are you currently studying (e.g. B.Tech CSE, B.Com, BSc Nursing)?",
         "education", ttl_days=YEAR, column="current_course", codec="text",
         applicable_if={"attr": "education_status", "op": "eq", "value": "pursuing"}),
    Attr("institution_type", "Institution type", ENUM, "What type of institution are you studying in?",
         "education", INSTITUTION_TYPE, ttl_days=YEAR, column="institution_type", codec="enum",
         applicable_if={"attr": "education_status", "op": "eq", "value": "pursuing"}),
    Attr("year_of_study", "Year of study", INT, "Which year of your course are you in?", "education",
         unit="year", min=1, max=10, ttl_days=YEAR, column="year_of_study", codec="int_text",
         applicable_if={"attr": "education_status", "op": "eq", "value": "pursuing"}),
    Attr("exam_percentage", "Marks in last qualifying exam", FLOAT,
         "What percentage of marks did you score in your last qualifying exam?", "education", unit="%",
         min=0, max=100, ttl_days=YEAR, column="exam_percentage", codec="float"),
    Attr("is_first_gen_student", "First-generation learner", BOOL,
         "Are you the first person in your family to go for higher education?", "education",
         column="is_first_gen_student", codec="yesno"),
    Attr("is_school_dropout", "School dropout", BOOL, "Did you drop out of school before completing it?",
         "education", column="is_school_dropout", codec="yesno"),

    # ---------------------------------------------------------------- health / disability
    Attr("is_disabled", "Person with disability", BOOL, "Do you have a disability?", "disability",
         column="disability", codec="yesno"),
    Attr("disability_type", "Type of disability", ENUM, "What type of disability do you have?", "disability",
         DISABILITY_TYPE, column="disability_type", codec="enum",
         applicable_if={"attr": "is_disabled", "op": "is_true"}),
    Attr("disability_percentage", "Certified disability percentage", INT,
         "What is your certified disability percentage?", "disability", unit="%", min=0, max=100,
         column="disability_percentage", codec="int",
         applicable_if={"attr": "is_disabled", "op": "is_true"}, na_value=0),
    Attr("has_critical_illness", "Critical illness", BOOL,
         "Do you (or your dependant, if the scheme covers them) suffer from a critical or chronic illness?",
         "health", ttl_days=YEAR, column="has_critical_illness", codec="yesno"),
    Attr("is_pregnant", "Pregnant", BOOL, "Are you currently pregnant?", "health", ttl_days=270,
         column="is_pregnant", codec="yesno", applicable_if=_F, na_value=False),
    Attr("is_lactating_mother", "Lactating mother", BOOL, "Are you currently breastfeeding a child?", "health",
         ttl_days=YEAR, column="is_lactating_mother", codec="yesno", applicable_if=_F, na_value=False),
    Attr("is_acid_attack_survivor", "Acid attack survivor", BOOL, "Are you a survivor of an acid attack?",
         "health", column="is_acid_attack_survivor", codec="yesno"),
    Attr("is_disaster_affected", "Affected by a disaster", BOOL,
         "Has your family been affected by a natural disaster (flood, drought, cyclone, etc.) recently?",
         "economic", ttl_days=YEAR, column="is_disaster_affected", codec="yesno"),
    Attr("is_destitute", "Destitute", BOOL, "Are you destitute (no means of support and no one to support you)?",
         "economic", ttl_days=YEAR, column="is_destitute", codec="yesno"),

    # ---------------------------------------------------------------- family
    Attr("family_type", "Family type", ENUM, "What type of family do you live in?", "family", FAMILY_TYPE,
         ttl_days=TWO_YEARS, column="family_type", codec="enum"),
    Attr("total_family_members", "Family size", INT, "How many members are there in your family (including you)?",
         "family", unit="members", min=1, max=50, ttl_days=TWO_YEARS, column="total_family_members", codec="int"),
    Attr("is_head_of_family", "Head of family", BOOL, "Are you the head of your family?", "family",
         ttl_days=TWO_YEARS, column="is_head_of_family", codec="yesno"),
    Attr("num_children", "Number of children", INT, "How many children do you have?", "family",
         unit="children", min=0, max=20, ttl_days=YEAR, column="num_children", codec="int",
         form_hidden_if=_NOT_SINGLE),
    Attr("num_daughters", "Number of daughters", INT, "How many daughters do you have?", "family",
         unit="daughters", min=0, max=20, ttl_days=YEAR, column="num_daughters", codec="int",
         form_hidden_if=_NOT_SINGLE),
    Attr("num_sons", "Number of sons", INT, "How many sons do you have?", "family",
         unit="sons", min=0, max=20, ttl_days=YEAR, column="num_sons", codec="int",
         form_hidden_if=_NOT_SINGLE),
    Attr("has_girl_child", "Has a daughter", BOOL, "Do you have a daughter?", "family", ask_via="num_daughters"),

    # ---------------------------------------------------------------- documents
    Attr("documents_available", "Documents in possession", MULTI, "Which of these documents do you have?",
         "documents", DOCUMENTS, ttl_days=THREE_YEARS, column="documents_available", codec="json_list"),
    Attr("has_caste_certificate", "Caste certificate", BOOL, "Do you have a valid caste certificate?",
         "documents", ttl_days=THREE_YEARS),
    Attr("has_disability_certificate", "Disability certificate (UDID)", BOOL,
         "Do you have a disability certificate or UDID card?", "documents", ttl_days=THREE_YEARS,
         applicable_if={"attr": "is_disabled", "op": "is_true"}, na_value=False),
    Attr("has_land_records", "Land records", BOOL, "Do you have land ownership records in your name?",
         "documents", ttl_days=THREE_YEARS),
    Attr("has_voter_id", "Voter ID", BOOL, "Do you have a Voter ID card?", "documents", ttl_days=THREE_YEARS),
    Attr("has_pan_card", "PAN card", BOOL, "Do you have a PAN card?", "documents", ttl_days=THREE_YEARS),
    Attr("achievement_certificates", "Achievement certificates", MULTI,
         "Which of these certificates do you hold?", "documents", ACHIEVEMENTS, ttl_days=THREE_YEARS,
         column="achievement_certificates", codec="json_list"),
    Attr("profile_notes", "Additional profile notes", TEXT, "Is there anything else we should know?", "other"),
]

STATIC: dict[str, Attr] = {a.id: a for a in _ATTRS}

# Attributes that are only ever computed, never stored from user input.
DERIVED_ONLY = {"is_widow", "is_senior_citizen", "is_minor", "has_girl_child"}

# Document list entries that establish a boolean attribute.
DOCUMENT_FLAGS = {
    "aadhaar": "has_aadhaar", "ration_card": "has_ration_card", "income_certificate": "has_income_certificate",
    "caste_certificate": "has_caste_certificate", "bank_passbook": "has_bank_account",
    "land_records": "has_land_records", "disability_certificate": "has_disability_certificate",
    "domicile_certificate": "has_domicile_certificate", "voter_id": "has_voter_id", "pan": "has_pan_card",
}

# Legacy field names (old condition fields / profile keys) -> canonical attribute.
ALIASES = {
    "dob": "date_of_birth", "date_of_birth_v2": "date_of_birth", "caste": "social_category",
    "category": "social_category", "caste_category": "social_category", "income": "annual_income",
    "family_income": "annual_family_income", "household_income": "annual_family_income",
    "residence": "residence_area", "residence_type": "residence_area", "education": "education_level",
    "highest_education_level": "education_level", "min_education": "education_level",
    "disability": "is_disabled", "is_differently_abled": "is_disabled", "is_pwd": "is_disabled",
    "minority_status": "is_minority", "domicile_status": "has_domicile_certificate",
    "domicile_state": "state", "state_of_domicile": "state",
    "ration_card_available": "has_ration_card", "bank_account_available": "has_bank_account",
    "aadhaar_available": "has_aadhaar", "income_certificate_available": "has_income_certificate",
    "has_income_cert": "has_income_certificate", "own_agricultural_land": "owns_agricultural_land",
    "land_ownership_size": "land_size_acres", "land_owned_acres": "land_size_acres",
    "is_widow_single_woman": "is_single_woman", "ews_status": "is_ews",
    "years_in_current_state": "years_in_state", "is_bocw": "is_bocw_registered",
    "has_bank_account_own": "has_bank_account", "has_bank_account_v2": "has_bank_account",
}


# --------------------------------------------------------------------------- #
# Registry (static + dynamic)
# --------------------------------------------------------------------------- #
class Registry:
    """Lookup over static attributes plus dynamic definitions loaded from the DB."""

    def __init__(self):
        self._dynamic: dict[str, Attr] = {}
        self._alias_of: dict[str, str] = {}  # merged dynamic attribute -> canonical id

    def load_dynamic(self, rows: Iterable[dict]):
        dyn, alias = {}, {}
        for r in rows:
            try:
                a = attr_from_definition(r)
            except Exception:
                continue
            dyn[a.id] = a
            if r.get("merged_into"):
                alias[a.id] = r["merged_into"]
        self._dynamic, self._alias_of = dyn, alias
        self._load_generation = getattr(self, "_load_generation", 0) + 1

    # copy-on-write: background extraction threads add definitions while requests iterate
    def add_dynamic(self, a: Attr):
        d = dict(self._dynamic)
        d[a.id] = a
        self._dynamic = d

    def add_dynamic_many(self, attrs: Iterable[Attr]):
        """Atomically add derived attribute definitions without replacing DB definitions."""
        d = dict(self._dynamic)
        for a in attrs:
            if isinstance(a, Attr):
                d[a.id] = a
        self._dynamic = d

    def set_alias(self, attr_id: str, target: str):
        if attr_id != target:
            al = dict(self._alias_of)
            al[attr_id] = target
            self._alias_of = al

    def resolve(self, attr_id: str) -> str:
        """Follow aliases (legacy names and merged dynamic attributes) to the canonical id."""
        if not attr_id:
            return attr_id
        a = ALIASES.get(attr_id, attr_id)
        seen = set()
        while a in self._alias_of and a not in seen:
            seen.add(a)
            a = self._alias_of[a]
        return a

    def get(self, attr_id: str) -> Optional[Attr]:
        attr_id = self.resolve(attr_id)
        a = STATIC.get(attr_id) or self._dynamic.get(attr_id)
        if a is None and attr_id and attr_id.startswith(COND_PREFIX):
            a = condition_attr(attr_id)
        return a

    def exists(self, attr_id: str) -> bool:
        return self.get(attr_id) is not None

    def all(self) -> list[Attr]:
        dyn, al = self._dynamic, self._alias_of
        return list(STATIC.values()) + [a for k, a in dyn.items() if k not in al]

    def dynamic(self) -> list[Attr]:
        dyn, al = self._dynamic, self._alias_of
        return [a for k, a in dyn.items() if k not in al]


REGISTRY = Registry()

# --------------------------------------------------------------------------- #
# Condition answers: when a scheme condition can't be decided from a profile attribute
# (unclear legacy data, a condition the AI could not quote, a free-text answer that doesn't
# settle it), the user is asked directly "Do you meet this requirement?". The answer is stored
# under an id derived from the condition's wording, so the same condition in other schemes
# re-uses it. Yes = the requirement is met.
# --------------------------------------------------------------------------- #
COND_PREFIX = "x_cond_"
_COND_CACHE: dict = {}


def condition_text(description: str) -> str:
    from html import unescape
    s = unescape(str(description or "")).strip()
    # Scheme sources often contain Markdown and HTML copied from portals. These strings
    # are shown as plain text in the app, so remove formatting syntax before display.
    s = re.sub(r"<\s*br\s*/?\s*>", " ", s, flags=re.I)
    s = re.sub(r"<[^>]*>", " ", s)
    s = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", s)
    s = re.sub(r"(?:\*\*|__|~~|`|\*)", "", s)
    s = re.sub(r"(?m)^\s*>\s*", "", s)
    s = re.sub(r"\s*\((to be verified|could not be verified)\)\s*$", "", s, flags=re.I)
    s = re.sub(r"\s*\(official guidelines and our records disagree.*\)\s*$", "", s, flags=re.I)
    return s.strip().rstrip(".")


def condition_attr_id(description: str, exclusion: bool = False) -> str:
    """Stable id for a condition asked verbatim. `exclusion`: the text describes who is EXCLUDED
    (asked as "Does this apply to you?", Yes = excluded), kept apart from the requirement form."""
    import hashlib
    norm = re.sub(r"[^a-z0-9]+", " ", condition_text(description).lower()).strip()
    if exclusion:
        norm = "exclusion: " + norm
    return COND_PREFIX + hashlib.sha1(norm.encode()).hexdigest()[:12]


def condition_attr(attr_id: str) -> Attr:
    a = _COND_CACHE.get(attr_id)
    if a is None:
        a = Attr(id=attr_id, label="Scheme condition", type=BOOL, question="Do you meet this requirement?",
                 category="condition", ttl_days=TWO_YEARS, dynamic=True, inferable=False)
        _COND_CACHE[attr_id] = a
    return a


def attr_from_definition(row: dict) -> Attr:
    opts = row.get("options") or []
    if isinstance(opts, str):
        opts = json.loads(opts or "[]")
    # External mapping exports use primitive option lists, whereas DB records
    # use {value, label, synonyms}. Both describe real choices; dropping the
    # primitives silently turned thousands of choice questions into free text.
    option_rows = [o if isinstance(o, dict) else {"value": o, "label": str(o)}
                   for o in opts if isinstance(o, (dict, str, int, float, bool))]
    options = tuple(Option(str(o["value"]), str(o.get("label") or o["value"]), tuple(o.get("synonyms") or ()))
                    for o in option_rows if o.get("value") is not None)
    t = row.get("data_type") or BOOL
    if t not in TYPES:
        raise ValueError(f"bad data type {t}")
    return Attr(
        id=row["id"], label=row.get("label") or row["id"], type=t,
        question=row.get("question") or row.get("label") or row["id"], category=row.get("category") or "other",
        options=options, unit=row.get("unit"), min=row.get("min_value"), max=row.get("max_value"),
        ttl_days=row.get("ttl_days"), askable=True, inferable=True, help=row.get("help") or "", dynamic=True,
    )


# --------------------------------------------------------------------------- #
# Value normalisation
# --------------------------------------------------------------------------- #
_TRUE = {"yes", "y", "true", "t", "1", "haan", "ha", "on"}
_FALSE = {"no", "n", "false", "f", "0", "nahi", "off"}


class InvalidValue(ValueError):
    pass


_LOOKUP_TABLES: dict = {}


def _lookup_table(attr: Attr) -> dict:
    sig = (attr.id, attr.options)
    t = _LOOKUP_TABLES.get(sig)
    if t is None:
        t = {}
        for o in attr.options:            # synonyms first so exact labels/values win on clashes
            for s in o.synonyms:
                t.setdefault(_key(s), o.value)
        for o in attr.options:
            t[_key(o.value.replace("_", " "))] = o.value
            t[_key(o.label)] = o.value
            t[o.value] = o.value
        _LOOKUP_TABLES[sig] = t
    return t


def _enum_lookup(attr: Attr, raw: Any) -> Optional[str]:
    k = _key(raw)
    if not k:
        return None
    return _lookup_table(attr).get(k)


def normalize(attr: Attr, raw: Any) -> Any:
    """Validate and convert a raw value to the attribute's canonical representation.

    Returns None for "no value" (empty input). Raises InvalidValue for bad input.
    """
    if raw is None:
        return None
    if isinstance(raw, str) and raw.strip() == "":
        return None
    t = attr.type
    if t == BOOL:
        if isinstance(raw, bool):
            return raw
        if isinstance(raw, (int, float)) and raw in (0, 1):
            return bool(raw)
        k = _key(raw)
        if k in _TRUE:
            return True
        if k in _FALSE:
            return False
        raise InvalidValue(f"{attr.label}: expected yes or no")
    if t in (INT, FLOAT):
        if isinstance(raw, bool):
            raise InvalidValue(f"{attr.label}: expected a number")
        if isinstance(raw, (int, float)):
            num = float(raw)
        else:
            s = str(raw).strip().lower().replace(",", "").replace("₹", "").replace("rs.", "").replace("rs", "").strip()
            mult = 1
            m = re.fullmatch(r"([0-9]*\.?[0-9]+)\s*(lakh|lakhs|lac|l|crore|cr|k|thousand)?", s)
            if not m:
                raise InvalidValue(f"{attr.label}: expected a number")
            unit = m.group(2)
            if unit in ("lakh", "lakhs", "lac", "l"):
                mult = 100_000
            elif unit in ("crore", "cr"):
                mult = 10_000_000
            elif unit in ("k", "thousand"):
                mult = 1000
            num = float(m.group(1)) * mult
        if num != num:  # NaN
            raise InvalidValue(f"{attr.label}: expected a number")
        if attr.min is not None and num < attr.min:
            raise InvalidValue(f"{attr.label}: must be at least {attr.min:g}")
        if attr.max is not None and num > attr.max:
            raise InvalidValue(f"{attr.label}: must be at most {attr.max:g}")
        if t == INT:
            if abs(num - round(num)) > 1e-9:
                raise InvalidValue(f"{attr.label}: expected a whole number")
            return int(round(num))
        return round(num, 4)
    if t == ENUM:
        if not attr.options:  # free-form enum on a dynamic attribute
            return _key(raw).replace(" ", "_")[:80] or None
        v = _enum_lookup(attr, raw)
        if v is None:
            raise InvalidValue(f"{attr.label}: '{raw}' is not one of the allowed options")
        return v
    if t == MULTI:
        items = raw
        if isinstance(raw, str):
            try:
                items = json.loads(raw)
            except Exception:
                items = [x for x in re.split(r"[;,]", raw) if x.strip()]
        if not isinstance(items, (list, tuple, set)):
            raise InvalidValue(f"{attr.label}: expected a list")
        out = []
        for it in items:
            v = _enum_lookup(attr, it) if attr.options else _key(it)
            if v is None:
                raise InvalidValue(f"{attr.label}: '{it}' is not one of the allowed options")
            if v not in out:
                out.append(v)
        order = attr.option_values()
        return sorted(out, key=lambda x: order.index(x) if x in order else 999)
    if t == DATE:
        if isinstance(raw, datetime):
            d = raw.date()
        elif isinstance(raw, date):
            d = raw
        else:
            s = str(raw).strip()[:10]
            try:
                d = date.fromisoformat(s)
            except ValueError:
                raise InvalidValue(f"{attr.label}: expected a date in YYYY-MM-DD format")
        if d.year < 1900 or d > date.today():
            raise InvalidValue(f"{attr.label}: date is out of range")
        return d.isoformat()
    if t == TEXT:
        s = re.sub(r"\s+", " ", str(raw)).strip()
        # legacy text columns are VARCHAR(100); keep the stored value identical to the column
        return s[:100 if attr.column else 300] or None
    raise InvalidValue(f"unsupported type {t}")


# --------------------------------------------------------------------------- #
# Legacy column codecs (write-through to the existing `user` table)
# --------------------------------------------------------------------------- #
def encode_column(attr: Attr, value: Any) -> Any:
    """Canonical value -> legacy column representation."""
    if value is None:
        return None
    c = attr.codec
    if c == "yesno":
        return "Yes" if value else "No"
    if c == "int":
        return int(value)
    if c == "int_text":
        return str(int(value))
    if c == "float":
        return float(value)
    if c == "enum":
        return attr.option_label(value)
    if c == "date":
        return str(value)
    if c == "json_list":
        return json.dumps([attr.option_label(v) for v in value])
    return str(value)


def decode_column(attr: Attr, raw: Any) -> Any:
    """Legacy column value -> canonical value, or None when empty/unparseable."""
    if raw is None:
        return None
    if isinstance(raw, str) and raw.strip() in ("", "null", "None", "undefined"):
        return None
    try:
        if attr.codec == "json_list" and isinstance(raw, str):
            try:
                raw = json.loads(raw)
            except Exception:
                pass
        return normalize(attr, raw)
    except InvalidValue:
        return None


def age_from_dob(dob_iso: str, today: Optional[date] = None) -> Optional[int]:
    try:
        d = date.fromisoformat(dob_iso)
    except Exception:
        return None
    today = today or date.today()
    return today.year - d.year - ((today.month, today.day) < (d.month, d.day))


def slugify(text: str, max_len: int = 60) -> str:
    s = re.sub(r"[^a-z0-9]+", "_", str(text).lower()).strip("_")
    return s[:max_len].strip("_")


def catalog_for_prompt(attrs: Iterable[Attr]) -> str:
    """Compact attribute catalogue used in LLM prompts."""
    lines = []
    for a in attrs:
        if a.type in (ENUM, MULTI) and a.options:
            opts = "|".join(o.value for o in a.options)
            lines.append(f"{a.id} ({a.type}: {opts}) — {a.label}")
        else:
            unit = f", {a.unit}" if a.unit else ""
            lines.append(f"{a.id} ({a.type}{unit}) — {a.label}")
    return "\n".join(lines)
