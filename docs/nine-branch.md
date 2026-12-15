# A lower total hides a worse second climb

**Keep the original and near-wall layouts as comparisons only.** Moving the upper connection closer to the wall reduced blocked arm positions on the first climb but made the second much worse. Even if we picked a different layout for every person, none of the nine choices cleared both recordings on the middle or tall models at any tested mass.

[Dashboard](http://127.0.0.1:8765/#overview) | [Results](../project/nine-branch.json) | [Previous width check](nine-ends.md)

## Same arm positions, two recordings

| Upper connection | First climb | Second climb | Combined |
| --- | ---: | ---: | ---: |
| Original | 237 | 24 | 261 |
| Closest to the wall in this comparison | 57 | 152 | 209 |
| Positions compared | 21,456 | 30,164 | 51,620 |

Counts include either arm hitting any support or line, once per sampled position per model. They pool three shapes at 60, 90 and 120 kg each. Each comparison keeps only samples where the arms clear the wall in every layout. These are repeated positions from one performer, not independent people or estimates of how often a problem would occur. Both recordings have already influenced the analysis.

We held the torso in balance at one quarter vertical line support and transferred arm directions to each shape. The first recording includes both the paired and single observations. The alternative waist estimate is preserved separately to avoid counting the same frames twice. The [previous study](nine-ends.md) reported a different subset of cases and positions. Before restricting to shared samples, the new replay checks the original layout against both earlier comparisons.

## What changed

The [model](../scripts/nine_branch.py) keeps the 1.44 m span and moves the start of each upper link along the lower support on the same side. Zero is the original line origin, one is the outer bend and 1.9 is 90% of the way from the bend to the lower wall point. At 0, 0.25, 0.5, 0.75, 1, 1.25, 1.5, 1.75 and 1.9 the counts were 261, 573, 883, 719, 575, 396, 356, 607 and 209.

The [arm check](../scripts/nine_branch.js) found no line origin, upper connection or upper tip inside an arm in the wall-clear samples. The paths between them still cross arms. We checked both the fixed spring endpoints and their projections onto the wall. On the closest layout, up to a quarter of a straight upper link lies beyond the wall in the compressed spring drawing over 201 static load levels. The projected drawing ends flush. Both conventions still show conflicts even with zero support thickness.

We scaled the frame estimate with total length, counting shared portions once. Within a fixed 30 kg equipment assumption, the largest frame estimate grew from 3.15 to 3.38 kg, leaving as little as 0.31 kg unassigned. Moving that remainder to the rear gave a worst standing heel margin of -0.53 mm for the original and +2.67 mm for the closest layout. These are model sensitivities. Actual equipment mass, fit and loaded motion remain open.

## Next decision

Before searching more shapes, check that the moving model reproduces the balances for these two comparisons. Compare contact forces and moments and look for drift during a virtual hold. Only then compare ascent and return. The fixed poses cannot establish usable movement or authorize human use.

## Reproduce

With the earlier replay dependencies, choose a fresh output path.

```powershell
$env:PYTHONPATH="tmp/pose-study"
python -B -m scripts.nine_branch --output tmp/branch-repeat.json
python -B -m unittest scripts.test_nine_branch
```
