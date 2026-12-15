# Which equipment crossings returned in motion?

**Both arrangements crossed the same harness surfaces at the same times.** The main conflict was at the waist. Changing from the flat arrangement to the narrower stack did not clear it. Keep both for comparison.

[Equipment comparison](http://127.0.0.1:8765/#budget) · [Aggregate counts](../project/nine-motion.json) · [Earlier positions and mass estimates](nine-boxes.md)

## Hold the adjustment fixed

We replayed two motion recordings of one performer on each of 13 synthetic shapes. Each shape kept its earlier setting from standing. The nine equipment boxes followed the torso. The harness used the shared chest edge. We checked both thigh settings, both equipment layouts and both ring meshes at all the times below. Changing the thigh setting never changed an equipment crossing.

| Selection | Recorded instants | Drawings | With a crossing | Waist belt | Right back panel | Body |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Every twelfth frame with complete inputs | 662 | 8,606 | 25 | 24 | 4 | 0 |
| Left turns within that sample | 25 | 325 | 22 | 21 | 4 | 0 |
| Earlier misses outside that sample | 3 | 39 | 23 | 13 | 19 | 0 |

A drawing is one instant on one shape. A drawing can have several conflicts. The turn row is included in the first row. The last row was selected because different equipment had previously crossed the harness. It is a separate challenge, unsuitable for estimating how often crossings occur.

The 25 scheduled crossings occurred at 14 times on ten shapes. The upper mass subgroup drawing accounted for 14 of the 25. On the two layouts the bottom boxes represent different parts, the limiters on Flat and the brakes on Stack. Both the 28 and 56 point ring meshes agreed on the affected drawings. All of these checks concern the boxes against body and harness surfaces. They do not count independent conflicts within the harness.

## Controls and limits

The [old equipment replay](pack-frames.md) recovered 18 left shoulder crossings at three instants under panel rotation and one waist crossing when following the torso. We also recovered the [representative left turn](nine-boxes.md) where both new layouts crossed the belt. The synthetic turn is a separate control.

The initial 28 recorded instants took about 5.5 seconds to compare after recovery. The remaining 637 scheduled instants took about 98 seconds on this machine. This is a sample of 7,910 complete frames. Another 734 lack required markers. Repeated poses cannot establish population coverage. Neither layout includes the frame, rollers or line. These unoccupied surface comparisons cannot establish loaded motion, actual fit or suitability for use.

## Does the waist estimate change the result?

**Yes.** We repeated the comparison where a fourth waist marker was available in the first recording. The [alternative calculation](../scripts/nine_axes.py) changes how we estimate pelvis orientation, retaining the same recorded limb directions in world space. We used the same frozen box positions with the lower thigh setting. Both layouts and both meshes returned the following [paired results](../project/nine-axes.json).

| Matched subset | Drawings | Original | Four markers | Cleared | New | Present in both |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 270 scheduled instants | 3,510 | 8 | 1 | 8 | 1 | 0 |
| Three earlier missed instants | 39 | 23 | 5 | 18 | 0 | 5 |

The single scheduled crossing with four markers was new. All eight original scheduled crossings in this subset disappeared. At the three missed instants, five conflicts persisted at one instant across five shapes. The [historical equipment](pack-frames.md) lost all its crossings there under the same coordinate change.

This check cannot establish which pose estimate is closer to reality. It excludes 43 scheduled instants in the first clip and the entire second clip. Next, check every complete time in the first clip, pairing the 3,224 instants where the fourth marker exists. Keep the 504 other complete instants separate. Prioritise crossings shared by both estimates before changing the layout.

## Reproduce

Use the simulation environment with Node, NumPy, ezc3d, network access to the pinned [recordings](rig-replay.md) and fresh output paths. The [driver](../scripts/nine_motion.py) supplies the [equipment check](../scripts/nine_motion.js) with poses in memory. Only aggregate results are saved.

```sh
python -B -m scripts.nine_motion --output tmp/nine-motion-check.json
python -B -m scripts.nine_axes --output tmp/nine-axes-check.json
python -B -m unittest scripts.test_nine_motion
node --test scripts/test_nine_motion.js
```
