# Ending the panels at the belt edges

**Keep the direct rim drawing as a comparison.** The [interactive close-up](http://127.0.0.1:8765/#rims) shows why the idea is useful. Ending all six panels at the belt edges eliminated detected panel-to-belt crossings. The shorter panels showed larger relative edge changes than the earlier respaced model. One new waist-to-body flag also appeared at the original resolution. We kept the original main viewer for comparison.

## What changed

The [earlier drawing](band-joins.md) placed panel ends within the belt's height. In the [new drawing](../desk/waist-rims.js) the four upper panels end at the top rim and the two hip panels at the bottom rim. Each of the 30 end points coincides with a rim vertex. We retain the old angular grid outside the panel arcs, replace the covered intervals with the panel columns and apply the same torso contour operation. The hip panels follow any displacement of the lower rim. Chest and thigh ends stay fixed relative to the original drawing.

- **Taper** spreads the positional correction along each existing panel column, falling linearly to zero at its far end.
- **Direct** starts the upper columns on straight lines between their new endpoints before the contour operation. It keeps the tapered hip correction.
- **Respaced rim** moves the upper interior points of the tapered drawing along their column paths to match the standing proportions.

Each drawing has its own standing reference lengths and standing equipment reference. The carried equipment uses the same Turn only rule throughout. The [replay](../scripts/waist_rims.js) checks the two old controls by build and clip. All three variants matched their rims, cleared panel-to-belt crossings and added no detected harness or equipment issue on the 13 standing builds or 208 grouped drawings. That qualified them for the [recording check](rig-replay.md).

## What failed on the recordings

| Drawing | Upper panels cross belt | Hip panels cross belt | Other harness flags | Equipment overlaps | Worst edge change |
|---|---:|---:|---:|---:|---:|
| Original | 8,606 | 8,606 | 591 | 0 | 100.54% |
| Shared middle row | 2,760 | 8,606 | 591 | 0 | 100.54% |
| Taper | 0 | 0 | 588 | 12 | 126.99% |
| Direct | 0 | 0 | 588 | 0 | 72.55% |
| Respaced rim | 0 | 0 | 588 | 0 | 75.20% |

The last column gives the largest absolute percentage change of any panel grid edge or diagonal from standing. The other counts are per drawing and may overlap. Other harness flags include intersections with the body, folds, panel pairs, opposite thigh bands and degenerate triangles. The [results](../project/waist-rims.json) preserve affected names. Each rim drawing cleared four previously flagged drawings and added one. Ten of the taper equipment overlaps occurred on the larger-longer build and two on the heavy build. The other two options avoided these overlaps in the samples.

## Compare like with like

Against the [respaced original](panel-motion.md), the maximum relative edge change **increased in every paired drawing** for each rim variant. Direct had the lowest pooled worst and 95th percentile of the three, but its 95th percentile was 50.04% versus 40.96% for the respaced original. Its worst was 72.55% versus 57.51%. The worst direct case was on the left back of the larger-shorter build in a pose grouped with right knee up. Its edge grew from 9.45 to 16.31 drawing units. The maximum can move between edges and the standing lengths differ between designs. The [paired results](../project/rim-edges.json) compare each drawing’s maximum, without interpreting it as material strain.

## Does the new waist flag persist?

The 28-point comparison added a right forearm crossing and cleared a left thigh crossing. Both occurred on the broad-hip build in the second clip. At 56, 112 and 224 matched points both drawings showed the forearm crossing and both missed the thigh. On these two samples, changing the belt grid alone while keeping the body at 28 points also removed the disagreement. The added flag depends on how the belt is drawn.

| Starting ring count | Original waist crosses body | Direct waist crosses body | Added | Cleared | Direct panels cross waist |
|---|---:|---:|---:|---:|---:|
| 28 | 105 | 105 | 1 | 1 | 0 |
| 56 | 105 | 102 | 0 | 3 | 0 |
| 112 | 106 | 102 | 0 | 4 | 0 |

All three rows cover all 8,606 drawings. The count is the starting angular resolution, before the candidate replaces covered arcs with panel columns.

The [mesh check](../project/rim-grid.json) varies the number of points around the body tubes and the original belt rings. The candidate keeps five points along each panel arc and four belt rows. Only the two changes at 28 points were checked with independent body and belt settings through 224. Finer runs recheck waist-to-body and direct panel-to-waist intersections only. They cannot establish convergence of the full model.

Two clips show the same performer. The study uses the same 662 usable samples out of 722 scheduled times on 13 virtual builds. These are correlated drawings. The tests omit motion between samples, thickness, pressure, load, real adjustment and actual fit.

## Repeat

The offline test checks the geometry and connectivity of the rims, repeats the grouped drawings, verifies source hashes and reconciles the aggregate results. The other commands require the local recordings and dependencies documented in the [replay study](rig-replay.md). Use fresh paths. Later comparisons verify their controls against the published summaries.

```text
node --test scripts/test_waist_rims.js
python -B -m scripts.waist_rims --output tmp/waist-rims-repeat.json
python -B -m scripts.rim_edges --output tmp/rim-edges-repeat.json
python -B -m scripts.rim_grid --output tmp/rim-grid-repeat.json
```
