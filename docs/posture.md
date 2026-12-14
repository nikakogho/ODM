# Can changing posture balance the rear boxes?

**The rear layout fails the 60–120 kg goal in this model.** Letting both body segments turn still leaves a turning moment that the wall cannot balance. The side layout balanced at rest but left too little room for the arms. Keep the weight close to the body in the next comparison and test smaller or divided volumes.

[Compare the two drawings](http://127.0.0.1:8765/#carried) · [Earlier starting tests](spatial-start.md) · [Mass estimates](segment-results.md)

## What we found

| Position of the 35.34 kg group | Balance at rest | Space |
|---|---|---|
| Behind the torso, moves with the upper body | Ruled out at all seven masses, even giving the wall contacts more freedom | Some earlier drawings cleared the body |
| Behind the torso, moves with the pelvis | Ruled out at all seven masses with the original adjustment range. Even with arbitrary contact rotation, the 60 kg case still fails the 10% contact rule | The same standing position as the torso layout |
| At the sides, moves with the pelvis | Found a static solution in all 182 comparisons | The better of two box orientations still overlapped the body or harness in 204 of 221 drawings |

The seven wearer masses run from 60 to 120 kg in 10 kg steps. Equipment stays at the earlier 62.143 kg estimate. The lower segment carries 55% of person mass and all gear outside the boxes. Both rear and side cases use the same support endpoints and per-mass line lengths. We tested a symmetric model moving in the pitch plane. It cannot answer questions about the actual wearer's balance, structural strength or suitability for use.

### Rear boxes

We relaxed the old fixed starting pose. Both body segments could rotate, and the body could move vertically and toward or away from the wall. We kept the original virtual wall contact spacing and allowed its midpoint to move within 16 mm of the original reference, covering all seven centred adjustments. The allowed lower rotation is the existing ±0.2 rad relative to the archived orientation. The upper joint can pass its soft limit with the original extra stiffness.

The [upper-body calculation](../project/posture-bounds.json) covers all 13 standing examples, two estimates of joint position, all 4,224 previous packing variants, and 0–28 mm of extra rear displacement. We used the entire range of heights and depths independently, including combinations outside the recorded packings. Even letting the pair turn freely and assigning all wall force to the lower contact leaves at least 27.03 N·m of unmatched pitch moment under these assumptions.

For [pelvis motion](../project/posture-pelvis.json) we kept the height and depth of each individual packing together. We required each contact to carry at least 10% of the wall force. With the original ±0.02 rad adjustment range, the smallest remaining imbalance bound is 26.40 N·m. Allowing any pair rotation still gives a deficit of at least 3.20 N·m at 60 kg, even at zero extra displacement. Moving the boxes farther back only worsens that pitch bound. At some larger masses this more permissive test is inconclusive. A positive ceiling on a residual cannot establish a solution.

### Side boxes

We kept the original side drawing's inner face and bottom height, enlarged each box to the same volume as the rear comparison and gave each half the estimated group mass. The centre of this uniform pair is identical in both orientations. We used the actual centred contact pair for each wearer mass, with no extra adjustment. At each of the 13 example shapes we aligned the joint to the hip midpoint and then to the waist centre. These are two coordinate assumptions, independent of wearer mass.

* The [182 solutions](../project/posture-side.json) put at least 15.19% of the wall force on each contact. We checked the original unilateral contact law and reconstructed all forces and moments about the joint. No solution went beyond the joint soft limit.
* All 182 had positive [local potential curvature](../project/posture-stiffness.json) with taut lines and both contacts loaded. We checked the analytic derivatives against finite differences. This is a local result for four coordinates with fixed line lengths. Contact loss, sideways motion, twisting and climbing remain untested.
* The separate space check used 13 shapes, each standing and in 16 recorded poses. In the orientation with less front-to-back depth, 204 drawings had an overlap, 127 involving an arm or forearm. Turning the boxes 90 degrees increased total overlaps to 221. Both orientations had an overlap on all 13 standing examples. These are mesh intersections in posed drawings. The static solver does not enforce them.

## How the static check works

The [seven centred controls](../project/posture-controls.json) were rebuilt before solving. The three previously recorded cases reproduced their starting state and wall adjustment hashes. The new [static solver](../scripts/posture_balance.py) recovered all seven controls within 0.00011 rad, 0.004 mm in lower position and 0.00018 in minimum force share. It uses the loaded line endpoint from the simulation. Using the nominal receiver centre instead changes the direction of the line.

Let W be total weight, N the total wall reaction, H the vertical distance to the line endpoint and D the forward distance. The symmetric line forces give N/W = D/H. With both contacts active, the midpoint compression is N/K for total wall stiffness K. If h is the forward distance before compression, D = h H/(H + W/K). Combining this with the elastic line law leaves one monotone vertical force equation on the taut branch. For a chosen lower angle we solve upper joint balance separately and then check the total moment. The two contact depths determine their force difference.

The exclusion checks cover intervals between angles. They use the following conservative bounds.

1. Both contacts touch the wall. This bounds forward distance using the contact midpoint, even before subtracting compression. The loaded line is longer than its rest length, which gives a lower bound on H and an upper bound on N. The resulting forces are below the per-contact saturation cap.
2. For the upper-body case, the maximum upper gravity moment uses the forwardmost possible centre and the most favourable height for the sign of the angle. Its slope is below the original pitch stiffness. Outside the ±1.2 rad upper window the spring already dominates the largest possible gravity moment on the principal rotation branch. The envelope therefore has one root for each lower angle, increasing with that angle.
3. Across each of 400 lower-angle intervals we bound upper torque using the envelope root at the right endpoint and the lower angle at the left. A rotated coordinate changes at most by its radius times the angle change. We use this allowance for the remaining moment arms. In the pelvis case the group's depth projection increases over the allowed angles, so its right endpoint is the most favourable. The calculation keeps each packing's height and depth paired.
4. We maximize the possible restoring moment across the intervals and add 0.0001 N·m before rounding upward. A negative upper bound rules out zero in this model. These are floating-point engineering bounds. They carry no allowance for physical uncertainty outside the stated input ranges.

[Upper bound code](../scripts/posture_bounds.py) · [Pelvis comparison](../scripts/posture_pelvis.py) · [Side positions](../scripts/posture_side.js) · [Independent checks](../scripts/posture_side.py) · [Potential energy](../scripts/posture_stiffness.py)

## Reproduction

Use fresh paths. Downstream reports check the tracked versions of upstream results. The control run includes the original four-second virtual preparation. No ascent was run.

```sh
python -B -m scripts.posture_controls --output tmp/new-controls.json
python -B -m scripts.posture_bounds --output tmp/new-bounds.json
python -B -m scripts.posture_pelvis --output tmp/new-pelvis.json
python -B -m scripts.posture_side --output tmp/new-side.json
python -B -m scripts.posture_stiffness --output tmp/new-curvature.json
python -B -m unittest scripts.test_posture
node --test scripts/test_posture.js
```
