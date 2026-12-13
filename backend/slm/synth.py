"""
Synthetic eligibility corpus with EXACT labels (the logic tree is built first, the text is rendered from it).

Every phrasing template has a stable id; ~20% of templates are HELD OUT (never used for training) so the
"unseen wording" test measures generalisation rather than memorisation. Structures cover AND / OR / nesting /
exceptions / conditional requirements / exclusions / age relaxations / subjective (COND) / unsafe-to-interpret
(REVIEW) / no-condition (NONE) / list groups.

    python slm/synth.py            # writes data/synth_{train,val,test_iid,test_ood}.jsonl and doc-level sets
"""
from __future__ import annotations

import json
import os
import random
import re
import zlib

from dsl import CATALOGUE, fmt, negate

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
STATES = [(o["value"], o["label"]) for o in CATALOGUE["state"]["options"]]
EDU = ["none", "primary", "upper_primary", "secondary", "higher_secondary", "diploma", "graduate", "postgraduate",
       "doctorate"]
EDU_RANK = {"none": 0, "primary": 1, "upper_primary": 2, "secondary": 3, "higher_secondary": 4, "diploma": 4.5,
            "graduate": 5, "postgraduate": 6, "doctorate": 7}


_STATE_RE = re.compile("|".join(sorted((re.escape(lbl) for _, lbl in STATES), key=len, reverse=True)))
_NUM_RE = re.compile(r"\d+(?:[.,]\d+)*")


class Skip(Exception):
    """A training example would need a held-out phrasing: generate a different one."""


def pattern(text: str) -> str:
    """The phrasing pattern: numbers and state names masked, so '18 years' and '21 years' are one template."""
    return _NUM_RE.sub("#", _STATE_RE.sub("<STATE>", text))


def heldout(template: str) -> bool:
    return zlib.crc32(pattern(template).encode()) % 5 == 0


class Ctx:
    """Template picker for one example: 'train' never uses held-out templates; 'ood' prefers them."""
    def __init__(self, rng, mode):
        self.rng, self.mode, self.used_heldout = rng, mode, False

    def pick(self, options):
        if self.mode == "train":
            pool = [o for o in options if not heldout(o)]
            if not pool:
                raise Skip()
        else:
            ho = [o for o in options if heldout(o)]
            pool = ho if ho and self.rng.random() < 0.85 else options
        t = self.rng.choice(pool)
        self.used_heldout |= heldout(t)
        return t


C = lambda a, op, v: ("cond", a, op, v)          # noqa: E731
ALL = lambda *xs: ("all", list(xs))             # noqa: E731
ANY = lambda *xs: ("any", list(xs))             # noqa: E731


def indian(n: int) -> str:
    s = str(int(n))
    if len(s) <= 3:
        return s
    head, tail = s[:-3], s[-3:]
    parts = []
    while len(head) > 2:
        parts.insert(0, head[-2:])
        head = head[:-2]
    if head:
        parts.insert(0, head)
    return ",".join(parts) + "," + tail


def money(rng, x: int) -> str:
    lakh = x / 100000
    lk = (f"{lakh:g}" if lakh != int(lakh) else str(int(lakh)))
    styles = [f"Rs. {indian(x)}", f"₹{indian(x)}", f"Rs {x}", f"₹ {lk} lakh", f"Rs. {lk} lakh", f"{indian(x)} rupees",
              f"Rs.{indian(x)}/-"]
    return rng.choice(styles)


# --------------------------------------------------------------------------- concept bank
# Each concept returns {tree, vp: [base-form verb phrases], noun: [plural noun phrases for people meeting it],
# item: [list-item forms]}. Text templates are literal strings so they get stable held-out ids.
def concepts(rng, wide=False):
    """wide=True draws numbers from wide ranges so the model learns to COPY digits (round 2)."""
    W = lambda lst, lo, hi, step=1: rng.randrange(lo, hi + 1, step) if wide else rng.choice(lst)  # noqa: E731
    out = []
    n = W([14, 16, 18, 21, 25, 35, 40, 45, 50, 55, 58, 60, 65], 5, 80)
    out.append(dict(tree=C("age", ">=", n), vp=[f"be at least {n} years of age", f"be {n} years of age or above",
                                                f"have attained the age of {n} years", f"not be less than {n} years old",
                                                f"be aged {n} years or more", f"have completed {n} years of age"],
                    noun=[f"persons aged {n} years or above", f"applicants who are at least {n} years old"],
                    item=[f"Minimum age: {n} years", f"Age {n} years and above"]))
    n = W([18, 21, 25, 30, 35, 40, 45, 50, 60], 10, 85)
    out.append(dict(tree=C("age", "<=", n), vp=[f"not be more than {n} years of age", f"not exceed {n} years of age",
                                                f"be {n} years of age or below", f"not have crossed the age of {n} years",
                                                f"be aged {n} years or less"],
                    noun=[f"persons up to {n} years of age"], item=[f"Maximum age: {n} years", f"Upper age limit {n} years"]))
    n = W([18, 21, 25, 30, 35, 40, 45, 60], 6, 85)
    out.append(dict(tree=C("age", "<", n), vp=[f"be below {n} years of age", f"be under {n} years of age",
                                               f"be less than {n} years old"],
                    noun=[f"persons below {n} years of age", f"children under {n} years"], item=[f"Age below {n} years"]))
    n = W([18, 40, 50, 55, 58, 60, 65, 70, 80], 5, 85)
    out.append(dict(tree=C("age", ">", n), vp=[f"be above {n} years of age", f"be more than {n} years old",
                                               f"be over {n} years of age"],
                    noun=[f"persons above {n} years of age", f"persons older than {n} years"], item=[f"Age above {n} years"]))
    a = W([14, 16, 18, 21, 25], 5, 60)
    b = a + W([5, 10, 12, 15, 17, 22, 27, 32, 42], 2, 40)
    out.append(dict(tree=ALL(C("age", ">=", a), C("age", "<=", b)),
                    vp=[f"be between {a} and {b} years of age", f"be aged {a} to {b} years",
                        f"fall within the age group of {a}-{b} years", f"be in the age bracket of {a} to {b} years"],
                    noun=[f"persons aged {a} to {b} years", f"youth between {a} and {b} years of age"],
                    item=[f"Age: {a}-{b} years", f"Age between {a} and {b} years"]))
    x = W([50000, 72000, 100000, 120000, 150000, 200000, 250000, 300000, 350000, 450000, 500000, 600000,
                    800000, 1000000], 20000, 2000000, 5000)
    m = money(rng, x)
    out.append(dict(tree=C("annual_family_income", "<=", x),
                    vp=[f"have an annual family income not exceeding {m}", f"have a family income of up to {m} per annum",
                        f"belong to a family with an annual income of not more than {m}",
                        f"have an annual family income of {m} or less", f"have a total family income of {m} or below per year"],
                    noun=[f"families with an annual income up to {m}"],
                    item=[f"Annual family income up to {m}", f"Family income: not more than {m} per annum"]))
    out.append(dict(tree=C("annual_family_income", "<", x),
                    vp=[f"belong to a family whose annual income is below {m}", f"have a family income of less than {m} per year",
                        f"have an annual household income below {m}"],
                    noun=[f"families earning less than {m} a year"], item=[f"Family income below {m}"]))
    out.append(dict(tree=C("annual_family_income", ">", x),
                    vp=[f"have an annual family income above {m}", f"belong to a family earning more than {m} per annum"],
                    noun=[f"families with an annual income above {m}", f"persons whose family income exceeds {m}"],
                    item=[f"Family income above {m}"]))
    out.append(dict(tree=C("annual_income", "<=", x),
                    vp=[f"have a personal annual income not exceeding {m}", f"earn not more than {m} per annum",
                        f"have an individual income of up to {m} per year"],
                    noun=[f"persons earning up to {m} a year"], item=[f"Applicant's own income up to {m}"]))
    out.append(dict(tree=C("gender", "=", "female"), vp=["be a woman", "be female", "be a female"],
                    noun=["women", "female applicants", "women applicants", "girls and women"],
                    item=["Women", "Female applicants only"]))
    out.append(dict(tree=C("gender", "=", "male"), vp=["be a male", "be male"], noun=["men", "male applicants"],
                    item=["Male applicants"]))
    out.append(dict(tree=ALL(C("gender", "=", "female"), C("marital_status", "=", "widowed")), vp=["be a widow"],
                    noun=["widows", "widowed women"], item=["Widows", "A widow"]))
    out.append(dict(tree=ALL(C("gender", "=", "female"), C("marital_status", "=", "divorced")),
                    vp=["be a divorced woman", "be a divorcee woman"], noun=["divorced women"], item=["Divorced women"]))
    out.append(dict(tree=ALL(C("gender", "=", "female"), C("marital_status", "=", "abandoned")),
                    vp=["be a deserted woman", "be an abandoned woman"], noun=["deserted women", "abandoned women"],
                    item=["Deserted women"]))
    out.append(dict(tree=ALL(C("gender", "=", "female"), C("marital_status", "IN", ("widowed", "divorced", "abandoned"))),
                    vp=["be a widow, divorced woman or abandoned woman", "be a widowed, divorced or deserted woman"],
                    noun=["widows, divorced women and abandoned women"], item=["Widows, divorcees or deserted women"]))
    out.append(dict(tree=C("marital_status", "=", "never_married"), vp=["be unmarried", "be single and never married"],
                    noun=["unmarried persons", "unmarried girls"], item=["Unmarried"]))
    out.append(dict(tree=C("marital_status", "=", "married"), vp=["be married"], noun=["married persons", "married couples"],
                    item=["Married"]))
    cat = rng.choice([(("sc",), ["Scheduled Caste (SC)", "SC", "Scheduled Caste"]),
                      (("st",), ["Scheduled Tribe (ST)", "ST", "Scheduled Tribe"]),
                      (("obc",), ["Other Backward Classes (OBC)", "OBC", "backward class"]),
                      (("sc", "st"), ["SC/ST", "Scheduled Caste or Scheduled Tribe", "SC or ST"]),
                      (("sc", "st", "obc"), ["SC, ST or OBC", "SC/ST/OBC", "Scheduled Caste, Scheduled Tribe or OBC"])])
    vals, names = cat
    nm = rng.choice(names)
    tree = C("social_category", "=", vals[0]) if len(vals) == 1 else C("social_category", "IN", vals)
    out.append(dict(tree=tree, vp=[f"belong to the {nm} category", f"belong to the {nm} community", f"be from the {nm} category",
                                   f"be a member of the {nm} community"],
                    noun=[f"{nm} candidates", f"applicants belonging to the {nm} category", f"{nm} applicants"],
                    item=[f"{nm} candidates", f"Belonging to {nm}"]))
    out.append(dict(tree=C("social_category", "=", "general"), vp=["belong to the general category"],
                    noun=["general category candidates", "candidates of the unreserved category"], item=["General category"]))
    out.append(dict(tree=C("is_minority", "=", True), vp=["belong to a minority community", "belong to a notified minority community"],
                    noun=["members of minority communities", "minority candidates"], item=["Minority community members"]))
    out.append(dict(tree=C("religion", "IN", ("muslim", "christian", "sikh", "buddhist", "jain", "parsi")),
                    vp=["belong to the Muslim, Christian, Sikh, Buddhist, Jain or Parsi community"],
                    noun=["Muslims, Christians, Sikhs, Buddhists, Jains and Parsis"], item=["Muslim, Christian, Sikh, Buddhist, Jain or Parsi"]))
    sv, sl = rng.choice(STATES)
    out.append(dict(tree=C("state", "=", sv), vp=[f"be a resident of {sl}", f"be a permanent resident of {sl}", f"be domiciled in {sl}",
                                                 f"be a native of {sl}", f"have a domicile of {sl}", f"reside in {sl}"],
                    noun=[f"residents of {sl}", f"persons domiciled in {sl}", f"natives of {sl}"],
                    item=[f"Resident of {sl}", f"Domicile of {sl}"]))
    out.append(dict(tree=C("residence_area", "=", "rural"), vp=["reside in a rural area", "live in a village", "be a resident of a rural area"],
                    noun=["rural residents", "persons living in rural areas"], item=["Residing in a rural area"]))
    out.append(dict(tree=C("residence_area", "=", "urban"), vp=["reside in an urban area", "live in a town or city"],
                    noun=["urban residents", "persons living in urban areas"], item=["Residing in an urban area"]))
    out.append(dict(tree=C("is_citizen", "=", True), vp=["be a citizen of India", "be an Indian citizen", "be an Indian national"],
                    noun=["Indian citizens"], item=["Citizen of India"]))
    bools = [("is_farmer", ["be a farmer", "be engaged in agriculture", "be a cultivator"], ["farmers", "cultivators"]),
             ("is_agricultural_labourer", ["be an agricultural labourer", "work as a farm labourer"], ["agricultural labourers"]),
             ("is_fisherman", ["be a fisherman", "be engaged in fishing", "be a traditional fisherman"], ["fishermen", "fisherfolk"]),
             ("is_weaver", ["be a handloom weaver", "be a weaver"], ["weavers", "handloom weavers"]),
             ("is_artisan", ["be an artisan", "be a traditional artisan"], ["artisans"]),
             ("is_street_vendor", ["be a street vendor"], ["street vendors"]),
             ("is_construction_worker", ["be a construction worker", "be a building construction worker"], ["construction workers"]),
             ("is_bocw_registered", ["be registered with the Building and Other Construction Workers Welfare Board"],
              ["registered construction workers"]),
             ("is_daily_wage_worker", ["be a daily wage worker", "work as a daily wage labourer"], ["daily wage workers"]),
             ("is_student", ["be a student", "be currently studying", "be a regular student"], ["students"]),
             ("is_unemployed", ["be unemployed", "be without any employment"], ["unemployed youth", "unemployed persons"]),
             ("is_self_employed", ["be self-employed"], ["self-employed persons"]),
             ("is_government_employee", ["be a government employee", "be in government service"],
              ["government employees", "persons in government service"]),
             ("is_disabled", ["be a person with disability", "be differently abled", "be physically challenged"],
              ["persons with disabilities", "differently abled persons", "divyang persons"]),
             ("is_bpl", ["belong to a BPL family", "belong to a family below the poverty line", "hold a BPL card"],
              ["BPL families", "families below the poverty line"]),
             ("is_income_tax_payer", ["be an income tax payer", "pay income tax"], ["income tax payers", "persons paying income tax"]),
             ("is_orphan", ["be an orphan"], ["orphans"]),
             ("is_shg_member", ["be a member of a Self Help Group", "be an SHG member"], ["SHG members", "members of Self Help Groups"]),
             ("is_ex_serviceman_or_dependent", ["be an ex-serviceman or a dependent of an ex-serviceman"],
              ["ex-servicemen and their dependents"]),
             ("owns_agricultural_land", ["own agricultural land", "possess cultivable land"],
              ["land-owning farmers", "persons owning agricultural land"]),
             ("is_landless", ["be landless"], ["landless persons", "landless families"]),
             ("has_pucca_house", ["own a pucca house", "have a pucca house"], ["persons owning a pucca house"]),
             ("has_bank_account", ["have a bank account in his or her own name", "hold a savings bank account"], ["bank account holders"]),
             ("aadhaar_bank_linked", ["have an Aadhaar-seeded bank account", "have a bank account linked with Aadhaar"],
              ["persons with Aadhaar-linked bank accounts"]),
             ("is_pregnant", ["be a pregnant woman", "be pregnant"], ["pregnant women"]),
             ("is_pensioner", ["be receiving a pension", "be a pensioner"], ["pensioners"]),
             ("family_member_income_tax_payer", ["have a family member who pays income tax"], ["families with an income tax payer"]),
             ("govt_employee_in_family", ["have a family member in government service"], ["families with a government employee"])]
    for attr, vps, nouns in bools:
        out.append(dict(tree=C(attr, "=", True), vp=vps, noun=nouns, item=[nouns[0].capitalize()]))
    out.append(dict(tree=C("applies_as_organisation", "=", False), vp=["be an individual", "apply as an individual"],
                    noun=["individuals", "individual applicants"], item=["Individuals only"]))
    out.append(dict(tree=C("applies_as_organisation", "=", True),
                    vp=["be a registered organisation", "be a registered society, trust or company"],
                    noun=["registered organisations", "registered NGOs"], item=["Registered organisations"]))
    p = W([40, 50, 60, 80], 20, 100, 5)
    out.append(dict(tree=C("disability_percentage", ">=", p),
                    vp=[f"have a disability of at least {p}%", f"have {p}% or more disability", f"have a benchmark disability of not less than {p}%"],
                    noun=[f"persons with {p}% or more disability"], item=[f"Disability of {p}% and above"]))
    n = W([1, 2, 2.5, 5, 10], 1, 40) / (2 if wide else 1)
    out.append(dict(tree=C("land_size_acres", "<=", n),
                    vp=[f"own not more than {n:g} acres of agricultural land", f"have a landholding of up to {n:g} acres",
                        f"not own more than {n:g} acres of land"],
                    noun=[f"small farmers holding up to {n:g} acres"], item=[f"Landholding up to {n:g} acres"]))
    p = W([50, 55, 60, 65, 75, 80, 85, 90], 33, 95)
    out.append(dict(tree=C("exam_percentage", ">=", p),
                    vp=[f"have secured at least {p}% marks in the qualifying examination",
                        f"have obtained not less than {p}% marks in the previous examination", f"have scored {p}% or above in the last examination"],
                    noun=[f"students with {p}% or more marks"], item=[f"Minimum {p}% marks in the qualifying exam"]))
    lvl, phr = rng.choice([("secondary", ["have passed Class 10", "have passed the SSLC examination", "have passed matriculation"]),
                           ("higher_secondary", ["have passed Class 12", "have passed the higher secondary examination"]),
                           ("graduate", ["be a graduate", "have a bachelor's degree from a recognised university"]),
                           ("postgraduate", ["have a postgraduate degree", "hold a master's degree"])])
    ok = tuple(e for e in EDU if EDU_RANK[e] >= EDU_RANK[lvl])
    out.append(dict(tree=C("education_level", "IN", ok), vp=phr, noun=[f"persons who {phr[0][5:] if phr[0].startswith('have ') else phr[0]}"],
                    item=[phr[0][0].upper() + phr[0][1:]]))
    n = W([3, 5, 10, 15], 1, 25)
    out.append(dict(tree=C("years_in_state", ">=", n),
                    vp=[f"have been residing in the state for at least {n} years", f"have resided in the state for not less than {n} years"],
                    noun=[f"persons residing in the state for {n} years or more"], item=[f"Residence in the state for at least {n} years"]))
    out.append(dict(tree=C("num_daughters", "<=", 2), vp=["have not more than two daughters", "have a maximum of two daughters"],
                    noun=["families with up to two daughters"], item=["Not more than two daughters"]))
    return out


SUBJECTIVE = ["be of good moral character", "be genuinely in need of financial assistance", "be economically weak and deserving",
              "have no other means of livelihood", "be recommended by the Gram Sabha", "be selected by the District Level Committee on merit",
              "be found deserving by the selection committee", "have shown outstanding performance in the field",
              "have made a significant contribution to the community", "maintain good conduct throughout the course",
              "be in distress and require immediate support", "be dependent on the deceased for livelihood"]
REVIEW_SENT = ["The annual income of the family should be within the limit prescribed by the State Government.",
               "The applicant must satisfy the age criteria notified by the department from time to time.",
               "The income ceiling will be as per the norms fixed by the Government.",
               "Eligible categories of beneficiaries will be notified separately.",
               "Other conditions as specified in the guidelines shall apply.",
               "The applicant should belong to an eligible category as decided by the competent authority.",
               "The applicant must possess the minimum qualification prescribed for the purpose.",
               "The age limit shall be as per the rules in force.",
               "Applicants must fulfil the conditions laid down by the Board.",
               "The land holding should not exceed the limit prescribed under the State Act."]
NONE_SENT = ["The financial assistance will be credited directly to the bank account of the beneficiary.",
             "Applications are to be submitted online through the official portal.",
             "The scheme is implemented by the Department of Social Welfare.",
             "Selected beneficiaries will receive a sanction letter.",
             "The last date for submission of applications will be notified.",
             "Preference will be given to the most deserving applicants.",
             "Preference shall be given to women applicants.",
             "The amount of assistance is Rs. 10,000 per year.",
             "The applicant may contact the District Welfare Officer for details.",
             "Incomplete applications will be rejected."]
SUBJ_S = ["The applicant", "The candidate", "The beneficiary", "An applicant", "The applicant"]
SUBJ_P = ["Applicants", "Candidates", "Beneficiaries"]
MOD_ANY = ["must", "should", "shall", "must", "should"]
MOD_S = ["is required to", "needs to", "has to"]
MOD_P = ["are required to", "need to", "have to"]
PRON = ["he/she", "he or she", "the applicant"]
MARKERS = ["(a)", "(b)", "(c)", "(i)", "(ii)", "1.", "2.", "3.", "•", "-", "a)", "b)", "i)"]
_THIRD = [("not be ", "is not "), ("be ", "is "), ("not have ", "does not have "), ("have ", "has "), ("not ", "does not ")]
_VERB3 = {"own": "owns", "reside": "resides", "live": "lives", "belong": "belongs", "hold": "holds", "fall": "falls",
          "earn": "earns", "possess": "possesses", "work": "works", "apply": "applies", "pay": "pays", "maintain": "maintains"}


def third(vp: str) -> str:
    for a, b in _THIRD:
        if vp.startswith(a):
            return b + vp[len(a):]
    w, _, rest = vp.partition(" ")
    return f"{_VERB3.get(w, w + 's')} {rest}".strip()


def neg_vp(vp: str) -> str:
    return vp[4:] if vp.startswith("not ") else "not " + vp


def subj_mod(ctx):
    r = ctx.rng
    if r.random() < 0.7:
        return r.choice(SUBJ_S), ctx.pick(MOD_ANY + MOD_S)
    return r.choice(SUBJ_P), ctx.pick(MOD_ANY + MOD_P)


def cap(s):
    return s[:1].upper() + s[1:]


# --------------------------------------------------------------------------- unit builders
def build_unit(ctx, bank, kind=None):
    """One unit (text, section, context, tree). `kind` forces a structure."""
    r = ctx.rng
    kinds = ["single", "single", "neg", "and2", "and3", "or2", "a_and_b_or_c", "ab_or_cd", "or_or", "a_or_bc",
             "unless", "doesnt_apply", "if_then", "applicable_only", "excl_sentence", "only", "relax", "subj", "subj_mix",
             "review", "none", "household_tax"]
    kind = kind or r.choice(kinds)
    pick = lambda: r.choice(bank)                     # noqa: E731
    vp = lambda c: ctx.pick(c["vp"])                  # noqa: E731
    noun = lambda c: ctx.pick(c["noun"])              # noqa: E731
    S, M = subj_mod(ctx)
    sec = "eligibility"
    if kind == "single":
        c = pick()
        return f"{S} {M} {vp(c)}.", sec, "", c["tree"]
    if kind == "neg":                                  # negative requirement
        c = r.choice([b for b in bank if b["tree"][0] == "cond" and CATALOGUE[b["tree"][1]]["type"] == "bool"])
        return f"{S} {M} {neg_vp(vp(c))}.", sec, "", negate(c["tree"])
    if kind in ("and2", "and3"):
        cs = r.sample(bank, 2 if kind == "and2" else 3)
        v = [vp(c) for c in cs]
        conj = ctx.pick([" and ", " as well as ", " and also "])
        text = f"{S} {M} {v[0]}{conj}{v[1]}." if kind == "and2" else f"{S} {M} {v[0]}, {v[1]} and {v[2]}."
        return text, sec, "", ALL(*[c["tree"] for c in cs])
    if kind == "or2":
        a, b = r.sample(bank, 2)
        t = ctx.pick(["{S} {M} either {a} or {b}.", "{S} {M} {a} or {b}.", "{S} {M} {a}, or alternatively {b}."])
        return t.format(S=S, M=M, a=vp(a), b=vp(b)), sec, "", ANY(a["tree"], b["tree"])
    if kind == "a_and_b_or_c":
        a, b, c = r.sample(bank, 3)
        t = ctx.pick(["{S} {M} {a} and either {b} or {c}.", "{S} {M} {a}; in addition, {p} {M} either {b} or {c}.",
                      "{S} {M} {a}, and {M} also {b} or {c}."])
        return t.format(S=S, M=M, a=vp(a), b=vp(b), c=vp(c), p=r.choice(PRON)), sec, "", ALL(a["tree"], ANY(b["tree"], c["tree"]))
    if kind == "or_or":
        a, b, c, d = r.sample(bank, 4)
        t = ctx.pick(["{S} {M} either {a} or {b}, and either {c} or {d}.",
                      "{S} {M} {a} or {b}. Further, {p} {M} {c} or {d}."])
        return t.format(S=S, M=M, a=vp(a), b=vp(b), c=vp(c), d=vp(d), p=r.choice(PRON)), sec, "", \
            ALL(ANY(a["tree"], b["tree"]), ANY(c["tree"], d["tree"]))
    if kind == "ab_or_cd":
        a, b, c, d = r.sample(bank, 4)
        t = ctx.pick(["An applicant is eligible if {p} {a} and {b}, or if {p} {c} and {d}.",
                      "Eligibility: either the applicant {a} and {b}, or the applicant {c} and {d}."])
        return t.format(p=r.choice(PRON), a=third(vp(a)), b=third(vp(b)), c=third(vp(c)), d=third(vp(d))), sec, "", \
            ANY(ALL(a["tree"], b["tree"]), ALL(c["tree"], d["tree"]))
    if kind == "a_or_bc":
        a, b, c = r.sample(bank, 3)
        t = ctx.pick(["An applicant is eligible if {p} {a}, or alternatively if {p} {b} and {c}.",
                      "The scheme is open to an applicant who {a}, or who {b} and {c}."])
        return t.format(p=r.choice(PRON), a=third(vp(a)), b=third(vp(b)), c=third(vp(c))), sec, "", \
            ANY(a["tree"], ALL(b["tree"], c["tree"]))
    if kind == "unless":
        a, c = r.sample(bank, 2)
        t = ctx.pick(["{S} {M} {a}, unless {p} {c}.", "{S} {M} {a}, except where {p} {c}.", "Unless {p} {c}, {s} {M} {a}."])
        return t.format(S=S, s=S[0].lower() + S[1:], M=M, a=vp(a), c=third(vp(c)), p=r.choice(PRON)), sec, "", ANY(a["tree"], c["tree"])
    if kind == "doesnt_apply":
        a, c = r.sample(bank, 2)
        t = ctx.pick(["{S} {M} {a}. This condition does not apply to {n}.", "{S} {M} {a}; however, {n} are exempted from this condition.",
                      "{S} {M} {a} ({n} are exempt)."])
        return t.format(S=S, M=M, a=vp(a), n=noun(c)), sec, "", ANY(a["tree"], c["tree"])
    if kind == "if_then":
        a, b = r.sample(bank, 2)
        t = ctx.pick(["If the applicant {a}, {p} {M} {b}.", "Where the applicant {a}, {p} {M} also {b}.",
                      "In case the applicant {a}, {p} {M} {b}."])
        return t.format(a=third(vp(a)), b=vp(b), p=r.choice(PRON), M=r.choice(MOD_ANY)), sec, "", ("if", a["tree"], b["tree"])
    if kind == "applicable_only":
        a, b = r.sample([x for x in bank if x["tree"][0] == "cond"], 2)
        t = ctx.pick(["In the case of {n}, the applicant {M} {b}.", "{S} {M} {b} (applicable only to {n}).",
                      "For {n}, it is necessary to {b}."])
        return t.format(n=noun(a), b=vp(b), S=S, M=M), sec, "", ("if", a["tree"], b["tree"])
    if kind == "excl_sentence":
        c = pick()
        t = ctx.pick(["{N} are not eligible.", "{N} shall not be eligible under this scheme.", "The scheme is not applicable to {n}.",
                      "{N} cannot apply under this scheme.", "{N} are excluded from this scheme."])
        n = noun(c)
        return t.format(N=cap(n), n=n), sec, "", negate(c["tree"])
    if kind == "only":
        c = pick()
        t = ctx.pick(["Only {n} are eligible.", "This scheme is meant only for {n}.", "The scheme is open to {n} only.",
                      "Only {n} can apply."])
        return t.format(n=noun(c)), sec, "", c["tree"]
    if kind == "relax":
        a = r.choice([18, 21, 25])
        b = a + r.choice([10, 14, 17, 20])
        k = r.choice([3, 5, 10])
        g = r.choice([x for x in bank if x["tree"][0] == "cond" and x["tree"][1] in
                      ("social_category", "is_disabled", "gender", "is_ex_serviceman_or_dependent")] or bank)
        t = ctx.pick(["{S} {M} be between {a} and {b} years of age. The upper age limit is relaxed by {k} years for {n}.",
                      "Age limit: {a} to {b} years ({b2} years for {n}).",
                      "{S} {M} be {a} to {b} years old; for {n} the maximum age is {b2} years."])
        base = ALL(C("age", ">=", a), C("age", "<=", b))
        relaxed = ALL(g["tree"], C("age", ">=", a), C("age", "<=", b + k))
        return t.format(S=S, M=M, a=a, b=b, k=k, b2=b + k, n=noun(g)), sec, "", ANY(base, relaxed)
    if kind == "subj":
        return f"{S} {M} {ctx.pick(SUBJECTIVE)}.", sec, "", ("special", "COND")
    if kind == "subj_mix":
        c = pick()
        return f"{S} {M} {vp(c)} and {ctx.pick(SUBJECTIVE)}.", sec, "", ALL(c["tree"], ("special", "COND"))
    if kind == "review":
        return ctx.pick(REVIEW_SENT), sec, "", ("special", "REVIEW")
    if kind == "none":
        return ctx.pick(NONE_SENT), r.choice(["benefits", "application_process", "description"]), "", ("special", "NONE")
    if kind == "household_tax":
        t = ctx.pick(["No member of the household, including the applicant, {M} pay income tax.",
                      "Neither the applicant nor any member of his/her family {M} be an income tax payer."])
        return t.format(M=r.choice(["should", "must", "shall"])), sec, "", \
            ALL(C("is_income_tax_payer", "=", False), C("family_member_income_tax_payer", "=", False))
    raise ValueError(kind)


def build_list(ctx, bank):
    """A list: intro unit + 2-4 item units. Returns [(text, section, context, tree)], group tree."""
    r = ctx.rng
    k = r.randint(2, 4)
    cs = r.sample(bank, k)
    mk = r.choice([["(a)", "(b)", "(c)", "(d)"], ["1.", "2.", "3.", "4."], ["(i)", "(ii)", "(iii)", "(iv)"], ["•"] * 4])
    mode = r.choice(["any", "all", "excl", "excl_section"])
    units = []
    if mode == "any":
        intro = ctx.pick(["The applicant must satisfy any one of the following conditions:", "Any of the following persons are eligible:",
                          "The applicant should fall under at least one of the following categories:"])
        units.append((intro, "eligibility", "", ("special", "GROUP_ANY")))
        trees = [c["tree"] for c in cs]
        group = ANY(*trees)
    elif mode == "all":
        intro = ctx.pick(["The applicant must fulfil all of the following conditions:", "The following conditions must be satisfied:"])
        units.append((intro, "eligibility", "", ("special", "GROUP_ALL")))
        trees = [c["tree"] for c in cs]
        group = ALL(*trees)
    else:
        intro = ctx.pick(["The following persons are not eligible:", "The following categories are excluded:",
                          "Applicants falling under any of the following are ineligible:"])
        sec = "exclusions" if mode == "excl_section" else "eligibility"
        units.append((intro, sec, "", ("special", "GROUP_ALL")))
        trees = [negate(c["tree"]) for c in cs]
        group = ALL(*trees)
    sec = units[0][1]
    for i, c in enumerate(cs):
        form = ctx.pick(c["item"] + c["noun"]) if mode != "all" else ctx.pick(c["item"])
        units.append((f"{mk[i]} {cap(form)}", sec, intro, trees[i]))
    return units, group


def build_exclusion_bare(ctx, bank):
    c = ctx.rng.choice(bank)
    t = ctx.pick(["{N}", "{N}.", "{N} are not eligible.", "{N} are not covered under the scheme."])
    return t.format(N=cap(ctx.pick(c["noun"]))), "exclusions", "", negate(c["tree"])


# --------------------------------------------------------------------------- round-2 families
# Added after error analysis of round 1 on the TRAINING split of real schemes (not the benchmarks):
# real units start with list markers / headings and carry formatting noise; many objective conditions are not
# in the catalogue (-> verbatim COND); conditions about other people (-> COND); benefit statements that look
# like conditions (-> NONE); monthly income limits (-> verbatim COND, no arithmetic).
UNCATALOGUED = ["have at least {n} years of experience in the same activity", "hold a valid training certificate relevant to the trade",
                "have availed a term loan of at least Rs. {n} lakh from a bank", "have at least {n}00 mulberry plants for silkworm rearing",
                "be registered under the Shops and Establishments Act", "own a shop or business premises in the district",
                "have completed the prescribed skill training", "possess a valid driving licence for a commercial vehicle",
                "be enrolled in a course of at least {n} years duration", "have a minimum of {n} milch animals",
                "have purchased the equipment from an authorised dealer", "apply within {n} months of the date of marriage",
                "be a member of a registered cooperative society", "have a valid fishing licence"]
OTHER_PERSON = ["The applicant's father must be a {x}.", "The deceased should have been between {a} and {b} years of age.",
                "The student's parents should be residents of {s}.", "The applicant's husband must have died in an accident.",
                "The child's mother should be below {a} years of age.", "The spouse of the applicant must not be a government employee."]
BENEFIT_LIKE = ["{N} are eligible for {p}% assistance of the unit cost.", "{N} will get an additional subsidy of {p}%.",
                "For {n}, the subsidy amount is Rs. {m}.", "{N} are entitled to a higher rate of assistance."]
MONTHLY = ["the income of the applicant should not exceed Rs. {m} per month", "the monthly family income should be below ₹{m}"]
HEADINGS = {"age": ["Age:", "Age -", "Age Limit:"], "annual_family_income": ["Income:", "Income Criteria -", "Annual Income:"],
            "state": ["Residence -", "Domicile:", "Residency:"], "social_category": ["Category:", "Caste -"]}
PREFIXES = ["1. ", "2. ", "- ", "• ", "(i) ", "a) ", "3. ", ""]


def noisy(text, rng):
    """Formatting noise seen in real units: markdown emphasis, HTML-entity remnants, trailing '/-'."""
    r = rng.random()
    if r < 0.08:
        text = f"**{text}**"
    elif r < 0.14:
        text = text.replace("'", "&39;")
    elif r < 0.18:
        text = text.replace(".", "") + " "
    return text


def build_unit_v2(ctx, bank):
    r = ctx.rng
    S, M = subj_mod(ctx)
    k = r.choice(["uncat", "uncat_mix", "other", "benefit", "monthly", "heading", "prefixed", "prefixed", "prefixed"])
    if k == "uncat":
        t = ctx.pick(UNCATALOGUED).format(n=r.randint(1, 5))
        return f"{S} {M} {t}.", "eligibility", "", ("special", "COND")
    if k == "uncat_mix":
        c = r.choice(bank)
        t = ctx.pick(UNCATALOGUED).format(n=r.randint(1, 5))
        return f"{S} {M} {ctx.pick(c['vp'])} and {t}.", "eligibility", "", ALL(c["tree"], ("special", "COND"))
    if k == "other":
        sv, sl = r.choice(STATES)
        a = r.choice([18, 21, 25, 30])
        t = ctx.pick(OTHER_PERSON).format(x=r.choice(["farmer", "construction worker", "weaver"]), a=a, b=a + 30, s=sl)
        return t, "eligibility", "", ("special", "COND")
    if k == "benefit":
        c = r.choice(bank)
        n = ctx.pick(c["noun"])
        t = ctx.pick(BENEFIT_LIKE).format(N=cap(n), n=n, p=r.choice([10, 15, 25, 40, 50]), m=indian(r.choice([5000, 10000, 25000])))
        return t, r.choice(["benefits", "eligibility"]), "", ("special", "NONE")
    if k == "monthly":
        t = ctx.pick(MONTHLY).format(m=indian(r.choice([5000, 8000, 10000, 15000, 20000])))
        return f"{cap(t)}.", "eligibility", "", ("special", "COND")
    if k == "heading":
        c = r.choice([b for b in bank if b["tree"][0] == "cond" and b["tree"][1] in HEADINGS] or bank)
        h = ctx.pick(HEADINGS.get(c["tree"][1], ["Eligibility:"]))
        return f"{h} {cap(ctx.pick(c['vp'])) if r.random() < .5 else ctx.pick(c['item'])}", "eligibility", "", c["tree"]
    text, sec, cx, tree = build_unit(ctx, bank)
    return text, sec, cx, tree


def unit_examples_v2(n, seed, mode):
    """Round-2 examples: new families + prefix/noise augmentation of ordinary units."""
    rng = random.Random(seed)
    out = []
    while len(out) < n:
        ctx = Ctx(rng, mode)
        bank = concepts(rng, wide=rng.random() < 0.5)
        try:
            text, sec, cx, tree = build_unit_v2(ctx, bank)
        except Skip:
            continue
        if not cx:
            text = rng.choice(PREFIXES) + noisy(text, rng)
        out.append({"input": model_input(text, sec, cx), "target": fmt(tree), "ood": ctx.used_heldout})
    return out


def model_input(text, section, context=""):
    return f"[{section}] {context} || {text}" if context else f"[{section}] {text}"


# --------------------------------------------------------------------------- datasets
def unit_examples(n, seed, mode, real_none=()):
    rng = random.Random(seed)
    out = []
    while len(out) < n:
        ctx = Ctx(rng, mode)
        bank = concepts(rng)
        roll = rng.random()
        try:
            if roll < 0.10:
                units, _ = build_list(ctx, bank)
            elif roll < 0.17:
                units = [build_exclusion_bare(ctx, bank)]
            elif roll < 0.22 and real_none:
                u = rng.choice(real_none)
                units = [(u["text"], u["section"], "", ("special", "NONE"))]
            else:
                units = [build_unit(ctx, bank)]
        except Skip:
            continue
        for text, sec, cx, tree in units:
            out.append({"input": model_input(text, sec, cx), "target": fmt(tree), "ood": ctx.used_heldout})
    return out[:n]


def doc_examples(n, seed, mode, real_none=()):
    """Whole synthetic schemes (5-25 units) with the gold document tree, for end-to-end tests."""
    rng = random.Random(seed)
    docs = []
    i = -1
    while len(docs) < n:
        i += 1
        try:
            docs.append(_doc(rng, mode, i, real_none))
        except Skip:
            continue
    return docs


def _doc(rng, mode, i, real_none):
    if True:
        ctx = Ctx(rng, mode)
        bank = concepts(rng)
        units, trees = [], []
        if real_none:
            u = rng.choice(real_none)
            units.append({"text": u["text"], "section": "description"})
        for _ in range(rng.randint(3, 12 if i % 4 else 22)):        # every 4th doc is long
            if rng.random() < 0.15:
                lst, group = build_list(ctx, bank)
                units += [{"text": t, "section": s} for t, s, _, _ in lst]
                trees.append(group)
                continue
            t, s, _, tree = build_unit(ctx, bank, kind=rng.choice(
                ["single", "neg", "and2", "or2", "a_and_b_or_c", "unless", "if_then", "excl_sentence", "relax", "subj", "none",
                 "household_tax", "doesnt_apply", "only"]))
            units.append({"text": t, "section": s})
            if tree != ("special", "NONE"):
                trees.append(tree)
        for _ in range(rng.randint(0, 3)):
            t, s, _, tree = build_exclusion_bare(ctx, bank)
            units.append({"text": t, "section": s})
            trees.append(tree)
        for j, u in enumerate(units):
            u["id"] = f"S{j + 1}"
        gold = ALL(*trees) if trees else ("special", "NONE")
        return {"doc_id": f"{mode}-{i}", "units": units, "gold": fmt(gold), "ood": ctx.used_heldout,
                "long": len(units) >= 15}


_CUE = re.compile(r"\b(must|should|shall|eligib|only|not|age|income|years|resident|belong|category|caste|minimum|maximum|"
                  r"below|above|exceed|criteria|condition|applicable)\b", re.IGNORECASE)


def real_none_units():
    """Real scheme sentences that state no condition: benefit/procedure units without any condition cue."""
    out = []
    with open(os.path.join(DATA, "schemes_train.jsonl"), encoding="utf-8") as fh:
        for line in fh:
            for u in json.loads(line)["units"]:
                if u["section"] in ("benefits", "application_process") and 25 < len(u["text"]) < 300 and not _CUE.search(u["text"]):
                    out.append({"text": u["text"], "section": u["section"]})
    return out


def write(name, rows):
    with open(os.path.join(DATA, name), "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")


def write_v2():
    """Round 2: v1 training data + 60k new-family/augmented examples. Round-1 test sets stay frozen; the new
    families get their own held-out test (patterns unseen in the round-2 training data)."""
    v1 = [json.loads(x) for x in open(os.path.join(DATA, "synth_train.jsonl"), encoding="utf-8")]
    extra = unit_examples_v2(60000, 21, "train")
    train = v1 + extra
    random.Random(22).shuffle(train)
    write("synth_train_v2.jsonl", train)
    seen = {pattern(x["input"]) for x in train}
    test = [x for x in unit_examples_v2(20000, 23, "ood") if x["ood"] and pattern(x["input"]) not in seen][:1500]
    write("synth_test_v2_ood.jsonl", test)
    old_ood = [json.loads(x) for x in open(os.path.join(DATA, "synth_test_ood.jsonl"), encoding="utf-8")]
    leaked = sum(pattern(x["input"]) in seen for x in old_ood)
    print(f"round-2 train {len(train)} ({len(extra)} new) | new-family held-out test {len(test)} | "
          f"round-1 unseen-wording test sentences now seen in training: {leaked}")


if __name__ == "__main__":
    import sys as _sys
    if "--v2" in _sys.argv:
        write_v2()
        raise SystemExit
    none_pool = real_none_units()
    rng = random.Random(7)
    rng.shuffle(none_pool)
    tr_none, te_none = none_pool[: int(len(none_pool) * 0.9)], none_pool[int(len(none_pool) * 0.9):]
    train = unit_examples(160000, 1, "train", tr_none)
    write("synth_train.jsonl", train)
    seen = {pattern(x["input"]) for x in train}
    write("synth_val.jsonl", unit_examples(3000, 2, "train", tr_none))
    write("synth_test_iid.jsonl", unit_examples(3000, 3, "train", te_none))
    # unseen wording: keep only sentences whose phrasing pattern never occurs in training
    ood = [x for x in unit_examples(15000, 4, "ood", te_none) if x["ood"] and pattern(x["input"]) not in seen][:3000]
    write("synth_test_ood.jsonl", ood)
    write("docs_test_iid.jsonl", doc_examples(300, 5, "train", te_none))
    docs = []
    for d in doc_examples(900, 6, "ood", te_none):
        d["ood_units"] = sum(pattern(model_input(u["text"], u["section"])) not in seen for u in d["units"])
        if d["ood_units"]:
            docs.append(d)
    write("docs_test_ood.jsonl", docs[:300])
    print(f"real no-condition sentences: {len(none_pool)} | wrote train 160000, val 3000, test_iid 3000, test_ood {len(ood)}, docs 300+300")
