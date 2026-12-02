### eval split

| Metric | pilot2 | pilot3 | pilot4 | pilot5 |
|---|---|---|---|---|
| condition precision | 87.9% (175/199) | 88.3% (181/205) | 77.4% (206/266) | 82.8% (197/238) |
| condition recall | 58.0% (175/302) | 59.9% (181/302) | 68.2% (206/302) | 65.2% (197/302) |
| condition f1 | 69.9% | 71.4% | 72.5% | 73.0% |
| exclusion recall | 72.5% (29/40) | 75.0% (30/40) | 77.5% (31/40) | 70.0% (28/40) |
| exclusion precision | 84.9% (28/33) | 88.2% (30/34) | 80.6% (29/36) | 83.3% (25/30) |
| exception recall | 47.6% (10/21) | 9.5% (2/21) | 47.6% (10/21) | 47.6% (10/21) |
| standard attribute mapping | 53.7% (29/54) | 65.3% (32/49) | 69.6% (39/56) | 66.1% (37/56) |
| custom attribute discovery | 96.7% (117/121) | 97.7% (129/132) | 94.0% (141/150) | 87.9% (124/141) |
| operator accuracy | 78.9% (138/175) | 84.5% (153/181) | 85.0% (175/206) | 82.7% (163/197) |
| value accuracy | 47.6% (30/63) | 64.7% (44/68) | 65.5% (55/84) | 70.7% (58/82) |
| unit accuracy | 84.1% (53/63) | 88.2% (60/68) | 89.3% (75/84) | 90.2% (74/82) |
| negation accuracy | 98.3% (172/175) | 98.3% (178/181) | 99.0% (204/206) | 99.0% (195/197) |
| logic tree accuracy | 10.0% (3/30) | 13.3% (4/30) | 13.3% (4/30) | 13.3% (4/30) |
| logic structure accuracy found conditions only | 53.3% (16/30) | 60.0% (18/30) | 36.7% (11/30) | 53.3% (16/30) |
| wrongly eligible rate random profiles | 6.2% | 9.5% | 1.8% | 2.4% |
| evidence correctness | 98.3% (172/175) | 97.2% (176/181) | 99.0% (204/206) | 98.5% (194/197) |
| source coverage | 80.1% (177/221) | 78.3% (173/221) | 85.1% (188/221) | 82.3% (182/221) |
| condition vs noncondition accuracy | 96.6% (1607/1664) | 96.4% (1604/1664) | 97.0% (1614/1664) | 97.1% (1615/1664) |
| statement label accuracy | 69.9% (1163/1664) | 69.7% (1160/1664) | 71.0% (1181/1664) | 70.7% (1177/1664) |
| unresolved statement rate | 3.2% (53/1664) | 3.2% (54/1664) | 7.1% (118/1664) | 8.1% (134/1664) |

### dev split

| Metric | pilot2 | pilot3 | pilot4 | pilot5 |
|---|---|---|---|---|
| condition precision | 86.1% (62/72) | 81.5% (66/81) | 77.6% (66/85) | 89.0% (73/82) |
| condition recall | 60.2% (62/103) | 64.1% (66/103) | 64.1% (66/103) | 70.9% (73/103) |
| condition f1 | 70.9% | 71.7% | 70.2% | 78.9% |
| exclusion recall | 76.9% (10/13) | 84.6% (11/13) | 84.6% (11/13) | 76.9% (10/13) |
| exclusion precision | 61.1% (11/18) | 63.2% (12/19) | 46.2% (12/26) | 100.0% (11/11) |
| exception recall | 33.3% (1/3) | 33.3% (1/3) | 33.3% (1/3) | 33.3% (1/3) |
| standard attribute mapping | 66.7% (16/24) | 78.3% (18/23) | 75.0% (18/24) | 80.8% (21/26) |
| custom attribute discovery | 97.4% (37/38) | 88.4% (38/43) | 85.7% (36/42) | 91.5% (43/47) |
| operator accuracy | 72.6% (45/62) | 80.3% (53/66) | 78.8% (52/66) | 75.3% (55/73) |
| value accuracy | 60.6% (20/33) | 75.8% (25/33) | 72.7% (24/33) | 74.4% (29/39) |
| unit accuracy | 84.9% (28/33) | 90.9% (30/33) | 93.9% (31/33) | 94.9% (37/39) |
| negation accuracy | 96.8% (60/62) | 100.0% (66/66) | 98.5% (65/66) | 100.0% (73/73) |
| logic tree accuracy | 30.0% (3/10) | 20.0% (2/10) | 30.0% (3/10) | 20.0% (2/10) |
| logic structure accuracy found conditions only | 30.0% (3/10) | 30.0% (3/10) | 30.0% (3/10) | 30.0% (3/10) |
| wrongly eligible rate random profiles | 2.8% | 4.0% | 3.9% | 2.3% |
| evidence correctness | 93.5% (58/62) | 100.0% (66/66) | 100.0% (66/66) | 94.5% (69/73) |
| source coverage | 61.9% (65/105) | 62.9% (66/105) | 64.8% (68/105) | 69.5% (73/105) |
| condition vs noncondition accuracy | 92.7% (557/601) | 92.8% (558/601) | 94.0% (565/601) | 93.5% (562/601) |
| statement label accuracy | 68.0% (409/601) | 68.5% (412/601) | 69.5% (418/601) | 69.0% (415/601) |
| unresolved statement rate | 2.3% (14/601) | 2.3% (14/601) | 15.0% (90/601) | 11.2% (67/601) |

### Run status and measured usage

| Run | Status | Calls / scheme | Input tok / scheme | Output tok / scheme | Model s / scheme | Reviewer: schemes with omissions found / omitted statements / left after gap |
|---|---|---|---|---|---|---|
| pilot2 | {'needs_review': 40, 'completed': 19, 'failed': 1} | 2.0 | 10,649 | 3,231 | 29 | 0 / – / – |
| pilot3 | {'needs_review': 32, 'completed': 7, 'failed': 1} | 2.1 | 11,162 | 3,468 | 29 | 0 / – / – |
| pilot4 | {'needs_review': 35, 'completed': 5} | 3.1 | 16,034 | 4,612 | 52 | 29 / 183 / 127 |
| pilot5 | {'completed': 4, 'needs_review': 36} | 4.1 | 18,935 | 4,198 | 42 | 28 / 177 / 140 |
