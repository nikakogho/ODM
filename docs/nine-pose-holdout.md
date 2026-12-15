# How much motion did the turn test miss? (#567)

The chest box also catches the hands during a forward lean. In clip 01_02, frame 780, both drawn hands and thumbs cross the nominal torso-following chest cube on the short drawing. The entire drawn body stays on the near side of the fixed starting wall plane in that pose. This makes the [earlier turn failures](nine-hand-review.md) harder to dismiss as a wall mismatch alone.

## Coverage

The [rig library](rig-poses.md) uses two recordings of one performer. Both supplied the earlier turns and the group definitions. There is no independent test recording here. The 51 poses include standing, a synthetic right-step median and 49 actual turn samples. Counting distinct source frames in those turns and the three 25-frame windows in #561 gives 120 of 7,910 complete frames. Frames close in time are correlated.

| Clip | Complete | Missing | Earlier unique | On 10 Hz clock | Turns | Other prior window frames on clock | Additional |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 01_02 | 3,728 | 618 | 46 | 313 | 22 | 2 | 289 |
| 01_04 | 4,182 | 116 | 74 | 349 | 27 | 3 | 319 |

We used all remaining samples on the [existing clock](rig-replay.md), one every 12 original frames at 120 Hz, preserving missing markers. The 608 extra frames cover all 14 other movement groups. Use them to catch alternatives that only clear turns. Any selection made with these data still needs an independent movement check.

## Nominal [chest control](nine-elevation.md) only

| Drawing | Clip 01_02 | Clip 01_04 | Total body conflicts | Conditional on body within starting wall |
| --- | ---: | ---: | ---: | ---: |
| Short | 27 | 5 | 32 / 608 | 23 / 388 |
| Middle | 5 | 2 | 7 / 608 | No registered wall |
| Tall | 1 | 1 | 2 / 608 | 0 / 283 |

Both meshes reproduce the earlier turn controls and agree on every additional hit frame and part. Of 59 forward-lean samples, 20 conflict on short. The wall diagnostic uses the [fixed standing plane](nine-space-audit.md) and agrees at both 60 and 120 kg. It tests body vertices only. All free poses remain in the primary comparison.

These are sampled surface crossings with the body. They do not establish equipment clearance, physical fit, wall contact during motion or rates among wearers. The [report](../project/nine-pose-holdout.json) uses zero-based source frames. Reproduce with the local CMU inputs and pose dependencies using `python -B -m scripts.nine_pose_holdout_report`. Offline checks run with `python -B -m unittest scripts.test_nine_pose_holdout`.
