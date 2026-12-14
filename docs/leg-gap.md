# Do lower bands still help at the original gap?

**Yes, in these drawings.** The quarter-height shift with resized bands cleared 560 of 1,389 flagged drawings in sampled motion and added none. Keep it as the more conservative comparison. The half-height version left ten fewer drawings flagged overall but introduced four hip panel crossings through the right thigh. Keep the original position available as the control.

On the [dashboard](http://127.0.0.1:8765/#overview), open **Compare designs**, choose **Pelvis**, then select **¼ band lower**. Toggle **Resize** to compare the same height with and without the gap correction. The first result follows the build on screen. The separate survey covers standing and a right step only.

## What changed

A [fixed-size band](leg-drop.md) moves away from the leg as it slides down the tapered drawing. We used the same thigh surface in each version and adjusted both radii by the change in the thigh's radii at the band's centre plane. This preserves the front and side gaps at that plane. The panel ends follow the resized band and each version has its own standing reference. We checked the gaps on the rendered mesh for all 13 example builds. Other points around the band and along its width can still differ. This model cannot predict tightening or pressure.

## Sampled movement

We kept the original arm model, the closer shoulder strips and unchanged waist. Both clips come from one performer. Each of 662 sampled poses was scored on 13 builds. Each number in the first five columns counts drawings. Categories overlap. Edge growth is the largest increase in any hip panel edge relative to that layout's standing shape.

| Position and size | Any harness issue | New vs original | Bands cross | Band crosses pelvis | Hip panel crosses body | Max edge growth |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original | 1,389 | 0 | 298 | 312 | 41 | 31.59% |
| ¼ lower, fixed | 864 | 3 | 34 | 11 | 44 | 35.69% |
| ¼ lower, resized | 829 | 0 | 2 | 11 | 40 | 39.03% |
| ½ lower, fixed | 830 | 8 | 4 | 1 | 50 | 40.05% |
| ½ lower, resized | 819 | 0 | 0 | 1 | 43 | 41.84% |

At the quarter shift, resizing cleared 35 more drawings than leaving the size fixed, with no new flags. At the half shift, resizing cleared 14 and added three compared with fixed size at that height. The 95th percentile of maximum hip edge growth was 19.15% originally, 20.32% at the resized quarter shift and 21.98% at the resized half shift.

The four new right hip crossings at the resized half shift occurred during left turns on both large-waist examples, the larger-thigh example and the upper mass example. All four already had another flag in the original drawing. The hip crossings persisted with either arm model at 28, 56 and 84 samples per ring. The quarter shift avoided them. The original fixed-size equipment blocks using **Turn only** stayed clear in all five sampled comparisons.

## Separate check across 5,428 paired measurements

Each survey record contributes once per column if either pose has a harness issue. Both resized versions reduced the totals in every mass group. Compared with the original, the quarter shift cleared 981 records and the half shift cleared 1,340. Neither newly flagged a record across these two poses. The half shift did better here than the quarter shift. These two poses omit the turning conflicts seen in motion.

| Wearer mass (kg) | Records | Original | ¼ fixed | ¼ resized | ½ fixed | ½ resized |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 60–64.9 | 497 | 221 | 187 | 180 | 180 | 173 |
| 65–74.9 | 1,404 | 714 | 597 | 561 | 562 | 529 |
| 75–84.9 | 1,469 | 866 | 722 | 635 | 640 | 556 |
| 85–94.9 | 1,121 | 773 | 600 | 523 | 534 | 422 |
| 95–104.9 | 613 | 476 | 335 | 272 | 278 | 191 |
| 105–114.9 | 266 | 236 | 181 | 152 | 158 | 104 |
| 115–120 | 58 | 52 | 43 | 34 | 36 | 23 |
| All | 5,428 | 3,338 | 2,665 | 2,357 | 2,388 | 1,998 |

With the resized half shift, 1,998 builds had harness issues standing and 33 on the right step. All 33 were already flagged standing. The [earlier survey](rig-coverage.md) found 1,839 standing chest band crossings, and the upper geometry stayed fixed here. The remaining chest problem warrants separate scrutiny. Mass only groups outcomes. The mannequin uses paired body dimensions. These figures describe a military survey sample and assumed body contours. They cannot estimate physical fit or validate the 60–120 kg goal. The [120 kg balance check](carried-peak.md) still fails.

## Why the chest is next

At standing, all 1,839 chest crossings involved both upper arms. No other body surface crossed the chest band. We repeated the [arm width comparison](rig-arms.md) on all 5,428 builds. Reducing the drawn radii by 15% left 368 crossings. Increasing them by 15% gave 4,037. These percentages are sensitivity checks. They do not estimate real arm widths. The original 13 standing examples had zero chest issues at the default width, so that small set missed a major source of variation.

Before changing the chest band, compare the assumed arm outlines with paired survey dimensions. The source includes flexed biceps circumference. That measurement alone cannot give the relaxed arm shape or locate the shoulder joint.

## Reproduction

Run `python -B -m scripts.leg_drop` with the [motion dependencies](rig-replay.md) and `python -B -m scripts.leg_gap_survey` with access to the pinned [survey](rig-profiles.md). The [motion results](../project/leg-drop.json) and [survey results](../project/leg-gap-survey.json) store aggregate outcomes and synthetic case checks. The [survey runner](../scripts/leg_gap_survey.py) checks the original pose, pair and mass-group counts. Run `python -B -m scripts.chest_survey` to repeat the [standing chest check](../project/chest-survey.json). Run `node --test scripts/test_leg_drop.js scripts/test_leg_gap_survey.js scripts/test_chest_survey.js` offline.
