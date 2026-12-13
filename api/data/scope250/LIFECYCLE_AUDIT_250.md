# Scheme Lifecycle Audit — First 250 Schemes

Eligibility is independent of lifecycle. This audit records active/closed/expired status, effective end dates, application availability and source authority. The catalogue is the baseline authority; documented official checks override only where the source and date are recorded.

## Status counts

| Status | Schemes |
|---|---:|
| active | 240 |
| inactive | 9 |
| closed | 1 |

## Flags (10)

| # | id | Scheme | Flag | Status | Effective end | Authority | Action |
|---:|---:|---|---|---|---|---|---|
| 1 | 1 | Pradhan Mantri Jan Dhan Yojana (PMJDY) | `scheme_not_active` | inactive | — | catalogue | Do not surface as an open application; verify effective dates. |
| 5 | 5 | Pradhan Mantri Mudra Yojana (PMMY) | `scheme_not_active` | inactive | — | catalogue | Do not surface as an open application; verify effective dates. |
| 6 | 6 | Stand Up India Scheme | `scheme_not_active` | closed | 2025-03-31 | https://www.standupmitra.in/Home/SUISchemes | Do not surface as an open application; verify effective dates. |
| 13 | 13 | Swachh Bharat Mission (Gramin) | `scheme_not_active` | inactive | — | catalogue | Do not surface as an open application; verify effective dates. |
| 15 | 15 | Pradhan Mantri Fasal Bima Yojana (PMFBY) | `scheme_not_active` | inactive | — | catalogue | Do not surface as an open application; verify effective dates. |
| 17 | 17 | Soil Health Card Scheme | `scheme_not_active` | inactive | — | catalogue | Do not surface as an open application; verify effective dates. |
| 21 | 21 | Ayushman Bharat Digital Mission | `scheme_not_active` | inactive | — | catalogue | Do not surface as an open application; verify effective dates. |
| 24 | 25 | AMRUT Mission | `scheme_not_active` | inactive | — | catalogue | Do not surface as an open application; verify effective dates. |
| 25 | 26 | PM SVANidhi | `scheme_not_active` | inactive | — | catalogue | Do not surface as an open application; verify effective dates. |
| 26 | 29 | FAME India Scheme | `scheme_not_active` | inactive | — | catalogue | Do not surface as an open application; verify effective dates. |

## Notes

- 'closed' status is set only where an authoritative source with a date is recorded (Stand Up India: 31.03.2025).
- 'active' reflects the catalogue's `is_active` unless overridden; official verification for every scheme is not asserted by this audit.
- Application availability and effective dates are preserved per scheme in `rules_250.json` under `lifecycle`.