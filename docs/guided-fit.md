# How the body fits during the simulated climb

**Keep both wall contacts on each side linked to the upper pull point in the virtual comparison.** We found no body crossings with this arrangement when the drawing and simulation shared a joint. Running a straight link from the belt to the lower wall point instead crossed an arm on every body shape in the low-arm posture. A different choice of where to place the body changed several results.

[Rotate the model](http://127.0.0.1:8765/#overview) | [Saved comparison](../project/guided-fit.json) | [Four-point simulation](wide-contact.md) | [Previous movement test](contact-fit.md)

## What fits?

We replayed the twelve existing virtual climbs, including the straight controls, both sideways turns and both integration steps. These use 30 kg of assumed gear and either 60 or 120 kg of wearer mass. Each of the [13 drawings](rig-profiles.md) was checked at both weights. Changing a drawing does not change the dynamics. We checked all 6,676 recorded frames, including the starts and final observations.

| Held arm posture | Smallest arm gap at 60 kg | Smallest arm gap at 120 kg | Drawings with an arm crossing on the alternative belt link at 60 / 120 kg |
|---|---|---|---|
| Standing | At least 31 mm | At least 31 mm | 0 / 0 |
| Arms low | At least 31 mm | At least 31 mm | 13 / 13 |
| Hands in | At least 31 mm | 5.3 mm | 0 / 0 |
| Elbows high | At least 31 mm | At least 31 mm | 0 / 0 |

These gaps measure distance to a centreline and stop counting at 31 mm. The narrowest gap was between an arm and the line from the upper pull point to the upper wall contact. Even a small thickness could consume it. The closest body surface to the wall was 41.8 mm away. The lowest foot was 78.9 mm above the model ground. The solver starts already supported, so this check says nothing about getting off the ground.

## Why the body position matters

The waist pivot in the drawing and the joint in the solver are two different modelling choices. We checked two ways of lining them up.

- **Shared joint.** We put the drawing's waist pivot at the joint common to the two simulated segments. This matches the actual centre of relative rotation. The dashboard starts here. Change Body alignment to compare both positions.
- **Earlier waist position.** We kept the drawing at the centre of the original low pull points, as in the previous geometric studies. This places the pivot 105.76 mm lower and about 0.87 mm farther toward the wall. Both the drawing and the belt roots move. The bend, high points and contact points stay in place. The upper segment orientation still follows the solver, but the pivot positions now disagree.

At the earlier position, the upper wall link crossed the arms on two shapes at 60 kg and three at 120 kg with hands in. With elbows high it crossed on six shapes at 120 kg. The tall drawing's foot went 26.9 mm below ground at 60 kg. The two methods agree about the simulated forces. Neither establishes where a real harness would sit. The [landmark comparison](waist-datum.md) explains why neither position establishes physical fit.

## What the replay checks

We recovered the original pelvis axes and mapped the actual lower and upper segment rotations at every saved time. The solver's two joint positions coincided to within a millionth of a millimetre. We independently recovered the upper centre of mass, an off-axis upper landmark, the line pull points and the largest wall penetration for each frame. The free lines use the [corrected ends](endpoint-review.md).

The lower body holds the standing leg directions. The upper body carries the arms in one fixed posture per replay, expressed relative to the torso. The three alternatives use [representative arm directions](rig-poses.md). The limbs do not swing independently. The test includes the shorter [rear support path](end-routes.md), both free lines and straight paths to the projected wall contact points. The alternative replaces only the lower link. The mesh tests include the torso, head, arms, hands, pelvis, legs and feet. Arm surfaces have closed ends. Other surfaces can have openings. Doubling the mesh resolution preserved the crossing counts and changed the smallest gap from 5.50 to 5.32 mm.

The viewer shows the middle body shape 2.2 seconds into the positive turn, using the finer time step. The orange contact markers and support thicknesses are illustrative. The numbers cover all shapes and runs at the selected weight. This replay omits carried equipment volume, strap motion, bending, thickness, transitions between postures and contacts between body parts. It cannot establish physical fit or human safety.

## Reproduce

Use the original quiet archive from the [roll comparison](roll-response.md) and the twelve runs from the [four-point comparison](wide-contact.md) with a fresh output path. The tests use public files only.

```sh
python -B -m scripts.guided_fit --original tmp/roll-cases-299 --folder tmp/check-wide --output tmp/check-guided.json
node scripts/test_guided_fit.js
python -B -m unittest scripts.test_guided_fit
```
