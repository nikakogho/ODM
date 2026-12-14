# What the moving head changes

**Keep the current shoulder curve as a comparison.** Both shorter curves cleared all four new standing cases. In motion neither consistently removed a head crossing across all tested assumptions. The halfway curve added arm crossings in 47 of 2,648 drawings. The shortest added 231. No option establishes a physical fit.

The recordings support letting the head shift as it turns. We can track a point on the performer more accurately that way, but we still have no reliable way to place the person's head on a different virtual body. [Explore the two climbs](http://127.0.0.1:8765/#tracking).

### Compare settings on the same drawings

The [paired test](../project/head-trade.json) keeps the four builds identified by the fuller outline. At standing the longer curve crossed the head on three and the neck on one. Both the halfway curve and the shortest curve cleared all four at both resolutions.

For each build and time we compared two outlines, two marker heights, three starting positions and two mesh resolutions. A consistent head improvement requires the long strip to cross the head in all 24 variants, the alternative to cross in none, and neither body warning to occur in any. A reverse change uses the opposite crossing criteria. These counts cover moving head contacts only. We report the separate neck check at standing because the neck stays fixed.

Arm and hand crossings use the same poses and body geometry below the neck as the earlier [full-body study](choice-motion.md). Only the shoulder strips vary. We count arm, forearm, hand or thumb once per drawing and retain the two wrist estimates. We check all 662 scheduled poses as well as the 451 times aligned to the head analysis. A hidden head marker never removes an observation from the complete arm sample.

| Curve | Moving head crosses in every variant with neither body warning | Crosses in at least one variant including warnings | Arm or hand, original wrist | Arm or hand, wrist midpoint |
| --- | ---: | ---: | ---: | ---: |
| Current | 103 | 878 | 40 | 11 |
| Halfway | 80 | 844 | 87 | 58 |
| Shortest | 64 | 808 | 271 | 242 |

The first column uses the 1,197 drawings free of both warnings across all variants. The second uses all 1,804 head drawings. Moving from 103 to 64 means that some crossings become sensitive to assumptions. **No crossing went from present in every variant to absent in every variant**, in either direction, among the 1,197. This strict check can miss partial improvements. The arm columns use 2,648 drawings and the 28-point grid. With 56 points the shorter curve added 233 arm conflicts and the halfway curve added 47. Neither cleared any. Even within the 1,197 drawings, 19 extra halfway and 95 extra shortest arm flags persisted across both wrists and grids.

These are deliberately selected cases. They cannot establish rates for the survey population or tell us how to trade a head conflict against a hand conflict. Keep the shorter alternatives available. New calibration evidence could change this decision.

## Check the head dimensions first

In the [previous experiment](choice-motion.md), positioning the head from the survey's vertical landmarks left 411 head and torso intersections among 5,428 standing drawings. All the [new variants](../project/head-shape.json) keep the neck reference at cervicale height above the navel. The first row below is the previous vertical control. Subsequent variants scale head height between that reference and the measured crown. Every survey record keeps its own dimensions. Mass limits the sample to 60–120 kg and never selects a setting.

| Standing change, 28 points per ring | Head and torso overlap | Neck rows out of order | Longer strips cross head or neck | Longer strips cross trunk |
| --- | ---: | ---: | ---: | ---: |
| Vertical control | 411 | 1 | 29 | 0 |
| Scale height to crown | 421 | 1 | 29 | 0 |
| Also match head breadth and length | 421 | 1 | 9 | 0 |
| Bring upper trunk to cervicale height on every build | 0 | 1 | 9 | 4,022 |
| Only lower the trunk when it exceeds that height | 0 | 1 | 9 | 0 |
| Also move the bottom neck row proportionally | 0 | 0 | 9 | 0 |

The standing rings all enclose the centre axis. Where their height ranges overlap, their filled interiors overlap too. The open triangle surfaces detected only 394 of the 421 overlaps after matching breadth and length. The last 27 show why we need both checks. The final three rows eliminate standing overlap by construction. The last row also fixes a neck row that would start above the torso. This is a drawing convention. No measurement confirms that shoulder contour. On the finer grid the last row flagged 10 builds around the head or neck.

### How well does the outline match a measurement we left out?

We withheld head circumference from the initial comparison and checked it against the longest horizontal polygon around the drawn head. The median absolute error increased from 17.59 to 19.47 mm with the paired elliptical outline, while the 90th percentile fell from 43.76 to 32.97 mm. The median signed error was −19.47 mm.

We then [tested a fuller outline](../project/head-outline.json) with the same height, breadth and length. Choose the superellipse exponent that minimizes mean absolute circumference error on one entire survey file, then score it on the other. Search 2 through 3.25 in steps of 0.125 with 28 points. Keep the choice frozen for 56 points. This second comparison uses circumference for calibration on the opposite file. Both files informed the decision to try a different family.

| File scored | Exponent from other file | Ellipse mean error, mm | Fuller outline mean error, mm | Median signed error after change, mm |
| --- | ---: | ---: | ---: | ---: |
| FEMALE | 2.375 | 30.30 | 13.85 | −11.45 |
| MALE | 2.75 | 17.42 | 14.72 | +14.71 |

Errors in the two middle columns are absolute. The fuller outline improved 3,775 records and worsened 1,653. Pooled median absolute error fell to 14.13 mm, or 14.71 on the finer model. Opposite signed offsets remain. Both grids identified the same four builds where the shorter shoulder curve cleared an existing head or neck crossing. Six other builds remained flagged with either curve. Keep both outlines in the motion check.

## Predicting an unseen point in a recording

[Compare the two clips on the dashboard](http://127.0.0.1:8765/#tracking). On each of 508 complete times, hide each of the four head markers in turn. Coordinates are relative to the shoulder midpoint in the existing shoulder frame. Use the other three points to define a triangle, a local frame and its centre. Fit each method on the other clip only. The fitted fixed pivot minimizes squared error in predicting the triangle centre as a fixed point plus a rotated constant offset. The moving version uses the currently observed triangle centre. Both learn the fourth marker's average local offset from the training clip.

| Model | Median error over 2,032 predictions, mm | 90th percentile, mm |
| --- | ---: | ---: |
| Fixed to torso | 60.80 | 109.89 |
| Lower assumed pivot | 36.43 | 64.43 |
| Upper assumed pivot | 42.94 | 76.16 |
| Fitted fixed pivot | 27.82 | 59.52 |
| Moving centre | 3.86 | 11.29 |

The assumed pivots use the original middle example's offsets as fractions of shoulder breadth, scaled by median training marker span. We trained on triangles with all three side lengths within 10% of their training medians. Restricting evaluation to the same criterion kept 1,893 predictions. Median error was 3.66 mm moving and 26.90 mm with the fitted pivot. The [full report](../project/head-holdout.json) retains all complete results and separates clips and markers. The moving centre was closer than the fitted pivot in 2,006 of 2,032 comparisons. Four correlated predictions at one time still represent one observed pose. Both clips show one performer.

## How much does the reference pose matter?

The [translation replay](../project/head-shift.json) keeps the prior 451 times with all six marker distances consistent. Transfer the displacement of the four-marker centre relative to its mean on the other clip, dividing by that clip's median shoulder span and scaling by the drawing's shoulder width. Use the same relative rotations as before. Place the assumed centre at either the fourth or fifth head ring from below. The actual marker position on the model is unknown. Keep the neck fixed. The two warning signs are head surface crossings with the torso and a visible height gap when the entire head rises above the neck. Neither check captures all body modelling errors.

For the [reference comparison](../project/head-zero.json), keep the lower of those two marker locations and the same rotations. Subtract none, half or all of each clip's mean displacement. Recentering on the same clip uses the test positions themselves and serves only as a sensitivity check. All results below use the linked neck with the paired ellipse and the longer shoulder curve. The groups can overlap and must stay separate.

| Group | Drawings | Strip crosses head using other clip / halfway / same clip | Crosses at all three without either body warning at any of them |
| --- | ---: | ---: | ---: |
| 13 synthetic examples | 5,863 | 428 / 400 / 381 | 0 |
| 14 earlier switches | 6,314 | 1,852 / 1,886 / 1,895 | 145 |
| Four switches with fuller outline | 1,804 | 762 / 764 / 774 | 230 |

The 13 examples use the original survey subgroup definitions with additional medians for the new measurements. Moving the origin to the same clip cut the number of visible neck gaps from 439 to 79 on those examples. Even with that change, 1,100 drawings still showed head and torso intersections. On the four newly selected builds the total crossing count barely changed, but 74 drawings gained a crossing and 62 lost one. Their identity matters when comparing shoulder options.

## Repeat

Use the [existing verified survey](rig-profiles.md) and the [two original motion files](rig-replay.md) with NumPy, ezc3d and Node. Run from the root with fresh paths. Each stage compares against the corresponding checked-in controls. Only aggregate results and code or data hashes are published.

```text
python -B -m scripts.head_shape --output tmp/head-shape-repeat.json
python -B -m scripts.head_outline --output tmp/head-outline-repeat.json
python -B -m scripts.head_holdout --output tmp/head-holdout-repeat.json
python -B -m scripts.head_shift --output tmp/head-shift-repeat.json
python -B -m scripts.head_zero --output tmp/head-zero-repeat.json
python -B -m scripts.head_trade --output tmp/head-trade-repeat.json
node --test scripts/test_head_shape.js
python -B -m unittest scripts.test_head_holdout
```
