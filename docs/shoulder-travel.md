# Can one shoulder model follow low and raised arms?

**Keep the fixed shoulders as a baseline. Check the waist route across the wider movement set next.** Moving the shoulders helped some low reaches. It made the wrist prediction worse throughout the disputed raised-elbow group. The one version that removed every shoulder line crossing lost that advantage when trained on a different part of the recording.

[Dashboard comparison](http://127.0.0.1:8765/#overview) | [Results](../project/shoulder-travel.json) | [Previous reach replay](reach-paths.md)

## Test against unseen marker positions

The two playground climbs come from one person in the [CMU Graphics Lab Motion Capture Database](https://mocap.cs.cmu.edu/), funded by NSF EIA-0196217. After requiring complete inputs, we used 3,723 of 4,346 frames from 01_02 and 4,161 of 4,298 from 01_04. We trained on one clip and tested on the other, then reversed the split.

The shoulder markers really do move relative to one another. In 01_04 their median separation was 333 mm with both wrists low, 267 mm with both raised and 224 mm in the 304-frame elbows-high group. These are marker distances. They cannot directly replace the shoulder dimensions in the [13 drawings](rig-profiles.md).

Median position error in mm, using the chest to orient the trunk. Each frame contributes two arms.

| Test movement | Frames | Fixed shoulder | Moving shoulder | Fixed model wrist | Moving model wrist |
|---|---:|---:|---:|---:|---:|
| 01_02, all | 3,723 | 29.85 | 26.15 | 44.88 | 40.99 |
| 01_04, all | 4,161 | 38.94 | 32.17 | 42.98 | 46.14 |
| 01_04, both wrists low | 2,562 | 29.03 | 27.00 | 39.26 | 37.60 |
| 01_04, both raised | 1,325 | 50.43 | 38.18 | 57.69 | 85.08 |
| 01_04, elbows high | 304 | 47.26 | 42.69 | 130.34 | 138.54 |
| Same elbows, trained elsewhere in 01_04 | 304 | 58.69 | 43.06 | 126.33 | 142.55 |

The first clip contains **no** frames with both wrists raised. For the last row we trained on 3,377 frames in the second clip, including 541 with both wrists raised. We excluded the elbows-high group and every frame within one second of it. Neither split improved the wrist estimate on any of the 608 elbows-high arm observations. Using the back for orientation gave the same direction of change, with median wrist error increasing from 144 to 194 mm across clips.

### How the comparison works

- Both trunk references use the C7 to T10 axis, with the positive direction toward C7. The chest reference gets forward from CLAV and C7. The back reference gets right from RBAC and C7. Both use the midpoint of C7 and CLAV as the origin. No shoulder or wrist marker sets those axes.
- For each side, the fixed offset is the training mean shoulder position in trunk coordinates. A linear fit predicts that position from the upper arm marker to elbow direction. We normalise the prediction to the length of the fixed offset so it moves on a sphere. The same trained upper arm and forearm direction fits and median segment lengths extend both models to the wrist. On the test clip the inputs are trunk markers and directions from UPA to ELB and ELB to FRM. The wrist target is the WRA and WRB midpoint. Shoulder and wrist targets are only used for scoring, group labels and a separate diagnostic.
- The diagnostic deliberately supplies the true test segment directions to both models. With those directions, the median elbows-high wrist errors for the chest reference were 78 and 81 mm across clips, 97 and 93 mm within the second clip. This isolates part of the error due to predicting arm directions. It cannot serve as an independent prediction. Error arrays in the results contain the 10th, 50th and 90th percentiles.

## What changes on the drawings?

We applied just the predicted rotation from fixed to moving shoulder to each drawing's lateral shoulder offset, preserving its length. The arm, forearm, hand and thumb move together at the shoulder. We retained the [recorded segment and hand directions](reach-paths.md) and the drawing's existing torso orientation. The shoulder line still starts on the torso strip. This is a sensitivity check using observed movement. It is separate from the prediction test above.

| Shoulder model | 60 kg start, crossings in 335 scenes | 120 kg start, crossings in 451 scenes |
|---|---:|---:|
| Fixed | 75 | 135 |
| Chest, trained on other climb | 106 | 178 |
| Chest, trained within climb | 284 | 402 |
| Back, trained on other climb | 0 | 0 |
| Back, trained within climb | 335 | 450 |

**The waist route had no crossings in this group.** It still has [conflicts in other poses](torso-routes.md). Both starts retain the 40 kg equipment assumption from the motion model. They do not assign body mass to the recorded person or the drawings.

- Each start had 3,952 possible build-frame pairs. After requiring the previous marker checks and a common wall filter across all five models, only 11 profiles and 75 or 84 frames contributed. Changing the models changes which drawings survive. For fixed versus chest alone, the matched counts were 320 versus 327 of 714 scenes and 447 versus 470 of 858. The report includes the unfiltered, individually filtered, paired and common sets. Counts across frames and builds are correlated.
- We used the same finite line and support versus body triangle test as before. Doubling circumference sampling from 32 to 64 changed each matched crossing count by at most one. No sampled forearm, hand or thumb vertex entered the interpolated elliptical trunk, neck or head sections in the common scenes. In **68 and 122** scenes the back model trained on the other climb lacked a sampled upper-arm vertex inside the trunk on at least one side. The virtual pivot remains connected mathematically. The drawn surfaces may separate. This limited vertex check cannot confirm joint contact or detect every body intersection.
- The sensitivity to training movement and dependence on one subject rule out choosing a shoulder path on this evidence. End shoulder tuning here. The next comparison should locate the first recurring obstruction on the waist path beyond raised reaches, including adjustment at donning. No test here assesses line thickness, strength, equipment space, motion under load or human use.

## Reproduce

Use the verified recordings and quiet traces from the [reach study](reach-paths.md), Python with NumPy and ezc3d, and Node.js. Use fresh output paths. The offline tests need no recordings.

```sh
python -B -m scripts.shoulder_travel --original tmp/new-roll --raised tmp/new-raised --output tmp/new-travel.json
python -B -m scripts.shoulder_travel --original tmp/new-roll --raised tmp/new-raised --resolution 64 --output tmp/new-travel-fine.json
node scripts/test_shoulder_travel.js
python -B -m unittest scripts.test_shoulder_travel desk.test_server
```
