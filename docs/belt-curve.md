# A curved lower belt edge

Keep the curve for further simulations. It cleared every belt-to-thigh crossing in the original sample without changing any of the six panels. **Ten crossings remained between samples.** **The model still shows other conflicts.** The 16 poses in the [viewer](http://127.0.0.1:8765/#belt) missed the thigh problem entirely. Toggle the two edges to compare their shape, then use the recorded-motion counts to judge the difference.

## What changed

Starting with the [middle shoulder curve](shoulder-map.md), we traced the belt triangles that crossed each body part. Every left thigh crossing involved the lower lip. In 37 drawings at each resolution the middle strip also crossed the thigh. None of these triangles included a hip attachment vertex. Their vertices lay roughly 28 to 64 degrees to the left of front on the standing ellipse. The precise contact locations within these faces are unknown.

We kept the entire top edge and the hip connections fixed. The two bottom rows move together along each deformed belt column. A symmetric weight rises smoothly from zero at 20 degrees to one at 32, stays at one through 58 and falls to zero at 70. The centre and side arcs are unchanged. The tested amounts are fractions of the inner row spacing, in a model with standing height 640. Their actual displacement varies with the column. All quantities describe virtual geometry.

| Change as a fraction of the column | Left thigh crossings at 28 points | At 56 points |
| --- | ---: | ---: |
| Level edge | 76 | 73 |
| 1.5 / 34 | 36 | 32 |
| 3 / 34 | 7 | 7 |
| **4.5 / 34** | **0** | **0** |
| 6 / 34 | 0 | 0 |

We kept the smallest tested change that cleared the detected thigh crossings on both grids. In clip 01_02 the original grid had 66 such drawings and the finer grid had 64. In 01_04 they had 10 and 9. The baseline had no right thigh crossings, so the benefit on that side remains unknown. Both versions still crossed the left forearm 16 times and the right 14 times in 29 distinct drawings. The curve introduced no new belt contact pairs, folds or intersections with panels, other primary bands or equipment blocks.

## Whole drawing

On the original grid the number of drawings with a harness issue fell from **223 to 147**. The finer grid went from **224 to 151**. No drawing acquired a new issue and neither comparison found equipment overlaps or a panel crossing the belt. The maximum panel edge change was identical for each pair.

At the original resolution the remaining drawings fall into three groups. In 78 the left elbow is bent, in 55 the arms are low and in 14 the performer turns left. The finer replay adds four in the arms-low group. The [shoulder study](shoulder-map.md) shows why the bent-elbow result depends on how the wrist is drawn.

The [sample](rig-replay.md) pairs the same 13 virtual builds with 313 and 349 recorded poses from two clips of one performer. Sixty planned samples were missing. Each resolution has 8,606 paired drawings. They repeat the same motion across builds. The change was selected on these examples. We then held both shapes fixed and checked the other complete frames.

## Between the original samples

The [separate replay](../project/belt-between.json) covered 7,248 additional complete frames on all 13 builds. It reproduced the original counts for each clip and build before checking the remaining 94,224 drawings. Both grids found the same ten residual left thigh crossings. Neither grid found new belt-to-body pairs, a change in the forearm pairs or a right thigh crossing.

| Clip | Additional drawings | Left thigh, level to curved | Finer grid, level to curved |
| --- | ---: | ---: | ---: |
| 01_02 | 44,395 | 746 to 10 | 723 to 10 |
| 01_04 | 49,829 | 157 to 0 | 152 to 0 |
| Both | 94,224 | 903 to 10 | 875 to 10 |

At the original resolution, 345 drawings still showed some belt-to-body crossing. On the finer grid, 357 did. Most involved the forearms. This replay only checks the primary belt mesh against the body. The cached standing grid receives the original torso deformation for each pose. Tests compare it with the complete drawing for all 13 builds standing and in all 16 grouped poses. Across the recordings, 734 incomplete timestamps remain excluded. Nearby frames share motion and are not independent examples.

### What explains the ten exceptions?

The [targeted check](../project/belt-residual.json) traced them to **four distinct timestamps** in the first clip and four builds. The shorter and broader-hip examples accounted for four each. The larger-thigh and higher-mass examples accounted for one each. All ten involved the lower lip and none included a hip endpoint. The full model reproduced all ten at 28, 56 and 84 points around each ring.

We held the belt fixed and varied the drawn thigh outline at constant circumference. All ten disappeared at a depth-to-width ratio of 1.0. All ten persisted at 1.3, as at the original 1.2. A larger curve of 6 / 34 also cleared all ten under the original thigh assumption. This last comparison selected only known failures. Keep the smaller curve as the reference until the actual outline is better constrained. The [survey comparison](current-survey.md) separately checks how the full drawing behaves on more builds.

These surface checks cannot establish physical fit across 60–120 kg, material behaviour, load support or the feasibility of carrying real equipment. The wrist estimate, placeholder blocks and their rotation rule stayed fixed.

## Repeat

[Face map](../project/belt-map.json) · [Five curves](../project/belt-curve.json) · [Whole model](../project/belt-joint.json)

The Node tests regenerate the grouped comparisons and check the aggregate results and source hashes. The replay commands need the same local recordings and Python dependencies as the [original motion study](rig-replay.md). Use fresh output paths. Only aggregates are published.

```text
node --test scripts/test_belt_curve.js
python -B -m scripts.belt_map --output tmp/belt-map-repeat.json
python -B -m scripts.belt_curve --output tmp/belt-curve-repeat.json
python -B -m scripts.belt_joint --output tmp/belt-joint-repeat.json
node --test scripts/test_belt_between.js
python -B -m scripts.belt_between --output tmp/belt-between-repeat.json
python -B -m scripts.belt_residual --output tmp/belt-residual-repeat.json
```
