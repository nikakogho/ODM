# Why did the hand cross the shoulder?

**Where the model points the forearm mattered more than turning the hand.** The original drawing aims the forearm at the marker near the thumb side of the wrist bar. Aiming it halfway between the two wrist markers cleared the hand and thumb from the torso and the shoulder strip in all 858 bent-elbow drawings. The harness still had other issues in 264 of them.

![Same bent elbow from an oblique side view, original forearm, rotated hand, then forearm aimed at the wrist midpoint](../concepts/hand-motion.png)

From left to right, **original**, **turn the hand**, **aim at the wrist midpoint**. The left hand is orange. The torso and shoulder strip stay fixed. The dashboard provides a second viewing angle and a choice of builds under *Why does the hand cross the shoulder?*

## Two questions, one change at a time

The [planned comparison](../work/hand-v1/protocol.json) asked whether the hand itself needed a different direction. The [hand marker](hand-coverage.md) gives a direction from the wrist-bar midpoint. We applied the smallest rotation taking the forearm direction to that direction about the drawn wrist, moving hand and thumb together. There is no measured thumb articulation or additional twist. We checked left only, right only and both. None passed the decision rule.

The follow-up changed the **forearm** direction from elbow-to-WRA to elbow-to-midpoint on both arms. WRA and WRB are the two ends of a marker bar. The arm lengths, elbow locations, underlying torso, pose groups and harness geometry stayed fixed. The hand again followed the forearm. A fourth comparison also turned the hand toward the hand marker. The midpoint is a proxy for wrist location. Neither model measures the actual wrist joint.

## Recorded poses

Each count covers 13 synthetic builds in 662 scheduled poses from [two recordings of one performer](rig-poses.md). A drawing can appear in several rows. The harness total includes the harness surfaces in the original audit, with equipment checked separately.

| Affected drawings out of 8,606 | Original | Hand turns | Wrist midpoint | Both changes |
| --- | ---: | ---: | ---: | ---: |
| Hand or thumb against torso | 78 | 78 | 0 | 0 |
| Hand or thumb against shoulder strips | 91 | 78 | 0 | 0 |
| Hand or thumb against any checked harness surface | 130 | 116 | 10 | 8 |
| Forearm against any checked harness surface | 57 | 57 | 14 | 14 |
| Any harness issue | 1,389 | 1,378 | 1,293 | 1,293 |
| Turn only equipment overlap | 0 | 0 | 0 | 0 |

**What the totals hide.** Turning the hands alone cleared 12 harness issues but added one. The midpoint alone cleared four in 01_02 and 92 in 01_04 without adding a previously clear drawing to the harness total. It did introduce four hand-to-harness crossings in 01_02 and two forearm-to-harness crossings in 01_04, all on drawings with another issue. With both changes the four added hand crossings fell to two. No case involving an equipment block was added. The equipment comparison uses the [fixed-size Turn only drawing](fixed-motion.md).

Removing all 10 scheduled frames with unusual wrist-bar lengths leaves 8,476 drawings. Harness totals go from 1,359 to 1,263 under the midpoint, still 96 fewer. The same four new hand and two new forearm crossings remain. This diagnostic cannot identify every tracking error.

## The bent-elbow case

The 66 consecutive frames from 01_04 used here include six of the scheduled frames. This is a closer look at a single brief movement, not a separate validation set. All 858 build and frame pairs had a thumb crossing the torso and a hand or thumb crossing a shoulder strip with either original or rotated hands. Both midpoint comparisons cleared those two issues throughout, but left 16 forearm-to-harness crossings and 264 drawings with at least one harness issue. In the 13 drawings of the grouped median, seven retained some harness issue. Geometry does not establish fit or load performance.

The hand-only study was planned. The midpoint was explored after seeing that result. All earlier counts stay attached to the original control.

## Between the original samples

**The midpoint stays optional.** The initial schedule missed seven new full-harness failures, three in 01_02 and four in 01_04. The midpoint cleared far more failures overall, but that does not cancel the new cases. In the dashboard choose **View midpoint** under the hand comparison to try it on the main mannequin. The regular study tables and waist comparisons keep their original arm positions.

Each comparison uses the same build at the same recorded instant. The additional 7,248 complete frames exclude all 662 scheduled frames. This totals 7,910 frames on 13 builds, or 102,830 paired drawings. The 734 incomplete frames stay excluded. Both clips come from the same performer and adjacent frames are correlated.

| Paired drawings | Newly flagged for any harness issue | Previously flagged, now clear |
| --- | ---: | ---: |
| Original schedule, 8,606 | 0 | 96 |
| Additional 01_02, 44,395 | 3 | 52 |
| Additional 01_04, 49,829 | 4 | 982 |
| **All 102,830** | **7** | **1,130** |

The check reports changes to the whole-harness verdict. It skips recounting unrelated issues when the arm verdict cannot change that result. The next table gives actual counts for specific surfaces across all 102,830 comparisons.

| Overlap | Original | Wrist midpoint | Newly present | Cleared |
| --- | ---: | ---: | ---: | ---: |
| Hand or thumb against trunk | 917 | 0 | 0 | 917 |
| Hand or thumb against head or neck | 2,653 | 0 | 0 | 2,653 |
| Hand or thumb against shoulder strip | 984 | 0 | 0 | 984 |
| Hand or thumb against any checked harness surface | 1,442 | 112 | 52 | 1,382 |
| Forearm against any checked harness surface | 679 | 178 | 28 | 529 |

None of the extra frames added a forearm or hand overlap with the equipment blocks. The 106 extra frames with unusual wrist spans can be set aside without changing the seven additions or 1,034 clearances outside the original schedule. An unflagged wrist span does not guarantee tracking accuracy.

The [additional-frame comparison](../scripts/wrist_between.js) skips nonoverlapping bounding boxes before running the original surface tests. A second check runs the full-scene audit for each newly flagged pair at 28, 56 and 84 samples around the body and band rings. The panel grids stay unchanged. This is a numerical sensitivity check on a subset chosen for its failures.

**All seven midpoint cases still had a crossing at both finer resolutions.** Six involved the right forearm on the broad-hip build. Two crossed the right hip panel and four crossed the waist. The seventh involved the left thumb and hip panel on the larger-thigh build. In four of the seven cases, finer sampling also exposed a problem in the original drawing. Only three remained newly flagged relative to the original at all three resolutions. Those were frames 4266 and 4267 of 01_02 and frame 4067 of 01_04, all zero-based.

[Off-schedule results](../project/wrist-between.json) · [Individual cases](../project/wrist-cases.json)

Run `python -B -m scripts.wrist_between` and then `python -B -m scripts.wrist_cases` to reproduce the additional comparisons. Run `python -B -m unittest scripts.test_wrist_between` for the original schedule and counterexample checks.

## Reproduction

The [hand comparison](../scripts/hand_replay.py) verifies the original selection and group membership. The [wrist comparison](../scripts/wrist_replay.py) checks its original counts against the first run. Both retain aggregate results and median directions only. [Hand results](../project/hand-replay.json) · [Wrist results](../project/wrist-replay.json)

Use the [pose study dependencies](rig-replay.md) and the original recordings. Run `python -B -m scripts.hand_replay` before `python -B -m scripts.wrist_replay`. Run `node scripts/fit_preview.js --hands` to redraw the image. Tests include full-scene comparisons against the separated hand and forearm checks.

```powershell
node --test scripts/test_hand_replay.js scripts/test_wrist_replay.js
python -B -m unittest scripts.test_hand_coverage scripts.test_hand_replay
```
