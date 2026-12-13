# Does each thigh need its own sideways motion?

**Keep the two legs independent in the next model.** On two recordings of one climber, the sideways position of each knee was a better predictor of the corresponding thigh marker than the average spread of both knees. This holds on both sides, in both transfers and for both reference axes.

## Recorded motion

The source is the [CMU Graphics Lab Motion Capture Database](https://mocap.cs.cmu.edu/), created with funding from NSF EIA-0196217. The [KIT catalogue](https://motion-database.humanoids.kit.edu/details/motions/991/?listpage=1) identifies [01_02](https://mocap.cs.cmu.edu/subjects/01/01_02.c3d) and [01_04](https://mocap.cs.cmu.edu/subjects/01/01_04.c3d) as 120 Hz playground climbs. The files are external. Only aggregates and checksums are stored here.

We used 3,733 of 4,346 frames from the first recording and 4,182 of 4,298 from the second. Each usable frame has all seven required markers. We excluded missing points and ignored numbered duplicates. The second recording triggered an analogue-rate metadata error in the first parser. We read only the three-dimensional point coordinates with ezc3d and checked both frame rates, units, labels and file hashes. No analogue data were used.

The primary axis runs from the left to the right back waist marker. The second removes its component along the right back-to-front waist vector. The origin is midway between the back markers. We project left and right knee and thigh markers on this axis, reversing the sign on the left so outward is positive for both. These are marker positions. They are influenced by the chosen reference frame and skin movement. They are not joint angles.

### Error predicting thigh marker positions in the other recording

Values are pooled root mean square errors in millimetres. We fit once on the other clip and use its coefficients unchanged. The fixed baseline predicts separate training means. Shared spread allows separate slopes and offsets from the mean knee projection. Independent uses the same side's knee instead. The opposite-side control uses the other knee.

| Axis | Test clip | Fixed | Shared spread | Independent | Opposite side |
| --- | --- | ---: | ---: | ---: | ---: |
| Back waist | 01_02 | 26.61 | 24.01 | 4.80 | 16.72 |
| Back waist | 01_04 | 26.52 | 25.37 | 3.90 | 15.77 |
| Adjusted | 01_02 | 33.14 | 24.85 | 5.36 | 22.93 |
| Adjusted | 01_04 | 31.21 | 23.99 | 4.88 | 22.75 |

The [plan](../work/body-lateral-v1/protocol.json) was written after inspecting marker distributions. The [scores](../project/body-lateral.json) are descriptive. Frames are correlated and both clips share a participant and marker arrangement. This says nothing about a universal fit tolerance.

## Change one assumption in the drawing

Use **Separate** on [Overview](http://127.0.0.1:8765/#overview) to compare three knee directions. Each leg turns in its own pitched frame as it lifts. The extra rotation grows linearly up to a 72 degree forward swing. The comparison uses an illustrative maximum of 10 degrees in either direction. The recordings motivated the extra movement. No pose or angle was copied from them.

| Overlap or touch in 714 samples per direction | Inward | Straight | Outward |
| --- | ---: | ---: | ---: |
| Thigh band against the opposite leg | 435 | 245 | 130 |
| One thigh band against the other | 459 | 314 | 186 |
| Upper legs, including the parts inside the pelvis | 612 | 612 | 612 |
| Upper legs, excluding the two highest strips | 309 | 197 | 112 |
| Chest and both thigh bands against their own regions | 0 | 0 | 0 |
| Thigh band against same-side arm or hand | 0 | 0 | 0 |

The [per-frame flags](../project/body-step.json) cover seven builds, 101 motion samples and the extra bend. The sequence includes identical standing frames. Counts are descriptive and cannot be interpreted as probabilities. Clipping away the top strips is a diagnostic check. It changes the answer, so leg overlap in the drawing is unreliable. The dashboard reports the band relationships for the chosen pose. End caps, other interactions, forces and complete containment are outside this check.

The [shape uncertainty](body-sections.md) remains. The recorded climber has no matched body contours or instrumented harness in this analysis. The model cannot tell which motions a real fitting would allow or what pressure occurs.

## Reproduction

Use NumPy and ezc3d 1.7.3 for the recorded points, with curl on the path. The Python script verifies both files before decoding. Use Node 22 or newer for the pose check.

~~~sh
python -B -m scripts.body_lateral
python -B -m unittest scripts.test_body_lateral
node scripts/body_step.js
node --test scripts/test_body_step.js
~~~
