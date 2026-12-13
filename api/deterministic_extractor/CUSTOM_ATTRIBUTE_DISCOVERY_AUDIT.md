# Custom Attribute Discovery Audit — v0.5.0

## Conclusion

The 13 proposals are an undercount of the scheme-specific concepts in the source catalogue. The detector is a phrase-rule list, not an open-ended attribute discovery method. A custom concept must first match a programmed phrase; otherwise it becomes an unmapped review row. Several custom keys declared in `attribute_registry.py` are not correctly promoted by `map_condition` unless they already exist in the production attribute registry.

## Why 13 proposals is not sufficient evidence

- The run saw 2,094 existing attributes (110 standard and 1,984 custom) but used only 35 distinct standard attributes and proposed only 13 new keys.
- 771 scheme IDs reference `x_certificate_holding`, a generic bucket for differently named certificates. This is not semantic deduplication: it hides issuer, purpose, validity, legal effect, and document-specific distinction.
- `CUSTOM` declares concepts including professional experience, membership, registered tenant farmer, business registration, land cultivation and land lease. A key not already present in the imported registry is not automatically treated as a custom proposal. `normalize()` only recognizes `x_` keys as pending proposals; many detector patterns return unprefixed names, which become `unmapped_needs_review`.
- `detect_attribute()` is an ordered regex matcher. It returns the first match as primary and may add others. Broad words can win before more specific conditions; e.g. `loan` maps to `prior_similar_scheme_loan` even when the source means a loan default or a current loan requirement.
- `propose_from_condition()` has a small, fixed list of patterns. It does not cover many explicit registration, enterprise, membership, tenure, medical evidence, experience, asset-count, statutory coverage, or credit-history requirements.

## Direct mapping probes (not accuracy percentages)

| Input phrase | v0.5.0 result | Semantic issue |
|---|---|---|
| “Applicant owns agricultural land.” | `owns_agricultural_land` | Appropriate for the literal ownership claim. |
| “Applicant cultivates agricultural land.” | Primary `owns_agricultural_land`; additional `land_cultivation_status` unmapped | Incorrectly asserts ownership from cultivation. |
| “Applicant leases agricultural land.” | `land_lease_status` unmapped; ownership also appears as additional mapping | Lease is not ownership; lease custom key does not become a proposal. |
| “Applicant is registered as a tenant farmer.” | Existing `is_tenant_farmer`; additional cultivation-status unmapped | Registration, tenancy, cultivation are collapsed together. |
| “Applicant completed vocational training.” | `x_completed_vocational_training` pending review | Recognized. |
| “Applicant is currently enrolled in vocational training.” | `x_enrolled_vocational_training` plus `education_level` | The extra broad education mapping is imprecise. |
| “Applicant holds a recognised ITI qualification.” | No attribute | Qualification phrasing misses the ITI certificate-specific rules. |
| “Applicant holds a valid ITI certificate.” | `x_iti_certificate` pending review | Recognized by a narrow certificate phrase. |
| “Applicant is a member of the cooperative.” | `membership_status` unmapped | Declared custom idea fails to become proposal. |
| “Applicant is registered as a member of the cooperative.” | `membership_status` unmapped | Registered membership distinction is not modeled. |
| “Applicant is a business owner / operates a business.” | No attribute | Owner and operator concepts both missed. |
| “Applicant previously applied for a subsidy.” | No attribute | Application history is not the same as benefit receipt. |
| “Applicant previously received a subsidy.” | No safe proposal in the direct probe | Prior benefit history is not consistently discovered. |
| “Applicant has 5 years professional experience.” | `professional_experience_years` unmapped | Declared custom concept does not become proposal. |
| “Applicant holds a disability certificate.” | `is_disabled` plus generic `x_certificate_holding` | Certification evidence is not the same as disability status. |
| “Applicant has a loan default.” | `prior_similar_scheme_loan` unmapped | Wrong concept: default/creditworthiness versus receipt of a prior scheme loan. |

## Concepts visibly missing or conflated in source evidence

The JSON at `PROPOSED_CUSTOM_ATTRIBUTES.json` lists source-backed candidate concepts with example scheme IDs and exact text. Candidates include organization/project-leader role, portal registration, enterprise legal/operating status, land tenure and suitability, irrigation, asset counts, bank/credit default, cooperative membership, experience, statutory coverage, and scheme-specific certificates. These are **audit proposals only**; none is approved or inserted into the production registry.

The current deduplication mostly canonicalizes exact keys emitted by rules. It does not prove two concepts equivalent or distinct in context. Consequently, the 1,694 prevented repeats may represent repeated phrase matches, not 1,694 validated semantic duplicates.

## No changes applied

This is a read-only audit of source, code, and v0.5.0 outputs. No extractor patterns or output artifacts were changed or regenerated.
