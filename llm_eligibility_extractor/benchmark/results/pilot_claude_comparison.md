# Comparison against the independent gold set: pilot_claude

Legacy = the catalogue's structured conditions; v0.5 = deterministic_extractor output (read from its zip, unchanged).

## eval split (30 schemes; new extraction covers 30)

| Metric | legacy_structured_conditions | v0_5_deterministic | llm_extraction |
|---|---|---|---|
| condition precision | 58.6% (82/140) | 29.0% (220/759) | 89.5% (272/304) |
| condition recall | 27.2% (82/302) | 72.9% (220/302) | 90.1% (272/302) |
| condition f1 | 37.1% | 41.5% | 89.8% |
| exclusion recall | 12.5% (5/40) | 95.0% (38/40) | 90.0% (36/40) |
| exception recall | 14.3% (3/21) | 42.9% (9/21) | 90.5% (19/21) |
| standard attribute mapping | 78.7% (37/47) | 57.1% (36/63) | 89.6% (69/77) |
| operator accuracy | 74.4% (61/82) | 11.8% (26/220) | 82.7% (225/272) |
| value accuracy | 74.5% (35/47) | 26.1% (23/88) | 81.2% (99/122) |
| negation accuracy | 97.6% (80/82) | 26.8% (59/220) | 98.5% (268/272) |
| logic tree accuracy | 0.0% (0/30) | 16.7% (5/30) | 33.3% (10/30) |
| wrongly eligible rate random profiles | 4.5% | 0.2% | 1.6% |
| evidence correctness | 100.0% (82/82) | 100.0% (220/220) | 100.0% (272/272) |
| source coverage | 32.1% (71/221) | 89.1% (197/221) | 94.6% (209/221) |
| condition vs noncondition accuracy | 86.7% (1443/1664) | 82.7% (1376/1664) | 98.1% (1632/1664) |
| unresolved statement rate | 0.0% (0/1664) | 37.7% (628/1664) | 13.3% (222/1664) |

## dev split (10 schemes; new extraction covers 10)

| Metric | legacy_structured_conditions | v0_5_deterministic | llm_extraction |
|---|---|---|---|
| condition precision | 50.0% (23/46) | 24.0% (74/308) | 91.7% (88/96) |
| condition recall | 22.3% (23/103) | 71.8% (74/103) | 85.4% (88/103) |
| condition f1 | 30.9% | 36.0% | 88.4% |
| exclusion recall | 23.1% (3/13) | 84.6% (11/13) | 69.2% (9/13) |
| exception recall | 0.0% (0/3) | 66.7% (2/3) | 0.0% (0/3) |
| standard attribute mapping | 72.2% (13/18) | 58.3% (14/24) | 89.7% (26/29) |
| operator accuracy | 69.6% (16/23) | 8.1% (6/74) | 85.2% (75/88) |
| value accuracy | 81.8% (9/11) | 28.6% (10/35) | 73.9% (34/46) |
| negation accuracy | 95.7% (22/23) | 20.3% (15/74) | 100.0% (88/88) |
| logic tree accuracy | 0.0% (0/10) | 30.0% (3/10) | 50.0% (5/10) |
| wrongly eligible rate random profiles | 5.7% | 0.0% | 0.3% |
| evidence correctness | 100.0% (23/23) | 100.0% (74/74) | 100.0% (88/88) |
| source coverage | 22.9% (24/105) | 82.9% (87/105) | 81.9% (86/105) |
| condition vs noncondition accuracy | 82.5% (496/601) | 81.9% (492/601) | 95.0% (571/601) |
| unresolved statement rate | 0.0% (0/601) | 41.8% (251/601) | 11.2% (67/601) |

