# What happens when the bands count too?

**The earlier panel results omitted major conflicts.** Six of 13 standing drawings already had a chest band crossing the trunk. In motion, six connecting panels alone gave 292 affected scenes. Including the other main surfaces raised that count to 6,663 for the same extended curve. That difference is a change of measurement, before any redesign.

## Reshaping the bands

We tested a common outward displacement on the waist band, chest band and upper connecting panels using the virtual trunk contour. The upper ends can move with the bands. At the hip we used the [12-pass comparison](rig-failures.md) because the later sweeps introduced folds. The shoulder strips and thigh bands initially stayed in their old positions.

| Check | Extended curve | Shaped bands |
| --- | ---: | ---: |
| Any flagged scene at standing | 9 / 13 | 4 / 13 |
| Any flagged scene in typical poses | 180 / 208 | 76 / 208 |
| Any flagged scene in sampled motion | 6,663 / 8,606 | 2,803 / 8,606 |
| Band or shoulder strip crosses body | 6,571 | 2,568 |
| Connecting panel crosses body | 227 | 41 |
| Connecting panel crosses itself | 65 | 0 |
| Opposite thigh bands cross | 298 | 298 |
| Worst panel edge growth | 100.54% | 100.54% |
| Worst panel edge shortening | 51.18% | 61.61% |

The new geometry cleared 3,912 scenes but introduced 52 previously unseen failures. The four remaining standing problems were overlapping thigh bands. Across the [13 builds](rig-population.md) there are 662 samples per build. Samples are correlated and come from the same performer. Counts can overlap across checks.

The shape change is exploratory. It allows the torso bands to change perimeter without a cost and the end points to move. It does not enforce attachment continuity. The rendering cannot tell us whether that motion is possible in a real harness. The edge change figures cover connecting panels only. They omit the bands themselves. The chest and waist conflict counts fell, but the change could instead be displacing a problem to another part of the model.

## Comparing shoulder positions

The next two drawings move each shoulder arch in opposite directions along the shoulder line. Width and chest endpoints stay unchanged. The offset peaks at one tenth of the model's shoulder half-span. This exploratory contrast tests the sensitivity of the model to placement. It gives no information on pressure, neck contact under load or security of the system.

| Drawings with at least one issue | Extended curve | Shaped bands | Closer shoulders | Wider shoulders |
| --- | ---: | ---: | ---: | ---: |
| Clip 01_02 | 3,248 | 942 | 607 | 1,257 |
| Clip 01_04 | 3,415 | 1,861 | 782 | 2,293 |
| Both clips | 6,663 | 2,803 | 1,389 | 3,550 |
| Typical poses | 180 | 76 | 18 | 113 |

**Keep closer shoulders as the next virtual reference.** Relative to shaped bands this cleared another 1,414 cases, with no new flagged scenes. All builds improved on those samples. Still, every build had issues. The two examples near 80 kg had 92 and 62 affected frames. The light and heavy examples had 78 and 237. The closest simulated group medians to 60 and 120 kg are 61.6 and 110.7 kg, so these drawings do not test every wearer at either limit.

The raw flags still include 298 opposite thigh band crossings, 319 left and 124 right shoulder strip crossings with the body and 41 hip panel crossings. Counts overlap. No panel self-crossing appeared in this run. Peak edge shortening remains 61.61% and growth 100.54%. Even the [assumed arm outline](rig-arms.md) changes the comparison. All four layouts share the same two recordings used for design.

## How much depends on the body drawing?

In a [nine-way comparison](../project/rig-sensitivity.json) of the same 208 typical poses, closer shoulders gave fewer flagged drawings than the unshifted version in eight combinations and tied in one. It introduced no newly flagged drawings relative to shaped bands. The absolute totals are highly sensitive. Across three arm widths and three thigh shapes they range from 16 to 158. Changing the thigh depth to width ratio from 1.3 to 1.0 while keeping circumference constant takes the opposing band count from zero to 156. The model cannot settle the unknown body contours.

Run `node scripts/rig_sensitivity.js` to repeat this check. Arm factors of 0.85, 1 and 1.15 are crossed with thigh ratios of 1, 1.2 and 1.3. These are drawing assumptions, with no estimate of their frequency in people. The separate [paired survey check](rig-coverage.md) keeps the default outline assumptions but uses each record's own dimensions instead of the 13 summaries.

## How to read the viewer

Red identifies parts participating in the tested crossings. The summary under the controls uses the same audit as the drawing. It includes the four bands and two shoulder strips against the body, self-crossings, opposite thigh bands against each other and the panel checks. It excludes decorative stripes, intersections between intended adjoining surfaces, other band pairs, containment and motion between frames. The comparison table isolates the connecting panel counts for continuity with the [earlier study](rig-comparison.md).

A missing crossing in a drawing cannot validate support or fit. Neither body outlines nor shoulder motion were measured together with the proposed surfaces. The next useful evidence would locate the wearer and harness surfaces in the same coordinate system over a movement, with known measurement uncertainty.

Run `python -B -m scripts.rig_bands` with the [motion replay dependencies](rig-replay.md), then `node --test scripts/test_rig_bands.js`. The [aggregate export](../project/rig-bands.json) stores the extended curve as old and shaped bands as next. The [worker](../scripts/rig_bands.js) compares exactly the same frames, with the [shared geometry](../desk/rig-bands.js) used in the viewer.
