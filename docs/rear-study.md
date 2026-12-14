# Can the load balance if the rear boxes move closer?

**One of 12 virtual cases balanced at rest on the short 60 kg model.** It used the lighter estimate, allowed rear boxes to touch and placed the unassigned upper mass at the most favourable corner of the search. The weaker contact carried 10.41% of the wall force against the 10% model cutoff. The result is too sensitive to support choosing this layout.

[Compare layouts](http://127.0.0.1:8765/#carried) | [Six drawings and movement results](../project/rear-cases.json) | [Static results](../project/rear-results.json) | [Previous front study](front-share.md)

## What changed

We held the four front boxes in revision 3 fixed. The other seven boxes could move behind the body and change orientation. The [search](../scripts/rear_search.py) tried all 24 orders of the three mirrored pairs and battery. It placed each group as far forward as possible given the earlier choices. A second search rewarded height as well as forward position because both affect pitch.

For each search we reserved 0, 1 or 2 mm around each rear box. Two neighbouring rear boxes must therefore leave twice that gap. Each of the six drawings cleared the surfaces on both mesh resolutions in 51 pose drawings and 23,730 recorded movement drawings. This checks the same two clips and three shapes used for selection. It misses complete enclosure, movement between samples and any omitted components. The motion here is a replay of the drawings. We ran no ascent from the new balance solution.

| Rear allowance per box | Objective | 23.26 kg placed above | 23.46 kg placed above |
|---|---|---:|---:|
| 0 mm | Forward | 3.24 mm short | 7.54 mm short |
| 0 mm | Forward and high | Static solution | 3.41 mm short |
| 1 mm | Forward | 5.11 mm short | 9.45 mm short |
| 1 mm | Forward and high | 2.17 mm short | 6.50 mm short |
| 2 mm | Forward | 6.47 mm short | 10.83 mm short |
| 2 mm | Forward and high | 3.28 mm short | 7.63 mm short |

Shortfalls are necessary changes in the upper centre depth at the stated height, under the more favourable joint reference. All cases keep the 16 kg lower allowance centred. The upper allowance stays at 24 kg. We gave the remaining 0.74 or 0.54 kg a hypothetical position 350 mm forward and 420 mm above the waist without assigning it a volume. The lower equipment layout, interfaces and installed weight remain unresolved.

## Why height changed the conclusion

At zero allowance the first layout put the upper load centre 71.88 mm behind the waist and 172.50 mm high. The second put it slightly further back at 72.78 mm and raised it to 255.55 mm. The upper segment rotates, so comparing depth alone across these heights would favour the wrong layout.

The [pitch calculation](../scripts/rear_pitch.py) reproduced the existing 60 kg control. It retained the 20 mm contact midpoint window, the angle window and the 10% minimum share. It divided lower pitch into 4,096 intervals and the midpoint region into 128 strips, enclosing line stretch and wall compression in each. The required spring torque bounds the upper pitch. The code checks that the gravity equation is monotone over the permitted region before inverting it.

The [independent static solve](../scripts/rear_results.py) evaluated the one remaining case at the hip reference. It sampled 64 directions on the edge of the midpoint window and solved for pitch. Force, moment, joint and contact residuals were below 0.0000001 in their respective units. This is a symmetric, two-contact equilibrium with optimistic assumptions. It says nothing about stability after a disturbance, practical adjustment at donning or suitability for people.

## Could another search order change the answer?

The following check covers every position in the specified rear grids, including arrangements the greedy search missed. The [surface map](../scripts/rear_surface.js) combines both sides of the torso across all drawings. For each 2 mm square it bounds the rearmost surface from triangle projections and rounds outward to a whole millimetre. We place rear volumes behind the resulting envelope with their centres aligned to their allocated grid rectangles. The grid also reserves the central depth up to 60 mm behind the waist. It can miss usable recesses and positions between grid points.

Let Y be the height and Z the forward coordinate of the 24 kg upper load centre in millimetres. The depth floor is the minimum of affine functions of Y, so it is concave. Adding 0.057 times Y preserves concavity. Checking both endpoints of the full height interval gives a necessary condition of **Z + 0.057 Y at least -58.834266 mm** for either joint reference.

The [bound calculation](../scripts/rear_bound.py) assigns nonnegative penalties to a sparse set of points on the plane 148 mm behind the waist. Each point can be inside at most one box. For each group we maximise its contribution after subtracting the penalties inside it, then add the full penalty total back once. A group can always escape a penalty by moving back to the plane. We include that alternative even if it would violate another constraint. Checking the resulting bound needs only the stored points and [aggregate grid](../project/rear-envelope.json). It does not require an optimal solver result.

| Rear allowance | Best possible score bound, lighter | Best possible score bound, heavier |
|---|---:|---:|
| 0 mm | -57.64 | -61.81 |
| 1 mm | -59.20 | -63.48 |
| 2 mm | -60.47 | -64.77 |

Five of the six grids fall below the necessary score. Even the 1 mm lighter grid misses by 0.36 mm. This small deficit matters for the model, but the box estimates lack that precision. Changing the surface representation, mass allocation, common layout or lower centre could change the conclusion.

## How much does the missing mass matter?

The four fixed front boxes extend 263.5 mm forward. Suppose the still-unassigned upper mass has to stay behind that front edge. Even in the lightest, zero-allowance grid, the score drops by at least `0.74 (350 - 263.5) / 24 = 2.67 mm`. That is enough to rule out the only remaining grid by 1.47 mm. Even at maximum height, the unassigned mass centre would have to reach at least 311.26 mm forward for that grid to remain open. We have no evidence for such a placement.

**Next decision.** Check whether allowing depth gaps beside the moving body changes the 1 mm result with the remaining weight kept within the current front edge. Keep the heavier endpoint, the allowance for missing mass and the current front arrangement visible. A single favourable equilibrium is insufficient grounds to run another climb.

## Reproduce

Use the previous [motion inputs](rig-replay.md), Node, Python, NumPy, SciPy and ezc3d. Choose fresh outputs. Downstream steps read the committed upstream reports. The tests use the published aggregate rear surface and verify the saved inequalities without solving the optimisation again.

```sh
python -B -m scripts.rear_maps --folder tmp/new-rear
python -B -m scripts.rear_archive --folder tmp/new-rear --output tmp/envelope.json
python -B -m scripts.rear_cases --folder tmp/new-rear --output tmp/cases.json
python -B -m scripts.rear_results --folder tmp/new-rear --output tmp/results.json
python -B -m unittest scripts.test_rear_results scripts.test_rear_pitch
node --test scripts/test_rear_surface.js
```
