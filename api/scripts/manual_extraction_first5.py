"""
Hand-written requirement extraction for the first five schemes in
data/scheme_catalog.json.gz -- no AI provider is called.

The output uses the same record shape as data/extracted_conditions_<provider>.jsonl
(the archive written by ymcore/extraction_archive.py), so it can be compared with
provider runs and fed through ymcore.extraction.combine().

Usage (from the repository root):
    python scripts/manual_extraction_first5.py
"""
from __future__ import annotations

import gzip
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ymcore import extraction  # noqa: E402
from ymcore.attributes import REGISTRY  # noqa: E402
from ymcore.logic import evaluate_requirement  # noqa: E402
from ymcore.structured import build_structured  # noqa: E402

CATALOG = ROOT / "data" / "scheme_catalog.json.gz"
OUT = ROOT / "data" / "extracted_conditions_manual.jsonl"

FIRST_N = 5


# --------------------------------------------------------------------------- #
# Record helpers
# --------------------------------------------------------------------------- #
def requirement(rid, attribute, operator, value, description, evidence, category, *,
                kind="inclusion", negate=False, mandatory=True, subject="applicant",
                section="eligibility", acquirable=False, nature="objective",
                structured_ids=(), new_attribute=None):
    rq = {
        "id": rid,
        "description": description,
        "condition_text": evidence or description,
        "category": category,
        "kind": kind,
        "negate": negate,
        "subject": subject,
        "mandatory": mandatory,
        "attribute": attribute,
        "operator": operator,
        "value": value,
        "applies_when": None,
        "evidence": evidence,
        "units": [],
        "section": section,
        "nature": nature,
        "source": "manual",
        "structured_ids": list(structured_ids),
        "user_answerable": nature == "objective",
        "acquirable": acquirable,
        "askable": True,
    }
    if new_attribute:
        rq["new_attribute"] = new_attribute
    return rq


def document(name, mandatory=True, evidence=""):
    return {"name": name, "mandatory": mandatory, "evidence": evidence}


def new_bool(label, question):
    return {"label": label, "data_type": "bool", "question": question, "options": [], "unit": None}


NRI_NEW = new_bool(
    "Non-Resident Indian (NRI)",
    "Are you a Non-Resident Indian (NRI), i.e. ordinarily residing outside India?")
SS_NEW = new_bool(
    "Covered by EPF/EPS or another statutory social-security scheme",
    "Are you currently covered by EPF, EPS or another mandatory statutory social-security scheme?")
ENTERPRISE_NEW = new_bool(
    "Runs a non-farm micro/small enterprise",
    "Do you own or run a non-farm micro or small enterprise (manufacturing, processing, trading or services)?")


def nri_requirement(rid, evidence, structured_ids=()):
    return requirement(
        rid, "x_is_non_resident_indian", "is_true", None,
        "Applicant must not be a Non-Resident Indian (NRIs are excluded).",
        evidence, "residence", kind="exclusion", negate=True,
        section="exclusions", structured_ids=structured_ids, new_attribute=NRI_NEW)


# --------------------------------------------------------------------------- #
# Curated extractions (read from the catalogue text below, written by hand)
# --------------------------------------------------------------------------- #
EXTRACTIONS = {}

# ---- 1. Pradhan Mantri Jan Dhan Yojana (PMJDY) ---------------------------- #
EXTRACTIONS[1] = {
    "summary": "PMJDY is a zero-balance Basic Savings Bank Deposit Account open to Indian citizens aged 10 "
               "years or above who are not Non-Resident Indians; existing standard accounts can be converted.",
    "requirements": {
        "R1": requirement(
            "R1", "is_citizen", "is_true", None,
            "Applicant must be a citizen of India.",
            "The applicant must be a citizen of India.", "citizenship",
            structured_ids=["518bc036-aa1a-4e02-903e-a683d0224dd5"]),
        "R2": requirement(
            "R2", "age", "gte", 10,
            "Applicant must be at least 10 years old.",
            "Any individual aged 10 years and above is eligible to open a PMJDY account.", "age",
            structured_ids=["916e6cba-29fc-49ab-b65a-06a89058c446"]),
        "R3": nri_requirement(
            "R3", "Non-residents of India (NRIs) are not eligible to open a PMJDY account.",
            structured_ids=["353445b8-4a1b-4df9-bf15-bc801db9af39"]),
        "R4": requirement(
            "R4", "has_bank_account", "is_false", None,
            "Applicant should not already hold a standard savings bank account (an existing account can be "
            "converted to a BSBDA under PMJDY).",
            "The applicant should not already possess a standard savings bank account.", "financial",
            mandatory=False, structured_ids=["41ac9ff3-97bb-4bd5-8af4-6796ac5b17b0"]),
    },
    "logic": {"op": "all", "items": ["R1", "R2", "R3", "R4"]},
    "documents": [
        document("Aadhaar Card", True,
                 "Aadhaar Card (If the address has changed, a self-certification of the current address is sufficient)."),
        document("Voter ID Card", False,
                 "Passport, Driving License, Voter’s ID Card, PAN Card, or NREGA Job Card"),
        document("PAN Card", False,
                 "Passport, Driving License, Voter’s ID Card, PAN Card, or NREGA Job Card"),
        document("Passport-size photographs", True,
                 "Two passport-size photographs of the applicant."),
    ],
    "condition_reviews": [
        {"condition_id": "353445b8-4a1b-4df9-bf15-bc801db9af39", "verdict": "incorrect",
         "evidence": "Non-residents of India (NRIs) are not eligible to open a PMJDY account.",
         "note": "Legacy value 'NRI' does not map to area type; replaced by an explicit NRI requirement.",
         "override_accepted": True},
        {"condition_id": "41ac9ff3-97bb-4bd5-8af4-6796ac5b17b0", "verdict": "partially_supported",
         "evidence": "If an existing account holder applies, the account must be converted to a PMJDY account (BSBDA).",
         "note": "Existing account holders may convert, so 'no bank account' is not a bar; kept as a display-only fact.",
         "override_accepted": False},
        {"condition_id": "518bc036-aa1a-4e02-903e-a683d0224dd5", "verdict": "supported",
         "evidence": "The applicant must be a citizen of India.", "note": "Linked to R1.",
         "override_accepted": False},
        {"condition_id": "8af708ae-56ae-4c3a-a3cc-b97d9b31e8e3", "verdict": "not_applicable",
         "evidence": "For the Overdraft facility, the minimum age is 18 and the maximum age is 65 years.",
         "note": "Overdraft age band, not an account-opening condition.", "override_accepted": True},
        {"condition_id": "916e6cba-29fc-49ab-b65a-06a89058c446", "verdict": "supported",
         "evidence": "Any individual aged 10 years and above is eligible to open a PMJDY account.",
         "note": "Linked to R2.", "override_accepted": False},
        {"condition_id": "a382be67-21cb-4b91-a373-7d0edc45baaf", "verdict": "not_applicable",
         "evidence": "For the Overdraft facility, the minimum age is 18 and the maximum age is 65 years.",
         "note": "Overdraft age band, not an account-opening condition.", "override_accepted": True},
    ],
    "notes": {
        "beneficiary_type": "individual",
        "admin": [
            "Overdraft of ₹10,000 requires age 18–65, one account per household and 6 months of satisfactory operation.",
            "Minors below 18 must have the account operated by a parent/guardian.",
            "Existing full-KYC standard accounts can be converted to a BSBDA instead of being refused.",
            "A 'Small Account' can be opened with limited documents under RBI rules.",
        ],
    },
}

# ---- 2. Pradhan Mantri Jeevan Jyoti Bima Yojana (PMJJBY) ------------------ #
EXTRACTIONS[2] = {
    "summary": "PMJJBY is a one-year renewable term life cover of ₹2,00,000 for savings/post-office account "
               "holders aged 18 to 50 at enrolment, with the annual premium collected by auto-debit.",
    "requirements": {
        "R1": requirement(
            "R1", "age", "gte", 18,
            "Applicant must be at least 18 years old at initial enrolment.",
            "The applicant must be aged between 18 years (completed) and 50 years (less than 51 years) at the "
            "time of initial enrollment.", "age", structured_ids=["3e84f1db-28a5-4143-8d70-002e93eef50a"]),
        "R2": requirement(
            "R2", "age", "lte", 50,
            "Applicant must be 50 years or younger at initial enrolment (less than 51).",
            "The applicant must be aged between 18 years (completed) and 50 years (less than 51 years) at the "
            "time of initial enrollment.", "age", structured_ids=["5ac60319-c3ac-4304-b04f-11b00b83a982"]),
        "R3": requirement(
            "R3", "has_bank_account", "is_true", None,
            "Applicant must hold a savings bank account or post office account with a participating bank.",
            "The individual must hold a Savings Bank Account or Post Office Account with a participating "
            "bank/financial institution.", "financial", acquirable=True,
            structured_ids=["e3b68675-b01b-444e-b5c9-89a44846dd8e"]),
    },
    "logic": {"op": "all", "items": ["R1", "R2", "R3"]},
    "documents": [
        document("PMJJBY enrollment-cum-consent form", True,
                 "Duly filled and signed PMJJBY Enrollment Form (Mandate/Consent Form)."),
        document("Aadhaar Card", True,
                 "Proof of identity and address (Aadhaar Card, PAN Card, or other KYC documents, if required by the bank)."),
        document("Bank passbook or statement", True,
                 "Savings Bank Account details (Account Number, IFSC code, or Passbook)."),
    ],
    "condition_reviews": [
        {"condition_id": "030e2f3b-5192-4815-8a31-ba590429adfe", "verdict": "not_applicable",
         "evidence": "Coverage ceases automatically once the insured member attains the age of 55 years "
                     "(no further renewal is permitted).",
         "note": "Renewal cessation, not an enrolment condition; enrolment cap is 50.", "override_accepted": True},
        {"condition_id": "3e84f1db-28a5-4143-8d70-002e93eef50a", "verdict": "supported",
         "evidence": "The applicant must be aged between 18 years (completed)",
         "note": "Linked to R1.", "override_accepted": False},
        {"condition_id": "5ac60319-c3ac-4304-b04f-11b00b83a982", "verdict": "supported",
         "evidence": "and 50 years (less than 51 years) at the time of initial enrollment.",
         "note": "Linked to R2.", "override_accepted": False},
        {"condition_id": "e3b68675-b01b-444e-b5c9-89a44846dd8e", "verdict": "supported",
         "evidence": "The individual must hold a Savings Bank Account or Post Office Account with a participating bank",
         "note": "Linked to R3.", "override_accepted": False},
    ],
    "notes": {
        "beneficiary_type": "individual",
        "admin": [
            "Annual auto-debit consent and the enrolment mandate are procedural steps, captured by the enrolment form.",
            "Late enrolment typically needs a self-declaration of good health.",
            "A 45-day waiting period applies (accidental deaths excepted); cover ends at age 55.",
            "Coverage is restricted to one account even if enrolled through several accounts.",
        ],
    },
}

# ---- 3. Pradhan Mantri Suraksha Bima Yojana (PMSBY) ----------------------- #
EXTRACTIONS[3] = {
    "summary": "PMSBY is a ₹20-per-year accidental death and disability cover for savings account holders "
               "aged 18 to 70 with a participating bank.",
    "requirements": {
        "R1": requirement(
            "R1", "age", "gte", 18,
            "Applicant must be at least 18 years old.",
            "Age Criteria: Applicants must be between 18 years and 70 years of age.", "age",
            structured_ids=["01cd3abf-0808-4d2e-8fa6-45c75b309e15"]),
        "R2": requirement(
            "R2", "age", "lte", 70,
            "Applicant must be 70 years old or younger.",
            "Age Criteria: Applicants must be between 18 years and 70 years of age.", "age",
            structured_ids=["23647f39-5b95-4c3f-b2e0-b014e53ff874"]),
        "R3": requirement(
            "R3", "has_bank_account", "is_true", None,
            "Applicant must hold a savings bank account (Jan Dhan accounts qualify) with a participating bank.",
            "Bank Account Requirement: Must hold a Savings Bank Account (including Jan Dhan accounts) with a "
            "participating bank.", "financial", acquirable=True,
            structured_ids=["b3e14968-e640-427d-b0b3-85d1bcfe0945"]),
    },
    "logic": {"op": "all", "items": ["R1", "R2", "R3"]},
    "documents": [
        document("PMSBY consent-cum-declaration form", True,
                 "Duly filled and signed Consent-cum-Declaration Form (Enrollment Form)."),
        document("Bank passbook or statement", True,
                 "Bank Passbook or Statement (for account verification details)."),
        document("Aadhaar Card", True,
                 "Aadhaar Card (for identity and KYC verification)."),
    ],
    "condition_reviews": [
        {"condition_id": "01cd3abf-0808-4d2e-8fa6-45c75b309e15", "verdict": "supported",
         "evidence": "Applicants must be between 18 years and 70 years of age.",
         "note": "Linked to R1.", "override_accepted": False},
        {"condition_id": "23647f39-5b95-4c3f-b2e0-b014e53ff874", "verdict": "supported",
         "evidence": "Applicants must be between 18 years and 70 years of age.",
         "note": "Linked to R2.", "override_accepted": False},
        {"condition_id": "b3e14968-e640-427d-b0b3-85d1bcfe0945", "verdict": "supported",
         "evidence": "Must hold a Savings Bank Account (including Jan Dhan accounts) with a participating bank.",
         "note": "Linked to R3.", "override_accepted": False},
    ],
    "notes": {
        "beneficiary_type": "individual",
        "admin": [
            "Annual premium of ₹20 is auto-debited with one-time consent (procedural).",
            "Listed exclusions (natural death, suicide, war, disability not caused by an accident, criminal acts) "
            "are claim exclusions, not enrolment conditions.",
            "Cover runs from 1 June to 31 May and is renewable annually.",
        ],
    },
}

# ---- 4. Atal Pension Yojana (APY) ----------------------------------------- #
EXTRACTIONS[4] = {
    "summary": "APY is a guaranteed monthly pension (₹1,000–₹5,000 from age 60) for Indian citizens aged 18 to 40 "
               "who are not income-tax payers and are not covered by another statutory social-security scheme.",
    "requirements": {
        "R1": requirement(
            "R1", "is_citizen", "is_true", None,
            "Applicant must be an Indian citizen.",
            "Citizenship: Must be an Indian citizen.", "citizenship",
            structured_ids=["afcac5e6-ea3e-4d98-9ec7-b3b6cc51b2cf"]),
        "R2": requirement(
            "R2", "age", "gte", 18,
            "Applicant must be at least 18 years old.",
            "Age Requirement: Must be between 18 years and 40 years of age.", "age",
            structured_ids=["169a7018-142c-4bda-9d79-22efab66d8e0"]),
        "R3": requirement(
            "R3", "age", "lte", 40,
            "Applicant must be 40 years old or younger.",
            "Age Requirement: Must be between 18 years and 40 years of age.", "age",
            structured_ids=["5f8cc306-0d73-4057-997c-c21cfdd47832"]),
        "R4": nri_requirement(
            "R4", "Non-Residents: Non-Resident Indians (NRIs) are generally excluded",
            structured_ids=["42c351e0-27b8-4ca1-969d-3568e556e869"]),
        "R5": requirement(
            "R5", "is_income_tax_payer", "is_false", None,
            "Applicant must not be (and must not have been) an income-tax payer.",
            "Any individual who is or has been an income-tax payer (meaning they are assessed for income tax under "
            "the Income Tax Act, 1961) is ineligible to join APY.", "financial",
            kind="exclusion", section="exclusions"),
        "R6": requirement(
            "R6", "x_covered_by_statutory_social_security", "is_true", None,
            "Applicant must not already be covered by EPF, EPS or another mandatory statutory social-security scheme.",
            "Individuals already receiving benefits under other mandatory statutory social security schemes "
            "(e.g., EPF, EPS) may be restricted", "financial", kind="exclusion", negate=True,
            section="exclusions", structured_ids=["b0e0b069-99a1-4f34-be36-92f1fae4a83f"],
            new_attribute=SS_NEW),
    },
    "logic": {"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6"]},
    "documents": [
        document("Aadhaar Card", True,
                 "Aadhaar Card: Mandatory for KYC (Know Your Customer) verification."),
        document("Bank passbook or statement", True,
                 "Savings Bank Account Details: Account number and Bank IFSC Code (or Post Office Savings Account details)."),
        document("APY registration form", True, "Duly Filled APY Registration Form: The physical or digital application form."),
    ],
    "condition_reviews": [
        {"condition_id": "1625a75d-cdc6-4781-b749-7ac18c0bafc4", "verdict": "not_applicable",
         "evidence": "Pension scheme for unorganized sector workers.",
         "note": "Describes the target group in the description; APY is open to any eligible citizen aged 18–40.",
         "override_accepted": True},
        {"condition_id": "169a7018-142c-4bda-9d79-22efab66d8e0", "verdict": "supported",
         "evidence": "Age Requirement: Must be between 18 years and 40 years of age.",
         "note": "Linked to R2.", "override_accepted": False},
        {"condition_id": "42c351e0-27b8-4ca1-969d-3568e556e869", "verdict": "incorrect",
         "evidence": "Non-Residents: Non-Resident Indians (NRIs) are generally excluded",
         "note": "Legacy value 'india' did not map; became a meaningless 'state exists'. Replaced by R4.",
         "override_accepted": True},
        {"condition_id": "5f8cc306-0d73-4057-997c-c21cfdd47832", "verdict": "supported",
         "evidence": "Age Requirement: Must be between 18 years and 40 years of age.",
         "note": "Linked to R3.", "override_accepted": False},
        {"condition_id": "afcac5e6-ea3e-4d98-9ec7-b3b6cc51b2cf", "verdict": "supported",
         "evidence": "Citizenship: Must be an Indian citizen.",
         "note": "Linked to R1.", "override_accepted": False},
        {"condition_id": "b0e0b069-99a1-4f34-be36-92f1fae4a83f", "verdict": "incorrect",
         "evidence": "Individuals already receiving benefits under other mandatory statutory social security "
                     "schemes (e.g., EPF, EPS) may be restricted",
         "note": "'Receives a pension' does not capture EPF/EPS coverage; replaced by R6.",
         "override_accepted": True},
    ],
    "notes": {
        "beneficiary_type": "individual",
        "admin": [
            "Enrolment requires a savings/post-office account and an auto-debit mandate (procedural).",
            "The 20-year minimum contribution period follows from the age band (entry by 40, pension at 60).",
            "Existing APY subscribers who later become NRIs may continue the account.",
        ],
    },
}

# ---- 5. Pradhan Mantri Mudra Yojana (PMMY) -------------------------------- #
EXTRACTIONS[5] = {
    "summary": "PMMY provides collateral-free loans up to ₹10 lakh to Indian citizens running non-corporate, "
               "non-farm micro/small enterprises who are not loan defaulters.",
    "requirements": {
        "R1": requirement(
            "R1", "is_citizen", "is_true", None,
            "Applicant must be an Indian citizen.",
            "Any Indian Citizen who is engaged in an income-generating activity", "citizenship",
            structured_ids=["7e2bbd18-7d8b-41f6-8a12-208f3e02f457"]),
        "R2": requirement(
            "R2", "x_runs_non_farm_micro_enterprise", "is_true", None,
            "Applicant must be a proprietor, partner or owner of a non-corporate, non-farm micro/small enterprise "
            "with an income-generating activity (manufacturing, processing, trading or services).",
            "The applicant must be a proprietor, partner, or owner of a Non-Corporate Small Business Segment "
            "(NCSBS) unit.", "occupation", structured_ids=["702ef0b8-823a-4ef8-abd2-26a018b9f958"],
            new_attribute=ENTERPRISE_NEW),
        "R3": requirement(
            "R3", "applies_as_organisation", "is_true", None,
            "Applicant or business must not be a large corporate entity or a company registered under the "
            "Companies Act.",
            "Large corporate entities or businesses registered under the Companies Act.", "other",
            kind="exclusion", negate=True, section="exclusions"),
        "R4": requirement(
            "R4", "loan_default_history", "is_false", None,
            "Applicant and business must not be a defaulter on any previous loan from a bank or financial institution.",
            "The applicant or the business must not be a defaulter on any previous loan from any bank or "
            "financial institution.", "financial", kind="exclusion", section="exclusions"),
        "R5": requirement(
            "R5", "is_farmer", "is_false", None,
            "Businesses engaged purely in agricultural activities are not covered (a non-farm enterprise is required).",
            "Businesses engaged purely in agricultural activities (e.g., crop cultivation, horticulture).",
            "occupation", kind="exclusion", mandatory=False, section="exclusions",
            structured_ids=["9a45cc4c-69d6-49e8-8c25-91b7174ea4da"]),
    },
    "logic": {"op": "all", "items": ["R1", "R2", "R3", "R4", "R5"]},
    "documents": [
        document("Mudra loan application form", True, "Duly filled Mudra loan application form."),
        document("Proof of identity", True, "Proof of Identity (Aadhaar Card, Voter ID, Passport, Driving License)."),
        document("Proof of residence", True,
                 "Proof of Residence (Electricity Bill, Telephone Bill, Property Tax Receipt, Aadhaar Card)."),
        document("Passport-size photographs", True, "Passport-sized photographs of the applicant(s)."),
        document("Business establishment proof", True,
                 "Proof of business establishment (e.g., Udyam Registration Certificate, Business License, "
                 "Registration Certificates)."),
        document("Bank statements", False,
                 "Bank statements (for the last six to twelve months) of the existing account."),
        document("Business plan / project report", False,
                 "Business Plan/Project Report (mandatory for Kishore and Tarun loan applicants detailing technical "
                 "and economic viability)."),
    ],
    "condition_reviews": [
        {"condition_id": "702ef0b8-823a-4ef8-abd2-26a018b9f958", "verdict": "incorrect",
         "evidence": "manufacturing, processing, trading, or service sector",
         "note": "These are business sectors, not occupation values; replaced by R2 (non-farm enterprise).",
         "override_accepted": True},
        {"condition_id": "7e2bbd18-7d8b-41f6-8a12-208f3e02f457", "verdict": "supported",
         "evidence": "Any Indian Citizen", "note": "Linked to R1.", "override_accepted": False},
        {"condition_id": "9a45cc4c-69d6-49e8-8c25-91b7174ea4da", "verdict": "partially_supported",
         "evidence": "Businesses engaged purely in agricultural activities (e.g., crop cultivation, horticulture).",
         "note": "Only purely agricultural businesses are excluded; kept as a display-only fact linked to R5.",
         "override_accepted": False},
    ],
    "notes": {
        "beneficiary_type": "mixed",
        "admin": [
            "Loan categories: Shishu up to ₹50,000; Kishore ₹50,001–₹5,00,000; Tarun ₹5,00,001–₹10,00,000.",
            "Loans are collateral-free, backed by CGFMU credit guarantee.",
            "Personal-consumption loans and pure agriculture are outside the scheme.",
            "KYC per the Member Lending Institution is procedural; the business plan is mandatory for Kishore/Tarun.",
        ],
    },
}


# --------------------------------------------------------------------------- #
# Build + validate
# --------------------------------------------------------------------------- #
def main() -> int:
    with gzip.open(CATALOG, "rt", encoding="utf-8") as fh:
        catalog = json.load(fh)
    schemes = catalog["schemes"][:FIRST_N]
    all_conds = catalog["conditions"]

    rows, failures = [], []
    for scheme in schemes:
        sid = scheme["id"]
        curated = EXTRACTIONS.get(sid)
        if curated is None:
            failures.append(f"scheme {sid}: no curated extraction")
            continue

        conds = [c for c in all_conds if c["scheme_id"] == sid]
        scheme_obj = SimpleNamespace(**{k: scheme.get(k) for k in (
            "id", "name", "target_audience", "description", "eligibility", "exclusions",
            "benefits", "documents_required", "application_process")})
        cond_objs = [SimpleNamespace(**c) for c in conds]

        sections = extraction.scheme_sections(scheme_obj)
        corpus = extraction.Corpus(sections)
        structured = build_structured(sid, cond_objs)
        structured_ids = {str(c.id) for c in cond_objs}

        reqs = curated["requirements"]
        logic = curated["logic"]
        reviews = curated["condition_reviews"]
        docs = curated["documents"]
        notes = {"version": "manual-first5", "complete": True, "dropped": [], "incomplete_reasons": [],
                 "overrides_rejected": [], "unit_status": {}, "administrative_notes": [],
                 "beneficiary_type": curated["notes"]["beneficiary_type"],
                 "admin": curated["notes"]["admin"], "verification": "hand-written from bundled catalogue text",
                 "source_chars": sum(len(v) for v in sections.values())}

        # --- evidence must be a real quote from the scheme text (pipeline rule)
        for rq in reqs.values():
            if not corpus.supports(rq["evidence"]):
                failures.append(f"scheme {sid} {rq['id']}: evidence is not in the scheme text: {rq['evidence'][:70]!r}")
            for d in docs:
                if d["evidence"] and not corpus.supports(d["evidence"]):
                    failures.append(f"scheme {sid} document {d['name']!r}: evidence not in text")

        # --- references must be real structured conditions / requirement ids
        for rq in reqs.values():
            for cid in rq["structured_ids"]:
                if cid not in structured_ids:
                    failures.append(f"scheme {sid} {rq['id']}: unknown structured id {cid}")
        for rv in reviews:
            if rv["condition_id"] not in structured_ids:
                failures.append(f"scheme {sid}: review for unknown condition {rv['condition_id']}")
        refs = set()

        def walk(node):
            if isinstance(node, str):
                refs.add(node)
            elif isinstance(node, dict):
                if "req" in node:
                    refs.add(node["req"])
                for item in node.get("items") or []:
                    walk(item)
        walk(logic)
        if refs - set(reqs):
            failures.append(f"scheme {sid}: logic references missing requirements {refs - set(reqs)}")

        # --- run the app's own merge: combine(structured, reviewed set)
        aiset = {"requirements": reqs, "logic": logic, "documents": docs, "review": reviews,
                 "notes": notes, "summary": curated["summary"], "set_id": None,
                 "status": "ok", "complete": True}
        eff = extraction.combine(structured, aiset)

        for rid, rq in eff["requirements"].items():
            attr = REGISTRY.get(rq["attribute"])
            declared = rq["attribute"] in {r.get("attribute") for r in reqs.values() if r.get("new_attribute")}
            if attr is None and not declared:
                failures.append(f"scheme {sid} {rid}: attribute {rq['attribute']!r} is neither static nor declared")
            try:
                outcome = evaluate_requirement(rq, lambda _a: (None, False))
            except Exception as exc:  # noqa: BLE001
                failures.append(f"scheme {sid} {rid}: evaluation crashed: {exc}")
                continue
            if outcome.status == "not_applicable":
                failures.append(f"scheme {sid} {rid}: unexpectedly not applicable")
        eff_refs = set()

        def walk_eff(node):
            if isinstance(node, str):
                eff_refs.add(node)
            elif isinstance(node, dict):
                if "req" in node:
                    eff_refs.add(node["req"])
                for item in node.get("items") or []:
                    walk_eff(item)
        walk_eff(eff["logic"])
        if eff_refs - set(eff["requirements"]):
            failures.append(f"scheme {sid}: effective logic references missing requirements {eff_refs - set(eff['requirements'])}")

        # --- no fact may be enforced twice (a legacy condition left unlinked while a manual
        #     requirement already covers the same attribute would be evaluated twice)
        manual_attrs = {rq["attribute"] for rq in reqs.values()}
        for rid, rq in eff["requirements"].items():
            if rq.get("source") == "structured" and rq["attribute"] in manual_attrs:
                failures.append(f"scheme {sid}: legacy {rid} ({rq['attribute']}) duplicates a manual requirement")

        # --- structured conditions we rejected must really be gone
        for rv in reviews:
            if rv["override_accepted"]:
                still = [rid for rid, rq in eff["requirements"].items()
                         if rv["condition_id"] in rq.get("structured_ids", []) and rq.get("source") == "structured"]
                if still:
                    failures.append(f"scheme {sid}: accepted override for {rv['condition_id']} did not remove {still}")

        record = {
            "scheme_id": sid,
            "scheme_name": scheme["name"],
            "provider": "manual",
            "model": "hand-reviewed (no LLM)",
            "text_hash": extraction.text_hash(scheme_obj, cond_objs),
            "status": "ok",
            "summary": curated["summary"],
            "requirements": reqs,
            "logic": logic,
            "documents": docs,
            "condition_reviews": reviews,
            "notes": notes,
            "saved_at": datetime.now(timezone.utc).isoformat(),
        }
        rows.append(record)
        print(f"scheme {sid:>4}  {len(reqs)} requirements  {len(docs)} documents  "
              f"{sum(1 for r in eff['requirements'].values())} effective  | {scheme['name']}")

    if failures:
        print("\nFAILED:", file=sys.stderr)
        for f in failures:
            print("  -", f, file=sys.stderr)
        return 1

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8") as fh:
        for record in rows:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
    print(f"\nwrote {len(rows)} records to {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
