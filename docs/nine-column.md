# Can stacking the front equipment give the arms enough room?

**None of the six stacks cleared the recorded motion.** We can also rule out sliding the same two round brake shapes up and down the middle of the torso within this drawing. The next question is whether moving them sideways can help.

[Dashboard](http://127.0.0.1:8765/#overview) | [Layout results](../project/nine-column.json) | [Height limits](../project/nine-height.json)

## Six placements

The [original split](nine-replay.md) had two brake boxes side by side above the battery. We kept all nine boxes, the six rear positions and the depth settings. We turned the battery in its plane to 152.4 mm wide by 76.2 mm tall, kept both 150 mm brake boxes upright and stacked the three with 3 mm gaps. The column occupies 382.2 mm vertically. Its bottom starts at 10 or 45 mm on the local torso axis. These are model coordinates.

| Battery | Bottom of stack (mm) | Reference crossings out of 221 | Crossings among 2,807 previously affected drawings | Static cases with remaining mass rearward out of 9 |
| --- | ---: | ---: | ---: | ---: |
| Below | 10 | 22 | 933 | 4 |
| Between | 10 | 22 | 929 | 4 |
| Above | 10 | 22 | 1,054 | 4 |
| Below | 45 | 0 | 617 | 4 |
| Between | 45 | 0 | 622 | 4 |
| Above | 45 | 0 | 798 | 5 |

The lower placements crossed the waist band. Even the raised stack with the battery below had 246 crossings in the first climb and 371 in the second. All available checks agreed on a crossing in those 617 drawings. We stopped at rejection. The other 100,023 recorded drawings could contain new conflicts. These counts cannot establish a reduction in the overall crossing rate.

The [mass assumptions](nine-groups.md) are unchanged. We recalculated the height of the equipment centre of mass, wall gap and equilibrium at full support for three shapes at each of 60, 90 and 120 kg wearer mass. The equipment allowance is a separate 30 kg. All six stacks balanced in nine cases with the remaining 3.69 kg of upper equipment centred or forward. Moving it rearward gave the last column above. The original split reproduced its 9, 9 and 5 results. The remaining mass still lacks a physical layout.

## Why fine tuning the height cannot solve this case

Consider only two filled round shapes 150 mm in diameter and 54.9 mm deep, facing forward, with both centres on the torso midline. Ignore the battery and any gap. Within heights 10 to 428.4 mm the centres can range from 85 to 353.4 mm. Even with independent forward shifts of 0 to 30 mm their depths overlap, so the centres need at least 150 mm of vertical separation.

We checked 133 previously affected instants from the first climb on the short virtual shape. In each of four separate checks (two waist estimates and two mesh resolutions), the arm and hand surfaces ruled out every fixed centre height from 188.65 through 353.4 mm. That leaves **less than 104 mm** of separation. The pair cannot fit even if adjusted for this particular shape before the climb.

For each arm or hand vertex, measure depth from the original inner face. Depths from 30.1 to 54.8 mm are interior throughout the shift. For lateral distance x less than 74.9 mm from the midline, a vertex at height y excludes every centre within sqrt(74.9 squared minus x squared) of y. The 0.1 mm inset avoids counting tangency. Clip each interval to the allowed range and merge overlapping intervals across time. A single interior vertex suffices to reject a placement. Missing vertices cannot establish clearance.

This result depends on the filled shapes, fixed orientation, midline and drawing limits. It leaves sideways offsets, different equipment and real geometry open. The recordings cover one performer mapped to virtual bodies. Loaded motion, real fit, adjustment while putting it on and human use remain unverified.

## Reproduction

Use the [recording environment](nine-clip.md) and fresh output paths. The [placement check](../scripts/nine_column.js) compares the filtered calculation to direct surface checks on all reference cases, both endpoints and every 32nd drawing in each batch. The [driver](../scripts/nine_column.py) verifies original crossings on selected drawings. The [balance calculation](../scripts/nine_column_report.py) also reproduces the original equilibrium solutions. The [height check](../scripts/nine_height.py) confirms that merging the two independent waist results gives the original pooled interval.

```sh
python -B -m scripts.nine_column_report --output tmp/column-check.json
python -B -m scripts.nine_height --output tmp/height-check.json
node --test scripts/test_nine_column.js
python -B -m unittest scripts.test_nine_column
```

Compare the outputs to the two linked JSON files. The height check uses the committed column report.
