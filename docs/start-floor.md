# Where does the virtual lift begin?

**All 39 standing drawings start in the air.** We need a model of the change in posture as support moves from the feet to the lines. Lowering the whole figure can close the gap. Holding the original body angles then leaves a tipping moment even with a generous assumption about sole contact.

[Dashboard](http://127.0.0.1:8765/#overview) · [Foot positions](../project/start-floor.json) · [Balance checks](../project/static-entry.json) · [Earlier returns](floor-response.md)

## The prepared start

Distances above the original floor in millimetres at the start of the [revised lift](lower-ascent.md). Each row has 30 kg of assumed equipment and uses all 13 drawings independently of wearer mass. Three drawings illustrate the range.

| Wearer | Shorter | Middle | Taller |
| --- | ---: | ---: | ---: |
| 60 kg | 272.7 | 175.7 | 87.0 |
| 90 kg | 287.6 | 190.6 | 101.8 |
| 120 kg | 296.4 | 199.4 | 110.6 |

Both standing feet cleared the common floor throughout the 1,683 saved observations in the three finer runs. We repeated the [joint alignment](frame-fit.md) and projected both foot meshes against the ground. Doubling ring resolution from 32 to 64 changed minima by less than a millionth of a millimetre.

We even allowed each thigh and shin to point straight down with no anatomical limits and with foot orientation unchanged. The two segment lengths bound downward reach by the triangle inequality. The extra reach was less than 2.5 mm and the smallest remaining gap was 84.5 mm. The 16 held poses also respected this bound. These proportions are assumptions in the drawing.

## Does lowering the starting position suffice?

We repeated the [four-second hold](../project/level-hold.json) at 1 and 0.5 ms steps after lowering the starting position by 87 to 297 mm, depending on drawing and mass. We left the wall and overhead points in place and recalculated the line lengths and distance to the wall. The lines still initially supported the full weight. The floor exerted no force. We checked every accepted step against the floor.

All 18 runs held the wall but crossed the floor. Peak crossings measured 0.43 to 1.09 mm in the finer runs. The simulated trajectory beyond the first crossing cannot describe a rigid floor. This shows where the missing contact response matters, without predicting a physical penetration or load.

## Can the feet gradually unload at fixed angles?

We lowered each of the nine example combinations until the soles touched the same plane before the four-second preparation. We kept the frame and body angles fixed and allowed displacement towards the wall to balance horizontal force at each tested share of vertical support from the lines. At zero share the model just touches the wall. The earlier virtual line forces scale together in this static calculation.

The remaining vertical force acts through the floor. For pitch balance its required fore-aft position relative to the mass centre is the residual pitch moment divided by that force. At full line support the moment itself must vanish. The check allows no horizontal floor force.

With rigid tilted soles only a narrow part of each foot touches. None of the seven sampled shares balanced on those exact contacts. As an optimistic sensitivity check, allow pressure anywhere spanning the vertices within 1 mm of the floor. This is a geometric allowance without a material law.

| Vertical support from lines | Drawings passing the pitch check with the 1 mm allowance |
| --- | ---: |
| 0%, 25%, 50%, 75% | 9 of 9 at each share |
| 90% | 6 of 9 |
| 95%, 100% | 0 of 9 at each share |

At 100% the unbalanced moments range from 9.2 to 14.9 Nm. Changing the sole assumption cannot provide a balancing moment at zero floor force. Some lower shares also lost a wall row. Passing a pitch check alone cannot establish equilibrium of each body segment, a feasible control trajectory, a stable handoff or safe use. The discrete checks do not rule out intermediate solutions or a rotating body.

The [next comparison](posture-path.md) allows the torso and lower segment to change angles at each support fraction. It leaves the original stop on unexpected ground force unchanged.

## Reproduce

Use the [revised ascent traces](lower-ascent.md), Python simulation dependencies, Node and NumPy with fresh destinations.

```sh
python -B -m scripts.start_floor --folder tmp/check-lower-ascent --output tmp/check-start-floor.json
python -B -m scripts.static_entry --output tmp/check-static-entry.json
python -B -m scripts.level_hold --output tmp/check-level-hold.json
python -B -m unittest scripts.test_start_floor scripts.test_static_entry
```
