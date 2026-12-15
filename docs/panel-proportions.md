# Can separate width and length settings help?

**Yes for 11 of 13 drawings when the setting is chosen upright.** Both upright and moving errors fell on those drawings. The middle drawing tied. On the broad-chest drawing, a tiny upright gain came with a 2.30 percentage point loss in motion. Keep the simpler option and check how the panels meet the rest of the drawing before choosing a layout.

[Compare the settings](http://127.0.0.1:8765/#overview) · [All paired results](../project/panel-proportions.json) · [Original single scale](stance-scale.md)

## Same pose, different proportions

Each row compares the new setting with one scale chosen in the same pose. We used the same 13 drawings and the [three-second replay](entry-panels.md) of the 120 kg model with 30 kg of equipment. The two mass splits change the torso angles. We froze both choices before scoring the movement.

| Gear below | Set in | Worst upright, one → two | Worst moving, one → two | Both improved | Either worse |
| ---: | --- | ---: | ---: | ---: | ---: |
| 7.010 kg | Upright | 11.58% → 5.06% | 27.17% → 18.78% | 11 | 1 |
| 8.041 kg | Upright | 11.58% → 5.06% | 26.72% → 18.23% | 11 | 1 |
| 7.010 kg | Tilted | 20.41% → 15.52% | 21.40% → 18.10% | 7 | 6 |
| 8.041 kg | Tilted | 20.15% → 15.28% | 21.09% → 17.57% | 7 | 6 |

The maxima can come from different drawings. In the first row the short drawing set the old maxima and the broad-hip drawing set the new ones. The last two columns count changes on each drawing separately. We treat differences under one millionth of a percentage point as numerical ties.

With the original split, choosing upright reduced error on the broad-chest drawing by only 0.00010 percentage points upright. Its motion error rose from 14.71% to 17.01%. Choosing tilted instead increased upright error on six drawings. The smaller-thigh drawing also lost 0.003 points in motion with the original split but improved with the other split. The best result in one pose need not transfer to another.

## What changed in the drawing

Each of the four upper panels on the upright middle reference has an axis between the ends of its middle column. The length factor scales distance along this axis. The width factor scales both directions perpendicular to it, including depth. All four panels use the same pair. This extends the [length-only drawing experiment](path-menu.md) to a different set of poses and a continuous choice of factors. It assumes no particular adjustment mechanism.

We used all 560 edges, including diagonals. If a reference edge has fraction *a* of its squared length along the axis, the squared target ratio is *(1 − a) w² + a l²* for width *w* and length *l*. Dividing by the squared observed ratio gives the squared target-to-observed ratio. A [linear program](../scripts/panel_proportions.py) bounds these values between 1 and the smallest possible upper limit, then rescales both factors together to balance the largest positive and negative percentage deviations. Only the chosen pose supplies observations to this calculation.

We [transformed all the reference vertices](../scripts/panel_proportions.js) and recomputed every edge before scoring. Those target ratios agreed with the projection formula to within 0.0000000001. The earlier one-scale scores reproduced for every drawing. Between 0.5 and 0.25 ms integration steps, paired results changed by less than 0.00009 percentage points and no improvement changed sign. Each replay used 121 samples spaced 25 ms apart.

## What remains open

Each panel has consistent internal lengths, but its ends may no longer agree with the waist and upper boundaries. The [endpoint check](panel-ends.md) compares both ends with the original single-scale case. Only the waist is a shared rim in this drawing. A smaller edge error alone cannot establish a connected full-body drawing, adjustment range, fit under load or safety. The transition from upright into the simulated stance is still missing.

## Reproduce

Use the simulation environment, Node and a new destination.

```sh
python -B -m scripts.panel_proportions --output tmp/check-panel-proportions.json
python -B -m unittest scripts.test_panel_proportions
```
