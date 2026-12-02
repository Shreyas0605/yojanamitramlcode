# Comparison against the independent gold set: pilot2

Legacy = the catalogue's structured conditions; v0.5 = deterministic_extractor output (read from its zip, unchanged).

## eval split (30 schemes; new extraction covers 30)

| Metric | legacy_structured_conditions | v0_5_deterministic | llm_extraction |
|---|---|---|---|
| condition precision | 58.6% (82/140) | 29.0% (220/759) | 87.9% (175/199) |
| condition recall | 27.2% (82/302) | 72.9% (220/302) | 58.0% (175/302) |
| condition f1 | 37.1% | 41.5% | 69.9% |
| exclusion recall | 12.5% (5/40) | 95.0% (38/40) | 72.5% (29/40) |
| exception recall | 14.3% (3/21) | 42.9% (9/21) | 47.6% (10/21) |
| standard attribute mapping | 78.7% (37/47) | 57.1% (36/63) | 53.7% (29/54) |
| operator accuracy | 74.4% (61/82) | 11.8% (26/220) | 78.9% (138/175) |
| value accuracy | 74.5% (35/47) | 26.1% (23/88) | 47.6% (30/63) |
| negation accuracy | 97.6% (80/82) | 26.8% (59/220) | 98.3% (172/175) |
| logic tree accuracy | 0.0% (0/30) | 16.7% (5/30) | 10.0% (3/30) |
| wrongly eligible rate random profiles | 4.5% | 0.2% | 6.2% |
| evidence correctness | 100.0% (82/82) | 100.0% (220/220) | 98.3% (172/175) |
| source coverage | 32.1% (71/221) | 89.1% (197/221) | 80.1% (177/221) |
| condition vs noncondition accuracy | 86.7% (1443/1664) | 82.7% (1376/1664) | 96.6% (1607/1664) |
| unresolved statement rate | 0.0% (0/1664) | 37.7% (628/1664) | 3.2% (53/1664) |

## dev split (10 schemes; new extraction covers 10)

| Metric | legacy_structured_conditions | v0_5_deterministic | llm_extraction |
|---|---|---|---|
| condition precision | 50.0% (23/46) | 24.0% (74/308) | 86.1% (62/72) |
| condition recall | 22.3% (23/103) | 71.8% (74/103) | 60.2% (62/103) |
| condition f1 | 30.9% | 36.0% | 70.9% |
| exclusion recall | 23.1% (3/13) | 84.6% (11/13) | 76.9% (10/13) |
| exception recall | 0.0% (0/3) | 66.7% (2/3) | 33.3% (1/3) |
| standard attribute mapping | 72.2% (13/18) | 58.3% (14/24) | 66.7% (16/24) |
| operator accuracy | 69.6% (16/23) | 8.1% (6/74) | 72.6% (45/62) |
| value accuracy | 81.8% (9/11) | 28.6% (10/35) | 60.6% (20/33) |
| negation accuracy | 95.7% (22/23) | 20.3% (15/74) | 96.8% (60/62) |
| logic tree accuracy | 0.0% (0/10) | 30.0% (3/10) | 30.0% (3/10) |
| wrongly eligible rate random profiles | 5.7% | 0.0% | 2.8% |
| evidence correctness | 100.0% (23/23) | 100.0% (74/74) | 93.5% (58/62) |
| source coverage | 22.9% (24/105) | 82.9% (87/105) | 61.9% (65/105) |
| condition vs noncondition accuracy | 82.5% (496/601) | 81.9% (492/601) | 92.7% (557/601) |
| unresolved statement rate | 0.0% (0/601) | 41.8% (251/601) | 2.3% (14/601) |

