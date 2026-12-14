# The wall contacts restrict hip movement

**Keep the four-point model for an assisted climb with the hips facing the wall.** It passed the [motion comparison](wide-contact.md) in that posture. A frame that follows the pelvis through the recorded playground climbs needs much more movement at the wall. Straight connections to the frame also cross the arms, even in some poses with the pelvis held square.

[Dashboard](http://127.0.0.1:8765/#overview) | [Results](../project/contact-fit.json) | [Body drawings](rig-profiles.md) | [Recording source and limitations](shoulder-travel.md)

## How much can the pelvis turn?

Imagine a rectangle pressed against a wall. Turning it moves one edge away from the wall while the other edge presses in. Moving the whole rectangle closer changes all four distances equally. It cannot cancel that difference. We compared the four simulated contact points with the pelvis motion in two playground climbs by one person.

| Virtual wearer | Deepest compression seen in simulation | Minimum required spread in any recorded second | With seven-frame smoothing |
|---|---|---|---|
| 60 kg | 4.25 mm | At least 19.64 mm | At least 18.84 mm |
| 120 kg | 6.59 mm | At least 19.65 mm | At least 18.84 mm |

The recorded motion is the same at both weights. The contact locations differ slightly. Every one of the 6,243 overlapping one-second windows fell outside the corresponding simulation benchmark. Smoothing the frame normals before testing left 6,177 windows and the same conclusion. These are repeated observations, not independent participants. The largest compression seen in a simulation is a comparison value. No physical travel limit has been established.

### Checking the geometry independently of the wall placement

The four uncompressed tips form a rectangle. We used the actual plane of those tips, including the different depths of the two rows. We attached it rigidly to the virtual pelvis and rotated its normal using the recorded waist markers. Each window may choose its own fixed wall orientation and any translation at each frame.

For width W and height H, the difference between the deepest and shallowest point is W times the absolute lateral component of the wall normal plus H times its absolute vertical component in the rectangle's axes. This is at least the shorter side times the sine of the acute angle between the two planes.

For any two rectangle normals a and b, at least one must be at least half their unoriented angular separation away from a fixed wall normal. A necessary spread is therefore

```text
min(W, H) * sqrt((1 - abs(a dot b)) / 2)
```

We take the largest such lower bound across all pairs of 121 contiguous frames at 120 Hz. We never join separate clips or span missing frames. Using the same calculation at 50 Hz on all twelve simulated climbs gave a largest bound below 0.28 mm. That small value reflects how little the simulated rectangle turned. Passing this geometric check alone cannot establish contact forces.

## What crosses the body if we hold the hips square?

We placed the four contacts against the starting wall and moved the limbs and torso relative to the pelvis. This deliberately removes the recorded tilt of the pelvis. We projected the tips to the wall and checked thin straight lines to them. We tested each of 7,768 poses on 13 synthetic body shapes. The two wearer weights select the starting geometry independently of body shape.

| Drawings | 60 kg start | 120 kg start |
|---|---|---|
| Total per start | 100,984 | 100,984 |
| Body stayed on the near side of the wall in all three shoulder models | 45,626 | 47,468 |
| Upper pull point to upper wall contact crossed an arm | 1,410 | 1,515 |
| Upper pull point to lower wall contact crossed an arm | 424 | 402 |
| Side of belt to lower wall contact crossed an arm | 17,847 | 17,978 |

The crossing counts use only the drawings where the body cleared the wall. They overlap. We count a drawing once if either side crosses in any shoulder model. The upper connection crossed in **all three** shoulder models in 703 and 790 drawings. The lower connection from the upper pull point crossed on all 13 shapes in at least one pose. Doubling the mesh resolution gave 1,411 and 1,516 upper crossings and 425 and 402 lower crossings. A vertical segment exactly on the wall necessarily misses a body that stays in front of it. That result offers no room for real thickness.

All 13 standing controls cleared the wall and the links. Of 208 separate synthetic pose and shape combinations, only 75 and 83 cleared the wall. Neither of the two stepping poses cleared it on any shape. This does not establish which movements an assisted ascent requires.

## How much of the earlier replay could be compared?

We preserved the earlier wall directions for frames with an existing [waist registration](waist-route.md), shifting the starting wall distance by the change in the reference pose. Of 7,768 frames, 1,693 and 1,764 had a registration. The remaining 6,075 and 6,004 were unavailable for this comparison. Of the registered drawings 15,389 and 16,124 cleared the body check. No registered frame put all four points within the observed compression range. Translating the wall alone could bring one frame per start into range. The independent one-second test above avoids relying on those registrations.

The original waist reference defines the drawing axes. We transformed the four local tips and the two line pull points through that same reference. We recovered the [earlier pull locations](high-paths.md) and checked all four projected depths against the saved simulated body states. The body drawings and the dynamic model remain separate. Other body surfaces can be open and the arm models are estimates.

## Decision

Pause searches for more bends using the unrestricted playground motion. First replay the saved simulation poses on the body drawings to see whether a guided half-metre ascent can leave room for hands, knees and the supports. Keep free hip movement as a separate question. Allowing movement between the pelvis and contact frame would also change the turning effect that helped the model settle.

[The guided replay](guided-fit.md) checked four held arm positions through all twelve simulated climbs. The choice of body alignment changed which shapes cleared the frame.

## Reproduce

With the [local motion inputs](end-routes.md) and [four-point results](wide-contact.md), use a fresh output path. The tests use the public summaries.

```sh
python -B -m scripts.contact_fit --original tmp/roll-cases-299 --raised tmp/raised-cases-304 --folder tmp/check-wide --output tmp/check-fit.json
python -B -m unittest scripts.test_contact_fit
node scripts/test_contact_fit.js
```
