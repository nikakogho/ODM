# One line length still allows several stances

The [timed transfer](timed-floor.md) now follows the model from standing. The virtual body initially accelerates back after small shifts, but the foot can stay where it was moved. Using that first acceleration to select a unique starting pose would hide a real ambiguity in the model.

## A concrete example

With a 90 kg wearer, 30 kg of assumed equipment, the middle drawing and assumed friction coefficient 0.3, we held the amount of line out constant. All four of these positions balance from rest.

| Position of the feet | Load on the floor |
| --- | ---: |
| 0.10 mm farther from the wall than the earlier match | 151.9 N |
| Earlier match | 149.5 N |
| 0.10 mm closer to the wall than the earlier match | 147.1 N |
| At the threshold of lift-off | 0 N |

The first three poses differ in body angle and line tension. They illustrate static alternatives. We have yet to show which ones a moving model can reach.

## Disturbance comparison

We returned to the [18 repeated lengths](slip-path.md) for three wearer masses, three body drawings and two assumed grip levels (0.3 and 0.6). Each gave an earlier pose with weight on the feet and a later one with the feet just unloaded. Nine monotone controls used 0.1 at the same two shares of weight on the lines. Each control uses its own line length at each share. The earlier control is already on a sliding boundary, so this comparison changes both grip and contact history.

We held both paid lengths fixed and started each trial at rest. Each horizontal shift translates the whole model, including its soles. We checked shifts of ±0.01, ±0.05 and ±0.10 mm, and separately rotated the upper segment around the joint by ±0.002, ±0.010 and ±0.020 degrees. At the threshold we also lifted the model vertically by the three positive distances. We checked the initial acceleration of the disturbed coordinate only. For a translation this is the lower segment's centre of mass.

| Cases | Initially opposite | Indeterminate | Sticking | Sliding | No floor force |
| --- | ---: | ---: | ---: | ---: | ---: |
| Repeated, earlier | 216 | 0 | 216 | 0 | 0 |
| Repeated, threshold | 270 | 0 | 54 | 54 | 162 |
| Control, earlier | 90 | 18 | 54 | 54 | 0 |
| Control, threshold | 135 | 0 | 18 | 36 | 81 |

Each row counts the same trials twice, first by acceleration direction and then by contact. All 18 indeterminate results were flat-footed controls shifted towards the wall at 60 or 90 kg. We treated accelerations within 0.0000001 m/s² or rad/s² of zero as indeterminate. Repeated trials across sizes and friction assumptions give no real-world frequencies.

At the unloaded threshold a shift away from the wall immediately separated the sole from the floor in every horizontal comparison. A shift towards the wall put weight back on the feet. A tilt in one direction started a slide and a tilt in the other started separation. Simply observing an initially opposing acceleration misses these differences.

## Checks

- From the existing constrained body equations we computed the acceleration response to unit floor forces. At each touching edge we allowed separation, sticking or sliding in either direction, rejecting downward penetration, tensile floor forces, friction beyond the assumed limit and friction that assists slip. We rechecked the retained forces through the three-dimensional dynamics kernel. Motion and contact are symmetric here.
- All 54 reference poses reproduced their floor reactions within 0.00001 N. Each of 729 disturbances returned one distinct solution within numerical tolerance. The solver records alternatives and missing solutions. These counts do not prove uniqueness for singular inputs.
- We separately moved the contact edge by the six signed offsets near each of the 18 earlier matches. At each new location we solved for a support share that preserves the original paid length, checked friction and recomputed acceleration at rest. **All 108 shifted positions balanced.** These solves allow the posture to adjust. They do not predict where a shifted body ends up.
- No elapsed motion, drive command, impact, physical fit, human safety or equipment rating follows from this comparison. A timed unoccupied simulation must keep track of contact changes and report failure if the contact model cannot continue.

## Reproduce

Use the [same dependencies](posture-path.md) and a fresh output path. The [recorded trials](../project/foot-response.json) retain accelerations and contact modes.

```sh
python -B -m scripts.response_study --output tmp/check-foot-response.json
python -B -m unittest scripts.test_foot_response scripts.test_sole_slip
```
