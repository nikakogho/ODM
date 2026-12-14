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

**Decision.** Keep the main viewer on the original geometry while the midpoint is independently checked on the unsampled frames. The hand-only study was planned. The midpoint was explored after seeing that result. All earlier counts stay attached to the original control.

## Reproduction

The [hand comparison](../scripts/hand_replay.py) verifies the original selection and group membership. The [wrist comparison](../scripts/wrist_replay.py) checks its original counts against the first run. Both retain aggregate results and median directions only. [Hand results](../project/hand-replay.json) · [Wrist results](../project/wrist-replay.json)

Use the [pose study dependencies](rig-replay.md) and the original recordings. Run `python -B -m scripts.hand_replay` before `python -B -m scripts.wrist_replay`. Run `node scripts/fit_preview.js --hands` to redraw the image. Tests include full-scene comparisons against the separated hand and forearm checks.

```powershell
node --test scripts/test_hand_replay.js scripts/test_wrist_replay.js
python -B -m unittest scripts.test_hand_coverage scripts.test_hand_replay
```
