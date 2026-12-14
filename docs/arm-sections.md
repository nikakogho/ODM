# Why does the chest band cross the arms?

**Arm position changes the result more than pulling in the sides of the band.** With the original model, moving the arms five degrees farther out reduced the standing crossing count by 1,265. Narrowing the sides of the band reduced it by 134 at the original angle. Keep both drawings for comparison. The next test should locate the remaining crossings on the band itself.

Open **How much does arm position matter?** on the [dashboard](http://127.0.0.1:8765/#overview). The chart compares the same 5,428 sets of body dimensions at three arm angles. Changing the chart leaves the full-body drawing alone.

## Arm size and position

Each cell counts standing drawings where an upper arm crossed the chest band, with the original band first and the narrower version second. Both arms crossed together in these symmetric poses. The three columns rotate the upper arms relative to the [original standing pose](../desk/rig-model.js) in the frontal plane. Shoulder locations and segment lengths stay fixed.

| Arm outline | 5° closer | Original angle | 5° wider |
| --- | ---: | ---: | ---: |
| Original model | 4,238 / 4,129 | 1,839 / 1,705 | 574 / 536 |
| Relative arm sizes | 4,010 / 3,903 | 2,013 / 1,909 | 751 / 697 |
| Survey median | 2,424 / 2,244 | 630 / 546 | 126 / 116 |
| Individual flexed measurements | 2,529 / 2,379 | 807 / 718 | 221 / 201 |

The original upper arm scales with height. We compared the perimeter of its existing mesh ring near the middle of the arm with the flexed biceps circumference from the [same survey record](rig-profiles.md). The median drawn perimeter was 389.4 mm and the median flexed value was 345 mm. In 4,875 of 5,428 comparisons the flexed value was smaller. The ring and the flexed measurement describe different poses and may represent different locations. These numbers cannot establish a correct relaxed arm outline.

- **Relative arm sizes** multiplies the original radii by each person's flexed circumference divided by height, relative to the median of those ratios. This changes the variation while keeping the median scale factor at one.
- **Survey median** scales the ring perimeter to the median survey ratio times each height.
- **Individual flexed measurements** scales the ring to each paired flexed circumference.

At the original angle, adding only relative variation cleared 432 original crossings and introduced 606. Only four of the 1,839 original crossings had the inner arm outline inside the trunk's lateral span on the centreline at chest height. This single line cannot rule out intersections elsewhere.

## A different chest outline

We drew the outer sides closer to the body before applying the same trunk contour. This leaves the upper panel ends and shoulder strips in place. The comparison found no new upper-arm crossings in the twelve survey conditions, no crossings against other body surfaces and no chest band folds. These standing counts cover the chest band only.

The [motion check](../project/chest-motion.json) uses the original arms and original thigh bands on the same 13 builds in 662 sampled poses of one performer. The narrower sides cleared 24 of 285 chest crossings, 12 per clip. Ten of those drawings still had another harness issue. The whole-harness total went from 1,389 to 1,375 of 8,606 drawings with no newly flagged cases. The fixed-size equipment using **Turn only** stayed clear. The separate [120 kg balance check](carried-peak.md) still fails.

These virtual checks cannot establish pressure, physical fit, support or safety. Arm angles are sensitivity tests and the narrower sides are an exploratory drawing.

## Reproduction

Run `python -B -m scripts.arm_sections` for the [survey results](../project/arm-sections.json) and `python -B -m scripts.chest_motion` with the [motion dependencies](rig-replay.md). The survey runner verifies the original group medians and reproduces the [standing chest count](leg-gap.md). The motion runner checks the earlier sampled and typical harness totals. Run `node --test scripts/test_arm_sections.js` offline.
