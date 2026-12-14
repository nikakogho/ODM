# Why the shoulder choice is on hold

**The mannequin's head already cuts into its torso on 12 of the 14 builds that changed settings.** Neither of the other two ways of positioning the head fixed this across the survey. Keep the main drawing unchanged. The [follow-up](head-motion.md) compares head shape, upper torso height and movement before revisiting the shoulder settings.

[Try the tilt control](http://127.0.0.1:8765/#choice). This is a synthetic illustration using the middle example with 7% less shoulder width and 13% less back length. The initial setting stays fixed as the head tilts about the lower assumed pivot. Red marks strip crossings, including hidden faces. It does not mark head and torso overlap. The table uses the recorded sample and stays fixed.

## Where the problem begins

The [survey model](rig-profiles.md) sets shoulder height from a difference of vertical heights above the navel. It uses back waist length for the vertical position of the neck. The head is a stack of rings of fixed size relative to stature. The [standing check](../project/head-height.json) repeats every one of the 5,428 builds in the 60–120 kg sample with only the reference for the head and neck changed.

| Reference for head and neck | Head crosses torso | Neck rows out of order or level | Longer strip crosses head or neck | Switch to shorter | Of original 14 still switching |
| --- | ---: | ---: | ---: | ---: | ---: |
| Back waist length | 210 | 7 | 39 | 14 | 14 |
| Cervicale height minus navel height | 411 | 1 | 29 | 12 | 2 |
| Align model crown with stature above the navel | 1,110 | 18 | 60 | 41 | 4 |

Using vertical landmarks reduced the median absolute mismatch at the crown from 23.32 to 10.16 mm in model coordinates converted to survey units. The second row cleared 76 head and torso intersections but added 277 others. The third row matches the crown by construction. All three torso overlap totals repeated with twice as many points per ring. A crossing is a triangle intersection. It can miss containment and does not quantify pressure, penetration depth or physical fit.

The torso ends at shoulder height plus 22 drawing units. The lowest head ring sits three units above the neck reference. Those surfaces can intersect even if all neck rows ascend. We checked the head against the trunk separately because the neck deliberately extends inside the head. Next compare varying the head's extent between the measured heights and varying the upper trunk outline independently. Reserve head circumference as a separate check.

## Why the apparent gain at rest is misleading

The [earlier two-setting rule](shoulder-front.md) selected the shorter curve if it removed a head or neck crossing while standing. We added intermediate options by blending the two differing rows on both strips. Among settings clear at rest, choose the one closest to the longer curve. Keep the original when none clear. Freeze the decision from the 28-point model for every subsequent check, including the 56-point model.

The [standing screen](../project/choice-survey.json) tried all five positions on every build. From shortest to longest, 25, 27, 28, 32 and 39 builds were flagged. No intermediate setting cleared any of the 25 blocked at both ends. Two, three and five settings all switched the same 14 builds. At finer resolution, the respective totals with settings frozen were 28, 28 and 30. Five settings lost clearance for two of the switched builds.

We then [replayed those 14 builds](../project/choice-motion.json) across 662 sampled times from [two clips of one performer](rig-replay.md). These are paired comparisons on a selected group. The other builds would retain the same curve. The model includes the same curved belt, panels and equipment blocks. The counts below cover shoulder strips only. A drawing counts once for any crossing with either arm, forearm, hand or thumb, regardless of simultaneous head conflicts.

| Available settings | Arm or hand, original wrist | Wrist midpoint | Finer model, original wrist | Finer model, midpoint |
| --- | ---: | ---: | ---: | ---: |
| Longer only | 101 | 1 | 101 | 1 |
| Two | 604 | 503 | 611 | 510 |
| Three | 248 | 147 | 251 | 150 |
| Five | 209 | 108 | 212 | 111 |

Each column uses 9,268 drawings. In the first column the two settings added 503 drawings and cleared none. Three settings used the midpoint curve on 11 builds and the shortest on three. Compared with two, that cleared 356 drawings and added no new limb pairs. The two clips contributed 17 and 587 flags with two settings, versus 3 and 245 with three. No strip folds, strip-to-strip, other primary band, panel or equipment crossings were recorded in these comparisons. The main replay holds the head rigid relative to the torso. Clearing it at rest therefore repeats by construction.

## Letting the head move

The [head rotation check](../project/head-turn.json) keeps the exact replay clock. Of 313 and 349 times, 247 and 261 had all four head markers. We retained 202 and 249 with all six pair distances within 10% of the corresponding median of the other clip. This is a sensitivity filter. The report keeps results for all 508 complete times too. No gaps were filled.

The left-to-right and back-to-front marker directions define a head frame relative to the shoulder frame. The reference is the closest rotation to the mean frame from the other clip's consistent samples. There is no measured neutral orientation. Rotate the drawn head about either of two centreline points at the height of its lowest ring or the top neck ring. The torso, neck and strips stay fixed. Neither pivot is an anatomical estimate. Translation and independent neck motion are missing.

| Three settings, 6,314 drawings | Head crosses strip | Also crosses torso | Strip crossing without torso crossing |
| --- | ---: | ---: | ---: |
| Lower pivot | 4,690 | 4,512 | 178 |
| Upper pivot | 4,065 | 3,964 | 101 |
| Lower, finer model | 4,724 | 4,532 | 192 |
| Upper, finer model | 4,103 | 3,991 | 112 |

With a rigid head there were zero head or neck crossings with the three-setting choice. At the lower pivot the clips contributed 2,294 and 2,396 head crossings. At the upper pivot they contributed 2,115 and 1,950. Including all complete times gave 5,341 and 4,705 crossings respectively out of 7,112. The [separate control](../project/head-control.json) retained every overlap. On the original 13 synthetic examples the head never crossed the standing torso and crossed a strip in only 7 or 0 of 5,863 moving drawings with the standing choices. These examples missed the problem seen on the selected builds.

Three settings remain useful as a comparison because they reduce the extra arm conflicts without the two additional failures of five on the finer grid. The geometry and repeated, correlated poses make these counts unsuitable for estimating real-world rates or deciding a physical adjustment.

## Repeat

Use the same [local motion inputs](rig-replay.md) and pinned survey as the prior studies. Run from the repository root with fresh output paths. Later checks compare against the checked-in reports. Only aggregate results and source hashes are saved.

```text
python -B -m scripts.choice_motion --output tmp/choice-motion-repeat.json
python -B -m scripts.choice_survey --output tmp/choice-survey-repeat.json
python -B -m scripts.head_turn --output tmp/head-turn-repeat.json
python -B -m scripts.head_control --output tmp/head-control-repeat.json
python -B -m scripts.head_height --output tmp/head-height-repeat.json
node --test scripts/test_choice_motion.js
```
