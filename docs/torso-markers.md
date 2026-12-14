# Which markers should drive the moving torso?

**Keep the shoulders as the reference. Retain the chest estimate to find drawings that depend on the choice.** The shoulder model came closer to two other back markers in both clips. The chest model came closer to the front point, where errors were larger for both models. Changing the direction estimate introduced 46 harness issues and cleared 24. The earlier concern about the distance between the waist and chest remains under either interpretation.

[Compare the two recordings](http://127.0.0.1:8765/#torso). The dashboard separates prediction errors for the recorded performer from geometric checks on 13 synthetic builds. Neither resolves how a physical harness moves against a person.

## Test against points left out of the torso estimate

We used STRN, T10 and RBAC only for checking. For each marker we learned its average position relative to the estimated torso in one clip. We used that position and the torso orientations in the other clip to predict the marker there. Then we reversed the clips. The table shows median Euclidean error in millimetres among the 313 and 349 paired observations. The pelvis model keeps the point fixed relative to the waist.

| Test point | Clip | Pelvis | Shoulders | Chest |
|---|---|---:|---:|---:|
| Mid back (T10) | 01_02 | 48.3 | 18.5 | 23.9 |
| Mid back (T10) | 01_04 | 43.9 | 15.4 | 20.3 |
| Right back (RBAC) | 01_02 | 81.7 | 18.3 | 24.9 |
| Right back (RBAC) | 01_04 | 78.0 | 15.8 | 30.2 |
| Front (STRN) | 01_02 | 69.0 | 35.2 | 29.7 |
| Front (STRN) | 01_04 | 94.0 | 69.2 | 64.9 |

The ordering also held with a coordinate median instead of a mean in training. Treat the front result cautiously. In the first clip the 5th to 95th percentile distance between STRN and T10 spanned 226 to 474 mm, compared with 238 to 267 mm between C7 and T10. The second clip had STRN to T10 distances of 128 to 242 mm over the same percentiles. The check cannot separate marker movement, tracking errors and body movement. All available observations remain in the analysis.

[Prediction code](../scripts/torso_holdout.py) and [errors](../project/torso-holdout.json) · [Distance check](../scripts/torso_distance.py) and [results](../project/torso-distance.json)

## What changes in the drawings?

The [comparison](../scripts/torso_markers.py) uses the [original pelvic frame](rig-poses.md). The shoulder model points up to the midpoint of the shoulder markers. The alternative points up to the midpoint of CLAV and C7. Both use the shoulder line to set the transverse axis after removing its component along up. Each pose keeps its original arm and leg directions. Arm origins follow the new torso orientation.

The third comparison removes a fixed rotation, estimated from the mean relative orientation on the other clip. This checks whether a constant disagreement between the two frames accounts for the result. A fixed rotation cancels when fitting and predicting a marker in the same rotated basis, so this is only a separate check for the mannequin.

| Torso reference | Harness issues | Added | Cleared | Worst edge change | Worst after respacing | Largest front distance ratio | Largest back distance ratio |
|---|---:|---:|---:|---:|---:|---:|---:|
| Shoulders | 591 | 0 | 0 | 100.54% | 57.51% | 2.12 | 1.59 |
| Chest | 613 | 46 | 24 | 89.90% | 53.99% | 2.00 | 1.53 |
| Chest with offset removed | 636 | 71 | 26 | 83.38% | 51.92% | 2.01 | 1.56 |

A ratio compares the longest and shortest straight distances between the same two panel endpoints on the same build. The largest ratios occurred on the shorter example throughout. The widest front range changed from right to left. The back range stayed on the right. Across all 8,606 drawings the virtual equipment had zero detected overlaps under Turn only. Harness issues and equipment checks use the original mesh. [Respacing](panel-motion.md) only contributes the additional edge score here.

The chest estimate lowered the worst edge change but raised the 95th percentile from 48.60% to 54.00%. The waist featured in 32 of the 46 newly flagged drawings. The offset comparison still had 44 new waist flags. These counts can overlap with other problems on the same drawing. Next check the connections between the bands and panels directly.

## Sample checks

The [recording schedule](rig-replay.md) kept 662 of 722 planned times. One scheduled CLAV observation was missing in clip 01_02. The shoulders and C7 were complete at scheduled times. The original complete-marker rule still excluded 60 observations overall. Both clips show one performer. The second clip is a check on another movement sequence from that performer.

| Clip | Median frame disagreement | With offset removed | 95th percentile | With offset removed |
|---|---:|---:|---:|---:|
| 01_02 | 3.77° | 2.39° | 7.72° | 6.70° |
| 01_04 | 3.41° | 2.72° | 6.83° | 7.32° |

The second clip shows why a smaller median alone is insufficient. The [worker](../scripts/torso_markers.js) verifies the archived control by build and clip and publishes only [aggregate results](../project/torso-markers.json). With local recordings, NumPy and ezc3d available, use fresh output paths. The last two commands run tests, with recording-dependent checks skipped when inputs are unavailable.

```text
python -B -m scripts.torso_markers tmp/torso-repeat.json
python -B -m scripts.torso_holdout tmp/held-out-repeat.json
python -B -m scripts.torso_distance tmp/distances-repeat.json
python -B -m unittest scripts.test_torso_markers scripts.test_torso_holdout
node --test scripts/test_torso_markers.js
```
