# How should the drawing move with the back?

**Update.** The [equipment size comparison](block-volume.md) found that this pair of blocks holds only 5.71 litres. The archived drive and power estimates occupy about 34.55 litres as rectangular proxies. The overlap counts below apply to the smaller blocks. Larger blocks revealed new conflicts.

**Use Turn only as the default view. Keep Torso for comparison.** Both kept the drawn blocks clear across all 7,910 complete recorded frames on all 13 builds. Turning with the panels reduced their movement relative to the blocks in both clips. When the waist moves independently the advantage can disappear.

![Same right step, following the torso, following both the turn and slide of the panels, and following just the turn](../concepts/fixed-motion.png)

From left to right, **Torso**, **Panels** and **Turn only**. Red marks an equipment overlap. The body, pose and blocks stay the same. These are illustrative equipment volumes. A clear drawing can still leave a gap, and the harness itself can still cross the body.

## What changes when the equipment stays the same size?

The original blocks scaled with height. We now keep each block's dimensions constant using 1,728 divided by stature in millimetres, because the viewer normalizes stature to 640 units. Spacing still follows the body. The [survey comparison](fixed-survey.md) found no change in overall overlap flags in standing or a right step for either original rear motion or the side placement. More varied movement revealed a difference.

| Equipment motion | Body overlaps | Harness overlaps | Either | Median shift | 95th percentile | Maximum |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Waist | 0 | 19 | 19 | 18.06% | 42.46% | 55.07% |
| Torso | 0 | 0 | 0 | 9.54% | 22.16% | 31.06% |
| Panels | 247 | 2,762 | 2,762 | 4.71% | 10.23% | 17.17% |
| Turn only | 0 | 0 | 0 | 7.64% | 19.44% | 26.66% |
| Sides | 4,071 | 8,606 | 8,606 | — | — | — |

Each row covers the [original schedule](rig-replay.md) of 662 complete sampled poses across 13 builds, giving 8,606 drawings. One drawing can contribute to both overlap columns. At the waist, keeping the blocks the same size added five overlaps and removed three compared with the earlier 17. The original torso and side counts were unchanged. The 16 grouped poses found only two waist overlaps in 208 drawings.

## Why the most closely matched movement lost

The [plan](../work/fixed-v1/protocol.json) required a lower 95th percentile shift in each clip than both original rear motions, with zero extra overlaps against the clearer one. The Panels drawing failed on overlaps. We then explored **Turn only**, keeping exactly the same rotation but applying it around the standing trunk origin, without fitting a translation. All comparisons from the first run reproduced exactly. This is a follow-up using the same recordings.

The [solver](../desk/fixed.js) estimates a rigid transformation from four virtual points, one at each end of both back strips. The shift score uses the other seven rows of each strip. It is the root mean square distance from the 70 vertices' standing positions in equipment coordinates divided by block height. The dashboard shows this value for the current pose. Each table summarizes that per-drawing measure. An independent singular value decomposition verified the rotation and movement calculations across the 208 grouped drawings. Points on the same strips are correlated.

The 95th percentile fell from 24.04% to 21.03% on clip 01_02 and from 18.86% to 15.96% on 01_04. On the [94,224 additional drawings](fixed-between.md) between scheduled frames the direction held for every pair. There is still separation. In the scheduled sample the 95th percentile of the larger increase in waist endpoint distance to the nearest block fell from 25.60% to 16.31% of block height. At the chest it rose from zero to 14.71%.

## What if the waist rides up?

We repeated the [video-inspired shifts](carried-motion.md) in the 208 grouped drawings. Each rise is an imposed fraction of the drawn waist band's height. The last column counts cases where Turn only showed **more** relative motion than Torso.

| Imposed shift | Torso overlaps | Turn only overlaps | Torso p95 | Turn only p95 | Turn only worse |
| --- | ---: | ---: | ---: | ---: | ---: |
| None | 0 | 0 | 20.14% | 17.45% | 0 |
| Quarter, pelvis axis | 0 | 0 | 14.77% | 12.27% | 18 |
| Quarter, torso axis | 0 | 0 | 15.07% | 14.80% | 122 |
| Half, pelvis axis | 71 | 65 | 16.28% | 16.40% | 8 |
| Half, torso axis | 0 | 0 | 16.59% | 15.56% | 171 |

The half-band pelvis case produced harness overlaps in both drawings. Along the torso axis the upper tail improved while most individual cases got worse. The clips contain one performer and no simultaneous measurement of harness or gear motion. These comparisons cannot establish physical attachment, fit, comfort or performance under load. The [120 kg contact failure](carried-peak.md) belongs to a separate calculation. No change to this viewer resolves it.

## Where the drawings break down

**The waist crosses the body before any equipment overlap appears in the quarter-band cases.** This is a comparison of discrete imposed shifts. We cannot tell how the waist actually moves from the video. Translating the band after shaping it does not let it deform around the body again.

We checked each of the [5,428 paired survey builds](rig-coverage.md) with both rear equipment motions in the same pose. Each row uses all 5,428 builds. Harness issues include crossings and folds across the whole design. The waist column counts only waist-to-body crossings. The last two columns count drawings with equipment overlaps.

| Drawing | Any harness issue | Waist crosses body | Turn only | Torso |
| --- | ---: | ---: | ---: | ---: |
| Standing | 3,087 | 89 | 0 | 0 |
| Right step | 1,079 | 0 | 0 | 0 |
| Right step, quarter along pelvis | 5,428 | 5,428 | 0 | 0 |
| Right step, quarter along torso | 1,760 | 783 | 0 | 0 |
| Right step, half along pelvis | 5,428 | 5,428 | 2,085 | 1,312 |
| Right step, half along torso | 5,427 | 5,423 | 0 | 0 |

Every equipment overlap in this survey involved the waist and occurred on a drawing already flagged for a harness issue. In the half-band pelvis case Turn only had **more** equipment overlaps than Torso. This reverses the order in the 13-build, 16-pose comparison. Both the builds and the pose mix differ. The [joint counts](../project/fixed-joint.json) preserve the distinction. The [runner](../scripts/fixed_joint.py) verifies the unshifted controls and keeps only aggregate counts.

### Which parts cross?

We traced waist crossings separately in the 208 grouped drawings. With a quarter-band rise along the pelvis, the waist crossed the trunk in 122 cases and the right forearm in one. Along the torso, it crossed the pelvis in one and the right forearm in one. For a half-band rise along the torso, 89 of the 94 waist crossings involved the pelvis, including 13 that also involved the trunk.

Doubling the number of samples around the mannequin and bands from 28 to 56 changed the quarter-band totals from 123 and 2 to 120 and 2. Half-band totals changed from 160 and 94 to 156 and 91. The [surface breakdown](../project/fixed-waist.json) shows how sensitive the exact counts are to the mesh. This supports keeping both axes available while the relative motion remains unknown. The numbers describe a geometric limitation of this model and cannot estimate wearer failure rates.

## Reproduce

Run `python -B -m scripts.fixed_joint` with access to the pinned survey files and `node scripts/fixed_waist.js` to refresh the joint counts and surface breakdown. Offline checks use `python -B -m unittest scripts.test_fixed_joint` and `node --test scripts/test_fixed_waist.js`.

Use the [pinned motion inputs](rig-replay.md). `python -B -m scripts.fixed_motion` regenerates the [scheduled results](../project/fixed-motion.json), checking the original scaled counts. `node scripts/fixed_rise.js` regenerates the [waist comparison](../project/fixed-rise.json). `node scripts/fit_preview.js --fixed` redraws the image. Run `node --test scripts/test_fixed_motion.js` and `python -B -m unittest scripts.test_fixed_motion` for offline checks. The independent solver check uses NumPy.
