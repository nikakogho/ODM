# What survives all 15 waist movements?

**18 drawings already showed a problem before we moved the waist. All 18 still had an issue under every combination.** A quarter rise added one persistent case. A half rise added six. We are ending this comparison and checking the mannequin itself before changing the harness drawing again.

We combined the five [directions](waist-axis.md) and three [tilts](waist-tilt.md) on each of 208 build and pose pairs. Two imposed rises produced 6,240 shifted drawings. Each row below counts pairs with a problem in **all 15 choices** at the specified rise. The same pose supplies the original comparison with no waist movement.

| Problem in a drawing | Original | Quarter rise | Half rise |
| --- | ---: | ---: | ---: |
| Waist crosses body | 1 | 1 | 1 |
| Any harness issue | 18 | 19 | 21 |
| Equipment overlap | 0 | 0 | 0 |
| Harness or equipment | 18 | 19 | 24 |
| Either, previously clear | 0 | 1 | 6 |

At half rise three extra cases always had some problem even though each part could be clear under a different choice. No single movement cleared both in those cases. Conversely, a clear waist alone hid other issues. For example, in the right step, half tilt with equal direction weights cleared the waist for all 13 builds but all 13 had a harness issue.

## Check the mannequin before changing the shoulder strip

In the original 18, the left shoulder strip crossed the mannequin in all 13 builds in the bent-left-elbow pose. In the short build the waist crossed too. Three other original drawings had a right thigh band crossing during a right step. Two had a problem in the forward lean. The [arm width comparison](rig-arms.md) already showed that changing mannequin proportions can affect the result.

In that bent-elbow pose the left hand and thumb crossed the shoulder strip on all 13 builds. **The thumb also crossed the mannequin's own trunk on all 13 builds.** The hand crossed the trunk on nine. Doubling surface resolution from 28 to 56 reproduced both counts. This is a flaw in the drawn pose that makes the shoulder result hard to interpret. The counted failures remain visible. Run `node --test scripts/test_waist_hand.js` to repeat the [surface check](../scripts/test_waist_hand.js).

The [mannequin](../desk/rig-model.js) places the hand and thumb in the forearm frame. The [current pose extractor](../scripts/rig_poses.py) ends at one wrist marker. The next comparison should check whether sufficient second wrist and finger marker observations exist to represent hand direction independently.

The six added half-rise cases cover three right steps, a left tuck, a right reach and a right turn. No single harness surface crossed the body in every choice for any of those six. The [case list](../project/waist-joint.json) stores build and pose labels from the synthetic library. A persistent flag does not require an identical failure mechanism.

This is a lower bound over a small grid of assumptions. Both rises are hypothetical. Choosing a different movement for each drawing is a diagnostic and cannot establish that it occurs. These results do not measure comfort, load or motion on people.

Run `node scripts/waist_joint.js` for the [full comparison](../scripts/waist_joint.js). Run `node --test scripts/test_waist_joint.js` to check earlier results, preserve cases with changing failure types and replay the 390 shifted right-step drawings.
