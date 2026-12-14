# Where do the thigh bands cross?

**Test the band position at the hip next.** In 8,606 sampled drawings the bands crossed the pelvis 312 times. Changing the assumed thigh shape removed all 298 crossings between bands in one comparison, but the pelvis count rose to 327. We have no basis for selecting a body outline because it gives a better score.

## Two examples on the dashboard

Open **Compare designs** and choose **Pelvis** or **Thigh bands**. Both show the same **Upper 5% by mass** example with the equipment hidden. The red surfaces identify the parts involved. The text below the controls names the other surface and says whether the mannequin's own thighs cross.

Across 13 [synthetic builds](rig-profiles.md) in two [typical poses](rig-poses.md), the five original harness issues persisted with either [forearm direction](hand-replay.md) and with 28, 56 or 84 samples around each ring.

| Pose | Crossing | Affected builds |
| --- | --- | --- |
| Right knee raised | Right thigh band through pelvis | Both larger waist builds and the upper 5% by mass |
| Lean forward | Left and right thigh bands through each other | Middle waist with larger thigh and the upper 5% by mass |

The two thigh surfaces of the mannequin never crossed each other in these 26 drawings. This check does not test the anatomical accuracy of the hip joint.

## What the typical poses miss

The [recorded replay](rig-replay.md) applies 662 sampled orientations from two clips of one performer to all 13 builds. It uses the original arms and 28 samples per ring. Changing the assumed thigh depth relative to width preserves the specified circumference and changes the outline of both the leg and its band.

| Depth / width | Thighs cross each other | Bands cross each other | Band crosses pelvis | Any band issue here | Issue with thighs clear of each other |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1.0 | 6,621 | 5,238 | 272 | 5,490 | 411 |
| 1.2 (default) | 0 | 298 | 312 | 633 | 633 |
| 1.3 | 0 | 0 | 327 | 348 | 348 |

At the default shape, 155 of the 910 drawings in the right-step group had the right band crossing the pelvis. Another 11 showed the bands crossing each other. In the forward-lean group, 63 of 767 drawings had crossing bands, including one that also crossed the pelvis. A check of just the two typical poses would miss both exceptions. The other groups account for 156 of the 312 pelvis crossings.

## Separate survey comparison

Each [paired measurement record](rig-coverage.md) in the 60â€“120 kg range supplies one build per pose. These rows use the default shape. They describe the drawings and cannot estimate how many people a real design would fit.

| Pose, 5,428 builds each | Thighs cross | Bands cross | Band crosses pelvis | Any band issue here | Issue with thighs clear of each other |
| --- | ---: | ---: | ---: | ---: | ---: |
| Standing | 466 | 1,830 | 0 | 1,830 | 1,364 |
| Right knee raised | 255 | 117 | 996 | 1,051 | 883 |
| Lean forward | 406 | 1,071 | 0 | 1,071 | 665 |

On the right step, all 117 band-pair crossings coincided with the thighs crossing each other. In contrast, 883 of the 996 pelvis crossings occurred with the thighs clear of each other. A change to the model that rules out crossed legs alone would leave this issue open.

## Scope and checks

Each count is a number of drawings. Categories can overlap. An issue here means either primary thigh band crossing any body surface or the other thigh band. The [surface check](../desk/leg-audit.js) cannot detect full enclosure, establish physical clearance, or evaluate pressure, support, fabric or load. The viewer also reports other harness and equipment checks separately. The [120 kg balance result](carried-peak.md) is unchanged.

Run `python -B -m scripts.leg_conflicts` for the [survey and viewer results](../project/leg-conflicts.json). It verifies the survey summaries and earlier standing and step counts. Run `python -B -m scripts.leg_replay` with the [replay dependencies](rig-replay.md) for [group totals](../project/leg-replay.json). It checks the original schedule, pose groups and [earlier band counts](rig-bands.md). Only aggregate results and synthetic examples are saved.

Run `node --test scripts/test_leg_conflicts.js` offline. The full scenes and the faster body-and-band calculation must agree on the 13 builds in all three poses.
