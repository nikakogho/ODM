# When a standing improvement reverses during a climb

**Keep the two extra sizes experimental.** Of 1,009 builds that improved while standing, 772 kept both improvements in the representative poses. Only **596** improved on both measures in each recorded climb. The other 413 did worse on at least one measure in at least one clip.

[Compare the two groups](http://127.0.0.1:8765/#sizes). The [standing comparison](path-menu.md) chose between nine linked reference sizes, then offered a shorter and a longer alternative. We froze the choices before replaying any movement. This analysis only changes target lengths in a virtual drawing. It does not change the harness surfaces, predict forces or establish fit.

## Compare the same models

The [replay](../project/path-clips.json) checked a whole panel path and a small mesh edge separately. Each score is the largest absolute percentage difference from the target across all paths or edges and all retained times for that model. A gain requires both scores to fall. Counts refer to paired comparisons against the original linked choice on the same motion.

| Test | Shorter, out of 799 | Longer, out of 210 | Both groups |
| --- | ---: | ---: | ---: |
| 16 representative poses | 586 | 186 | 772 |
| First climb, 313 samples | 428 | 187 | 615 |
| Second climb, 349 samples | 579 | 168 | 747 |
| Peak over both climbs pooled | 428 | 187 | 615 |
| Improvement on each climb separately | 428 | 168 | 596 |

Pooling hides a loss on one clip for 19 longer choices. Of the 772 that improved in the representative poses, 165 regressed on at least one pooled peak. Eight went the other way. When we also required improvement at the 95th percentile of frame maxima in each clip, all 596 that passed both peak comparisons still improved.

For the shorter group, all 360 pooled path regressions peaked on the left back with the drawn path longer than its target. All 210 edge regressions in that group also peaked on the left back. The longer choice increased no pooled path peaks, but 23 edge peaks worsened at the front with the edge shorter than its target. This prompted the [front and back comparison](panel-share.md).

## Would a smaller change help?

We [interpolated the standing reference vertices](../project/path-blend.json) between each build's original choice and its extra setting. A quarter means a quarter of that difference. Each model kept the same fraction throughout both clips. All four changes improved both standing measures on the same 1,009 builds.

| Fraction of change | Shorter, improved on each climb | Longer, improved on each climb | Worse on at least one check in either clip |
| --- | ---: | ---: | ---: |
| One quarter | 717 | 183 | 109 |
| Half | 646 | 176 | 187 |
| Three quarters | 541 | 173 | 295 |
| Full | 428 | 168 | 413 |

Even using the best of those four alternatives with advance knowledge of both recordings would still leave the same 109 builds without a gain on both checks in both clips. Restricting the quarter change to builds that also improved in the library would still leave 78 shorter and 15 longer choices with a loss. These are within-group results. We did not select new builds from the other 4,419, and the interpolation depends on which starting setting each model chose.

## The limit of any single length

If the smallest and largest lengths of one path are a and b, choosing (a + b) / 2 minimizes its largest percentage error. That error is 100 × (b − a) / (b + a). Even allowing an independent target for each path and using all sampled motion to choose it, the median across builds of the worst such bound is 41.10% for the shorter group and 25.80% for the longer group. The groups differ in body dimensions. Their contrast does not isolate the effect of a size setting.

The [original clock](rig-replay.md) selected 363 and 359 times. Missing markers excluded 50 and 10 respectively. We retained 662 times per build, or 667,958 posed drawings. The two clips show one performer and also supplied the representative poses. Adjacent samples are correlated. These results are sensitive to the torso estimate and do not validate physical clothing or extrapolate to an independent climber.

## Repeat

Use the [paired survey](rig-profiles.md) and [motion inputs](rig-replay.md) with Node, Python, NumPy and ezc3d. Both commands recompute the replay. The second also checks the first report. Use fresh destinations.

```text
python -B -m scripts.path_clips --output tmp/path-clips-repeat.json
python -B -m scripts.path_blend --output tmp/path-blend-repeat.json
node --test scripts/test_panel_share.js
python -B -m unittest scripts.test_panel_share
```
