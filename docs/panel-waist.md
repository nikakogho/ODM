# What changes when the waist meets the belt?

**Separate width and length still helped 11 of the 13 drawings after we matched the waist.** The middle drawing tied. On the broad-chest drawing the simpler choice still did better in motion. The [endpoint comparison](panel-range.md) kept both choices at 60 and 120 kg.

[Compare drawings on the desk](http://127.0.0.1:8765/#overview) · [Paired results](../project/panel-waist.json) · [Calculation](../scripts/panel_waist.py)

## The upright cost of joining the waist

The table shows the largest percentage difference between a drawn edge and its target length, across 13 synthetic drawings and 560 edges per drawing. Both settings were chosen upright and held fixed. The maxima can come from different drawings.

| Pose | One scale before | One scale joined | Width and length before | Width and length joined |
| --- | ---: | ---: | ---: | ---: |
| Upright | 11.58% | 11.58% | 5.06% | 10.11% |
| Moving with 7.010 kg below the waist | 27.17% | 27.17% | 18.78% | 18.78% |
| Moving with 8.041 kg below the waist | 26.72% | 26.72% | 18.23% | 18.23% |

The broad-hip drawing set the two-setting upright maximum. After the join, an edge across the **upper end** set that maximum. On the broad-chest drawing, the upright errors rounded to 5.32% for both choices, with one scale ahead by less than 0.001 percentage points. In motion with the original split they were 14.71% and 17.01%.

## Why the motion scores stayed the same

We started from the [rigid placement](panel-ends.md). For each of the five columns on each panel we moved every point by the amount needed to match its bottom point to the original waist. This preserves all 160 lengthwise edge lengths exactly in the model. The other 400 edges run across columns or diagonally. Their lengths can change. Matching the waist uses each drawing's geometry and assumes no particular mechanism to achieve it.

In all 104 comparisons of drawing, setting, weight split and time step, a lengthwise edge set the moving maximum both before and after the change. The largest error on the other edges was always more than 1.2 percentage points lower. For example, on the short drawing with one scale and the original split, their peak rose from 19.35% to 20.90% while the overall peak stayed at 27.17%. Another correction that only shifts whole columns cannot reduce the current motion maximum.

## Checks and limits

- We reproduced the [prior scores](panel-proportions.md) before changing any target. Both [three-second replays](entry-panels.md) use the same 120 kg virtual wearer, shorter sole and 30 kg of equipment. The drawing's upright pose and the first simulated stance are separate samples. All 121 moving samples per run are 25 ms apart. Halving the integration step to 0.25 ms changed the joined moving scores by less than 0.0001 percentage points.
- The 104 adjusted upright panels matched all five waist points each. Projected along each original panel's mean normal, all triangles kept positive orientation and nonadjacent boundary segments stayed apart. This checks for folds within individual target panels. It does not check crossings with the body, other panels or equipment.
- The upper row was free to move. Its largest point displacement from the original drawing was 22.14 drawing mm with one scale and 4.75 with two. Chest overlap remains unverified. These scores cannot establish material strain, fit, load transfer or suitability for use.

## Reproduce

Use Node and the simulation environment with a fresh output path.

```sh
python -B -m scripts.panel_waist --output tmp/check-panel-waist.json
python -B -m unittest scripts.test_panel_waist
```
