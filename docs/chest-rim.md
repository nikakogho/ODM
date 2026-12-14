# Where should the panels meet the chest band?

**Keep the edge-to-edge join as an experiment.** It cleared all panel crossings at the chest in the two sampled climbs. The panels became shorter and their worst local length error rose in every moving drawing we checked. A right step also exposed two additional belt crossings on different models.

[Compare the joins on the dashboard](http://127.0.0.1:8765/#chestjoin). The existing full-body viewer keeps its original geometry. These studies cover zero-thickness surfaces and simplified carried equipment. They cannot establish physical fit, strength or load capacity.

## Separating the join from the mesh

The [previous study](panel-opposition.md) flagged frequent crossings near the overlapping chest band. A panel that ends partway up the band can cross it by construction. Even moving the sample points on a curved surface can change which triangles cross.

We compared the same four upper panels on each drawing, holding the belt, hip panels, body, shoulder curves and motion fixed. Each panel has five columns. The [alternative chest mesh](../desk/chest-rim.js) samples the same band at five matching angles per panel, retaining the existing angular samples elsewhere. We checked that all 20 endpoints meet the lower chest rim and that the waist boundaries still coincide.

- **Overlap** uses the original drawing.
- **Resample** changes only the chest mesh. It keeps the original panel endpoints.
- **Shift** moves the upper ends to the lower rim and distributes that displacement along the existing panel.
- **Direct** draws each column between the two rims. Both new joins follow the trunk contour again before restoring the pinned ends.

## Drawings with a panel crossing the chest band

| Drawing set | Overlap | Resample | Shift | Direct |
| --- | ---: | ---: | ---: | ---: |
| Standing, 5,428 models | 2,105 | 2,192 | 0 | 0 |
| Right step, same models | 3,278 | 2,536 | 1 | 1 |
| Two climbs, 8,606 drawings | 8,073 | 7,835 | 0 | 0 |

We count a drawing once if a crossing extends beyond the final row of triangles on any upper panel. This convention separates local overlaps at a join. It has no physical threshold. Including the final row brings the original totals to 5,428, 5,428 and 8,606 respectively. Both new joins retain the counts in the table. Resampling alone changes the answer in both directions.

The [replay](../project/chest-rim.json) uses the same shoulder estimate and clock as the [previous comparison](panel-opposition.md). Neither new join added a detected crossing with other panels, the belt, body or primary bands, or a fold in that replay. We also checked the carried boxes against the body, primary bands and panels under the earlier [Turn only model](fixed-motion.md) with each version's own standing reference. None crossed in either sample. Intersections elsewhere in the existing harness remain possible.

## Why keep the original drawing for comparison?

The [paired survey](../project/rim-sample.json) exposed problems missed by the example builds. The table reports the worst absolute percentage change from each version's own standing lengths over 560 local measurements per drawing, including diagonals. Shortening the starting geometry changes the denominator. These percentages do not predict material strain.

| Measure | Overlap | Resample | Shift | Direct |
| --- | ---: | ---: | ---: | ---: |
| Worst local error in climbs | 72.55% | 72.55% | 86.36% | 78.55% |
| Worst local error in right step | 111.62% | 111.62% | 165.21% | 165.21% |
| Right-step models with an upper panel crossing the belt | 1 | 1 | 7 | 3 |

Direct had a higher local maximum than overlap in all 8,606 replay drawings and all 5,428 right steps. The [original right-step exception](panel-exception.md) lost its fold with Direct, but both front panels crossed both bands. This same model had the worst local error. Two more models acquired right-front belt crossings. Standing still showed 169 models with both arms intersecting the chest band under every variant.

## Could triangle placement explain those three cases?

The [resolution test](../project/rim-density.json) checked Direct on all 5,428 right steps. It used 8, 16 and 32 intervals along each panel, each with both choices of triangle diagonal. At every setting the same three models crossed the belt, the same one crossed the chest and none had an upper-panel fold. The original grid showed one left-front belt crossing. All five alternatives showed two. The right-front count stayed at three.

We then repeated all six comparisons on those three models only, increasing the starting band resolution from 28 to 56 and 112. Each combination kept its named results. Previously unflagged models were not retested on the finer rings. All tests retained five columns across each panel.

**Next decision.** Check whether the two bands themselves overlap in the difficult step. Compare their local separation and how each front panel leaves the belt before changing any lengths. Keep the full-body constraints and both controls.

## Repeat

Use Node and Python with NumPy and ezc3d, the [survey](rig-profiles.md) and [motion data](rig-replay.md). Start at the repository root with new output paths. Reports retain source digests and aggregate results only.

```text
python -B -m scripts.chest_rim --output tmp/repeat-chest-rim.json
python -B -m scripts.rim_sample --output tmp/repeat-rim-sample.json
python -B -m scripts.rim_density --output tmp/repeat-rim-density.json
node --test scripts/test_chest_rim.js
python -B -m unittest scripts.test_chest_rim
```
