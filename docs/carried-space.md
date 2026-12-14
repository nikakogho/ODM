# Where do carried equipment shapes conflict with movement?

**Keep both rear positions in the model.** The two back drawings look identical while standing. When the torso turns, the equipment can follow either the pelvis or the upper body. A block can miss the body completely because it has moved away from the harness. Clearance alone cannot choose how equipment is supported.

Two equal rectangular blocks represent the space reserved for the drive and power together. They have no working parts. Their size is an illustration and their count has no relationship to the number of motors or batteries. The blocks use the same normalized size on all 13 body drawings. This is a comparison of relative shapes across a stature-normalized model. It does not predict the fit of a fixed-size physical package.

## Results

The [replay](rig-replay.md) supplies 662 simultaneous limb and torso poses from two recordings of one performer. Crossing those poses with 13 builds gives 8,606 cases. A case appears at most once per column. A block overlaps when a body or harness triangle enters its interior. Merely touching a face does not count. The drawing assumes a block position even if it would be impossible to maintain.

| Position | Body | Harness | Either |
| --- | ---: | ---: | ---: |
| Rear following the pelvis | 0 | 17 | 17 |
| Rear following the torso | 0 | 0 | 0 |
| Two sides following the pelvis | 4,066 | 8,606 | 8,606 |

All 17 rear conflicts involved the right back panel in the second clip. The side blocks overlapped the hip panels and often the arms. These are additional checks alongside the [harness-only study](rig-bands.md). A clear block count can coexist with a failed harness drawing.

The largest distance between matching corners of the two rear drawings, divided by block height, had a median of 39.5% and a 95th percentile of 88.5%. The two clip-specific 95th percentiles were 94.5% and 77.6%. This is disagreement between assumptions, not measured equipment migration.

## Check the assumptions

The size check uses the 208 grouped poses only. Scaling every block dimension by 0.75, 1 and 1.25 produced zero, one and 13 rear pelvis conflicts. The corresponding side counts were 184, 208 and 208. Increasing the illustrative separation from the body at the original size reduced side conflicts from 208 to 91, with 65 body conflicts still present. The torso-following rear layout gave zero conflicts on the same tests. None of these tests check whether a gap can be bridged.

The [geometry](../desk/carried.js) clips triangles against all six planes of each block. It ignores decoration, continuous motion between samples, deformation of the blocks, and total enclosure of a block inside a body without a surface crossing. It does not model the equipment weight, materials, energy, attachment or load path. The separate [balance comparison](carried-balance.md) uses a mass distribution assumption independent of this display.

Use `python -B -m scripts.carried_space` with the [replay dependencies](rig-replay.md) for the [aggregate results](../project/carried-space.json). The dashboard uses the same shapes and positions. Its Play button interpolates from standing rather than replaying a measured trajectory. See [the harness chapter](carried-motion.md) for the separate waist movement experiment.
