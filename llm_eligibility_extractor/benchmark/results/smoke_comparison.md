# Comparison against the independent gold set: smoke

Legacy = the catalogue's structured conditions (the v0.5.0 extractor is not in the repository).

## eval split (0 schemes)

| Metric | Legacy structured conditions | New LLM extraction |
|---|---|---|
| condition precision | 58.6% (82/140) | – |
| condition recall | 27.2% (82/302) | – |
| condition f1 | 37.1% | 0.0% |
| exclusion recall | 12.5% (5/40) | – |
| exception recall | 14.3% (3/21) | – |
| standard attribute mapping | 78.7% (37/47) | – |
| operator accuracy | 74.4% (61/82) | – |
| value accuracy | 74.5% (35/47) | – |
| negation accuracy | 97.6% (80/82) | – |
| logic tree accuracy | 0.0% (0/30) | – |
| wrongly eligible rate random profiles | 4.5% | – |
| evidence correctness | 100.0% (82/82) | – |
| source coverage | 32.1% (71/221) | – |

## dev split (1 schemes)

| Metric | Legacy structured conditions | New LLM extraction |
|---|---|---|
| condition precision | 50.0% (23/46) | 100.0% (3/3) |
| condition recall | 22.3% (23/103) | 100.0% (3/3) |
| condition f1 | 30.9% | 100.0% |
| exclusion recall | 23.1% (3/13) | – |
| exception recall | 0.0% (0/3) | – |
| standard attribute mapping | 72.2% (13/18) | 66.7% (2/3) |
| operator accuracy | 69.6% (16/23) | 100.0% (3/3) |
| value accuracy | 81.8% (9/11) | 100.0% (1/1) |
| negation accuracy | 95.7% (22/23) | 100.0% (3/3) |
| logic tree accuracy | 0.0% (0/10) | 100.0% (1/1) |
| wrongly eligible rate random profiles | 5.7% | 0.0% |
| evidence correctness | 100.0% (23/23) | 100.0% (3/3) |
| source coverage | 22.9% (24/105) | 75.0% (3/4) |

