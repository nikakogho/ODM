# Choosing between two thigh band positions

**Keep the current model as the reference. The [follow-up on recorded turns](turn-check.md) found hip crossings that the representative poses missed.** In the standing survey, changing the band position on 228 virtual builds removed all 228 band-to-band crossings in that group. Five builds still had another harness issue. Across both standing and a right step, the number of builds flagged fell from 956 to 733. The result depends on the assumed thigh shape and leg angle.

[Compare the two positions](http://127.0.0.1:8765/#legs). The middle example starts with each leg two degrees closer to show how the rule works. Select Original stance for the reference counts. The drawing doubles horizontal distances for visibility. These are geometric comparisons on an unoccupied model. They cannot establish fit or safe use.

## A choice made once at standing

We kept the current curved belt, inward shoulder strips, panels and carried equipment model. The [two existing virtual options](leg-gap.md) put the bands a quarter or half of a drawn band height below the original position. Both resize the bands with the taper of the thigh. Body dimensions determine the comparison. The 60–120 kg range limits the survey sample, and carried mass remains separate.

Start with the quarter shift. Switch only when the bands cross each other, the two drawn thighs remain apart and the half shift clears the bands of both each other and the body. Freeze the decision from the 28-point standing model. We also checked what the same rule would choose under different assumptions.

| Assumption | Bands cross | Of those, thighs apart | Would switch | Same switches as reference |
| --- | ---: | ---: | ---: | ---: |
| Reference | 694 | 228 | 228 | 228 |
| Finer grid | 694 | 228 | 228 | 228 |
| Round thigh section | 4,252 | 376 | 376 | 0 |
| Narrower section | 121 | 55 | 55 | 0 |
| Each leg two degrees closer | 2,539 | 1,947 | 1,289 | 0 |
| Each leg two degrees wider | 85 | 0 | 0 | 0 |

Each row covers the same 5,428 builds. Section depth divided by width is 1.0, 1.2 or 1.3, preserving circumference. The [earlier thigh comparison](thigh-shape.md) explains the mirror-plane test used to check the standing surfaces. The finer grid uses 56 points per ring compared with 28.

### Whole model on changed builds

For the [paired comparison](../project/thigh-choice.json), we replayed every switched build at standing and all 16 representative poses. Each setting has its own reference panel lengths and virtual equipment placement. The 5,200 unchanged builds retain the [archived comparison](current-survey.md). Only paired differences on switched builds change those totals. A repeated flag counts once per build across the two survey poses.

| Across all builds | Before | After | Newly flagged | Newly clear |
| --- | ---: | ---: | ---: | ---: |
| Standing | 946 | 723 | 0 | 223 |
| Right step | 59 | 58 | 0 | 1 |
| Either | 956 | 733 | 0 | 223 |
| Either, finer grid | 960 | 737 | 0 | 223 |

In 3,648 moving drawings of the switched builds, one band crossing with the pelvis disappeared on the original grid and two disappeared on the finer grid. No new harness flags, body pairs or equipment overlaps appeared. The maximum modelled hip-panel edge growth fell from 26.37% to 23.17% over these poses. These summary poses omit turns that previously exposed new hip-panel contacts. None of the 13 standard synthetic examples would switch under the reference rule.

## How well do the recorded directions transfer?

We used the [same two recordings of one performer](body-lateral.md). The current model estimates a leg direction from a waist reference towards the knee, then applies that direction at the drawing's hip. The drawn attachment point stayed fixed. We changed only the estimate of direction.

In each training clip, fit a fixed centre by minimizing variation in knee distance in pelvis coordinates. Compare a separate centre on each side with one shared centre fitted after reflecting left knee positions. A fourth method freezes the waist reference at its training mean. Each method estimates a constant local offset to an external thigh marker from the training clip. Predict that marker in the opposite clip, which supplied neither the fitted centre nor the offset. We also repeated the prediction with the offset based at the knee. None of these centres is a measured hip joint.

| Clip and side scored | Waist | Fixed waist | Separate fits | Mirrored fit |
| --- | ---: | ---: | ---: | ---: |
| First left | 21.40 | 21.06 | 13.81 | 23.16 |
| First right | 13.62 | 13.66 | 14.04 | 13.02 |
| Second left | 17.21 | 16.64 | 14.84 | 19.34 |
| Second right | 12.28 | 12.34 | 12.90 | 11.75 |

Values are root mean square errors in millimetres for predictions relative to the origin. The [recorded errors](../project/hip-origin.json) retain both references, medians and tails. Separate fits improved the knee distance residual on both sides but worsened three of four knee-relative thigh predictions. Origin-relative errors improved on the left and worsened on the right in both clips. The same direction of change held across the full valid series, which includes the sampled frames. Of 363 and 359 scheduled times, the whole-body mask removed 50 and 10. Both thigh markers were present at all 313 and 349 remaining times. The full series retained 3,728 of 4,346 and 4,182 of 4,298 frames.

We also [tested rotation around the thigh axis](../project/thigh-turn.json). The lower leg's direction projected into the thigh cross section gives a possible turning angle. We compared the whole angle and the angle multiplied by the length of that projection to reduce the effect of near-straight legs. With separate fitted centres, the weighted version improved all four origin-relative predictions compared with separate fits alone. With the current waist reference it worsened three of four. The report also includes a restricted comparison with projection length at least 0.5. That subset varies by method. Keep these alternatives as sensitivity tests.

## Where the remaining conflicts occur

The [recorded replay](../project/hip-replay.json) scores 662 poses on 13 synthetic examples, 8,606 drawings per column. Here a flag means a thigh band crosses another band or the body. Panels and equipment are outside this particular count. Columns use the original grid.

| Leg direction | Original band position | Current quarter shift | Half shift |
| --- | ---: | ---: | ---: |
| Waist | 633 | 37 | 19 |
| Fixed waist | 676 | 60 | 36 |
| Separate fits | 520 | 56 | 44 |
| Mirrored fit | 165 | 45 | 37 |

The half shift added no newly flagged drawing relative to the quarter shift at either resolution for these four direction estimates. That result alone misses changes in contact pairs and hip panels.

We [rechecked the 37 current conflicts](../project/hip-cases.json), all from the second clip, across four leg directions, two rotations and two grids. The two band-to-band crossings did not persist across every variant. Eleven right band and pelvis crossings persisted, but in each case at least one variant also had crossing thighs. All 24 left hand and band crossings persisted with the original wrist while both thighs stayed apart. Some drawings had multiple contact pairs.

The [wrist check](../project/thigh-hand.json) screened all 8,606 drawings with the original leg direction and grid. Turning the hand reduced 24 crossings to four. Aiming the forearm at the midpoint of the wrist markers cleared all 24, with or without turning the hand. At the half shift the corresponding counts were 18, two and zero. We repeated the 24 drawings flagged under any of these hand and band combinations across the 16 leg variants. None kept a hand crossing across every wrist and leg combination. This targeted check cannot rule out new crossings elsewhere under alternative leg assumptions.

## Repeat

Use the verified [survey inputs](rig-profiles.md) and [motion files](rig-replay.md). Run from the repository root with NumPy, ezc3d and Node available. Use fresh output paths. The scripts compare against the checked-in controls and save only aggregates.

```text
python -B -m scripts.hip_origin --output tmp/hip-origin-repeat.json
python -B -m scripts.hip_replay --output tmp/hip-replay-repeat.json
python -B -m scripts.thigh_choice --output tmp/thigh-choice-repeat.json
python -B -m scripts.thigh_turn --output tmp/thigh-turn-repeat.json
python -B -m scripts.hip_cases --output tmp/hip-cases-repeat.json
python -B -m scripts.thigh_hand --output tmp/thigh-hand-repeat.json
python -B -m unittest scripts.test_hip_origin
node --test scripts/test_hip_replay.js scripts/test_thigh_shape.js
```
