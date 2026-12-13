# Can one height give all three body measurements?

**Keep waist, thigh and back length separate in the virtual comparison.** Even choosing the most frequent combination at each of 443 distinct heights would reproduce all three labels for only **889 of 5,428 records**. This gives height every advantage because it uses the same sample to choose and score the answers.

The [aggregate examples](../project/body-sizes.json) illustrate what varies. Two groups from the middle height and waist bands had the same median stature of 1,729 mm. Their median thigh circumferences were 591 and 675.5 mm. We deliberately contrasted the lower and upper thigh quartiles. These are group medians, and the measurements need not coexist on any one person.

## What grouping costs

Each measurement gets nine equally spaced labels across its observed range. Each record has three targets. The error is the largest absolute difference between a target and its assigned label, in steps. A record counts once. An exact match says only that all three labels agree.

| Rule | Exact | Within one step | Mean error | 95th percentile | Worst |
| --- | ---: | ---: | ---: | ---: | ---: |
| Height label for all three | 142 | 2,065 | 1.97 | 4 | 6 |
| Best common label | 344 | 4,040 | 1.20 | 2 | 3 |
| Waist and thigh linked | 2,251 | 5,381 | 0.59 | 1 | 2 |
| Waist and back linked | 985 | 4,473 | 1.00 | 2 | 3 |
| Thigh and back linked | 945 | 4,376 | 1.03 | 2 | 3 |
| Three independent labels | 5,428 | 5,428 | 0 | 0 | 0 |

The independent rule reproduces every target by construction. It has 729 possible combinations, of which 194 occurred. The paired rules have 81, the common rules nine. Even a more flexible single scale allowing any increasing sequence through the grid could match at most **1,867** records in 25 stops. An unrestricted list of 194 combinations could reproduce the sample too. None of this establishes how many controls are practical.

Waist and thigh sharing comes within one step in all but 47 cases. There is no physical basis for accepting a one-step difference. The comparison also hides variation **inside** labels. For the height rule the widest waist, thigh and back spans within an assigned label were 653, 387 and 177 mm. Sharing waist and thigh reduced those to 313, 167 and 26 mm. Independent labels still left 83, 49 and 26 mm. These are separate maximum spreads in body measurements, unrelated to actual equipment travel.

## Does the result depend on the sample?

Waist and thigh sharing led the paired alternatives on exact matches with five, nine and seventeen labels per axis. The counts changed from 3,541 to 2,251 to 1,230. Equal step counts mean different fractions of the observed range at each resolution.

The shortest 5% reversed the ranking. Waist and back sharing matched 106 of 274, ahead of waist and thigh at 92. In the tallest 5%, those counts were 8 and 116 of 274. Waist and thigh sharing led both mass tails, matching 113 of 279 and 102 of 273. All tails use the original nine-level grid, nearest-rank 5th and 95th percentile boundaries and all ties. The [military sample](fit-study.md) cannot establish wider population coverage.

## Method and limits

The [script](../scripts/body_sizes.py) verifies the two pinned ANSUR II files in memory. It retains paired measurements for the 60–120 kg analysis only. Waist means navel circumference, thigh means right thigh circumference at the gluteal fold, and torso means back waist length as a proxy. [Manufacturer measurement equivalence](fit-coverage.md), reach, physical fit and protection remain unresolved.

The [earlier label convention](adjustment.md) rounds midway values up. Shared labels use the rounded midpoint of the smallest and largest linked targets, minimising the largest error. Free axes keep their own targets. The height rule uses the label for stature on its own scale. The increasing-sequence check adds each grid cell's count to the best of its three predecessors. Any increasing path can be expanded to unit steps without losing matches.

The seven examples start from the 40th–60th stature percentiles. Within that group the examples show the full group, both outer waist quartiles split again by outer back-length quartiles, and the middle 40th–60th waist band split by outer thigh quartiles. Percentiles are recomputed within each parent group. Each example contains at least 58 records. Only aggregate values are saved.

```powershell
python -B -m scripts.body_sizes --output project/body-sizes.json
python -B -m unittest scripts.test_body_sizes scripts.test_adjustment_study scripts.test_fit_coverage
```
