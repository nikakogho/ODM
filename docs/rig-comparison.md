# A full-body model with moving connections

**Keep the extended curve as a test case. It still fails in recorded postures.** The model connects chest to waist on the front and back, and pelvis to thighs on both sides. The waist, trunk, head, arms and legs turn in three dimensions. The dark panels can change shape. The dashboard marks intersecting panels red. These are independent geometric drawings, with no force or material model.

![Standing, right step and raised arms](../concepts/rig-comparison.png)

## First comparison

The [plan](../work/rig-v2/protocol.json) covered the first three rows and an open control. Removing the connections also removes their coverage, so the open control has no score. Each row combines [13 body shapes](rig-profiles.md) with [16 median poses](rig-poses.md). The additional standing checks serve as references. Each percentage is a change in a drawn edge relative to its own standing length. A case contributes its largest change anywhere on the six panels. Counts are cases, and a single case can have multiple problems.

| Design | Typical peak growth | Worst growth | Worst shortening | Through body | Through itself | Through another panel |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Blended | 32.08% | 67.06% | 48.94% | 117 | 0 | 0 |
| Continuous | 43.14% | 81.60% | 28.24% | 156 | 0 | 0 |
| Split | 38.96% | 75.47% | 28.21% | 150 | 0 | 208 |
| Contoured | 43.14% | 81.60% | 28.24% | 44 | 10 | 0 |
| Moving ends | 43.14% | 81.60% | 35.07% | 0 | 22 | 0 |
| Waist curve | 19.93% | 39.29% | 40.40% | 32 | 0 | 0 |
| Extended curve | 19.95% | 52.01% | 40.40% | 0 | 0 | 0 |

Neither planned replacement met the rule. In the eight groups shared across clips, the worst growth for blended, continuous and split was respectively 73.39%, 87.86% and 81.43% on 01_02 and 57.64%, 71.95% and 66.34% on 01_04. The split halves also separated by up to 29.01% of their original combined row width. This distance between matching points includes sliding and does not measure uncovered area.

## What changed after seeing the failures

1. All 156 continuous panel/body crossings involved the upper panels. Moving inner rows outward to follow the trunk reduced those crossings but introduced folds. Moving even the lower ends eliminated the remaining crossings in the pooled poses at the cost of shifting ends in 58 drawings and creating 22 folds.
2. We moved the reference ends to the drawn chest and waist bands and spaced the upper rows along a curve. This changed neutral coverage, so comparisons with the first three designs are exploratory. The back still cut through the corner at the bottom of the trunk.
3. Extending the trunk outline below that corner for the curve calculation cleared all pooled poses. **Four of 104 cases still crossed the body in the first clip's separate medians.** None did in the other clip. The extended curve also increased peak growth from 45.09% to 64.64% and from 33.08% to 38.67% on those sets. Both clips informed development.

The [sampled frames](rig-replay.md) reveal failures that the pooled poses hide. On the middle build, 11 of 662 frames showed an extended panel crossing the body and four had a left hip panel crossing itself. The worst growth reached 77.78%. The [adjustment experiment](rig-adjust.md) separately tested the continuous design. A perfect reset at standing gave mixed results in movement.

## Checks and limits

- At standing every panel layout reproduces its reference. Opposite thigh bands already intersect for four builds. The band count is two in the 208 moving cases. It is separate from panel counts. With 13 builds in standing plus six challenging postures, the number of opposite band crossings changes from 62 to six to zero as the depth/width ratio goes from 1 to 1.2 to 1.3 at constant thigh perimeter. The thighs themselves intersect in 72, zero and zero of those 91 cases.
- Doubling the edge sweeps from 48 to 96 changes the moving-end body crossing count from zero to three in that subset. Doubling body ring resolution from 28 to 56 raises the split count from 68 to 74. Neither change reveals a crossing for the extended curve in those 91 cases. A fixed sweep budget is no assurance of convergence.
- Body profiles use breadth and depth proxies and a common normalized stature. Limb lengths and contours are illustrative. The thigh ellipse preserves circumference, while the waist uses measured breadth and depth. These body surfaces can overlap. The simulated panels are open grids. The test excludes bands and yokes from panel checks. It cannot verify attachment continuity or detect a completely contained surface without an intersection.
- The [mesh audit](../scripts/rig_audit.js) checks triangle intersections, including coplanar areas, omitting isolated touches and adjacent triangles sharing an edge on the same surface. It has no thickness and cannot see motion between poses. Each continuous panel has 9 rows and 5 columns. The split doubles the centre column. Distance sweeps include both diagonals and alternate order. The extended and waist curve variants instead redistribute the upper rows by column path length and reapply the trunk outline. The lower panels still use the continuous rule.
- The model does not resolve fitting, physical protection, the mass of equipment or the [separate balance problem](body-balance.md). The body examples and motion samples come from different sources. The recordings contain one performer with no paired measurements of this design.

Run `node scripts/rig_compare.js` for the [results](../project/rig-comparison.json) and `node scripts/fit_preview.js --rig` for the preview. In the results, each hits row lists profile, pose, and the regions involved in body, self, other-panel and degenerate checks in that order. The reported median is across case maxima.
