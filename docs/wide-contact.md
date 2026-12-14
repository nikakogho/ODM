# Four wall contacts stopped the long twist in the model

**Both wearer weights finished the half-metre climb and held for a full second after a sideways turn.** This is the first comparison at these higher pull points where both weights passed both directions and both integration steps. Keep four virtual contacts for the next fit check. An 80 cm span could interfere with the climber's arms and equipment.

[Dashboard](http://127.0.0.1:8765/#overview) | [Recorded results](../project/wide-contact.json) | [Two-point comparison](light-pulse-response.md)

The [straight return test](return-trip.md) continues from the top hold without resetting the simulation. A separate [equal travel test](equal-motion.md) repeats the ascent with the two sides constrained to move together.

## What changed

The [earlier dynamic model](contact-rows.md) represented each wall contact row by a single point at its centre. The [static fixture](../simulation/configs/contact-fixture-v1.json) had two points per row. We tried that lateral spacing, 40 cm each side of centre, with the same two row centres as the 30 kg simulation. Each point gets half its former row's stiffness, compression damping and force cap. All four rotate with the lower body. A point that separates contributes zero force.

The two drives still share their command. We kept the same higher pull points, 24 kg upper and 6 kg lower gear allowances, one-second pulse starting at 1.5 s, target, hold checks and 14 second deadline. Each disturbed outcome covers four runs. All four new straight controls passed as well.

| Wearer | Wall contacts | Disturbed finish | Peak tilt | Peak twist rate in the last second |
|---|---|---|---|---|
| 60 kg | Two | Missed at 14 s | 0.04255 rad | 0.03957 rad/s |
| 60 kg | Four | 11.570 s | 0.03093 rad | 0.00047 rad/s |
| 120 kg | Two | 10.630 s | 0.05028 rad | 0.02697 rad/s |
| 120 kg | Four | 10.625 s | 0.04047 rad | 0.00064 rad/s |

Twist here means the maximum recorded absolute angular velocity about the world vertical axis of either body segment. The final windows end at different times. The solver checks total angular speed and other hold conditions every 5 ms. These descriptive peaks use 20 ms samples.

## Where the turn came from

The original pulse turns the model about a horizontal axis. To check the accompanying twist about the vertical axis, we reconstructed angular momentum about the moving centre of mass, including both segment spin and motion around that centre. We compared its change with the integrated moments from two sources.

- The lines pull along the [corrected directions](endpoint-review.md). At each recorded pose we calculated the moment if both lines had their mean tension. The remaining line moment comes from the difference between actual tensions. Equal current requests can produce unequal tensions.
- The wall pushes back at the recorded centre of pressure. Its vertical turning moment equals the normal load times the lateral offset from the centre of mass. That offset can change as the body moves or the points share the load differently.

For the positive pulse, 30 kg of assumed gear and 0.25 ms integration, the first half of the pulse gave these changes in angular momentum in N m s.

| Wearer | Points | Unequal tension | Mean tension | Wall | Observed change |
|---|---|---|---|---|---|
| 60 kg | Two | +0.272 | -0.027 | +0.023 | +0.268 |
| 60 kg | Four | +0.274 | +0.019 | -0.310 | -0.017 |
| 120 kg | Two | +0.513 | -0.031 | +0.023 | +0.506 |
| 120 kg | Four | +0.518 | +0.058 | -0.647 | -0.071 |

With two central contacts the tension difference explains most of the initial turn. With four contacts a larger opposing wall moment appears. This early difference also shows up at 120 kg, which finished either way. The terms evolve and can change sign. Both the 30 and 40 kg two-point cases reversed their change in angular momentum by 3 seconds. The calculation splits the observed forces at the same pose. It cannot predict what enforcing equal tension would do. The wider contacts change normal force as well as turning moment because damping acts only on closing points.

## Verification and limits

- The full comparison used 24 saved two-point runs and 12 new four-point runs. Integrating from 1.5 s by the trapezoid rule, the maximum absolute difference from observed momentum change over all saved times was under 0.0032 N m s. We matched sensor times to body frames and counted duplicate terminal times once.
- Two setup attempts stopped before motion while comparing fitted centres. The first compared different data types. The second applied the new law during the old centre search, counting rejected trial positions as lost contacts. We preserved the exact previous fit and checked the new four-point wrench independently before starting. All four starting frame hashes matched. All straight trajectories matched at every recorded time to within 1e-12 m in centre position and 3e-9 N in line tension.
- No individual point unloaded at any evaluation. The smallest point force exceeded 12.83 N. We checked each point separately because a positive row total can hide separation. As a separate check we reconstructed the four forces from pose, velocity and the [wall law](../simulation/scenarios/integration_i2_supported_transition_3d.json). Total normal force and centre of pressure matched exactly at all 6,664 saved frames after time zero. The saved solver summary retains its original two-row description. The independent point audit and simulation source record the four-point change. The largest paired difference in line tension at matched integration times was below 0.78 N.
- The scenario limits the resultant centre of pressure using a 35 cm half-width. This check cannot establish clearance for individual points 40 cm from the centre. Nothing in the solver accounts for the extra frame bulk, mass or flex. The [30 kg allowance](system-screen.md) remains optimistic. Neither intermediate masses nor body shapes were tested in this motion run. The wall stays smooth and the lines start attached. No physical use is validated.

Next check where the four points and their supports would go relative to the arms, torso and [existing paths](end-routes.md) in the body drawings. Count missing and incompatible wall registrations separately.

[The fit comparison](contact-fit.md) found that recorded hip turns exceed the movement seen in the model. Straight connections also crossed the drawn arms.

The [starting position check](start-shift.md) found that moving the 60 kg model 2 mm away unloaded the upper points before a climb could begin.

## Reproduce

Use the [earlier quiet and 40 kg runs](high-response.md), the [30 kg runs](light-pulse-response.md) and fresh output paths. Unit tests use the public summaries.

```sh
python -B -m scripts.wide_contact_cases --original tmp/roll-cases-299 --folder tmp/check-wide
python -B -m scripts.wide_contact --heavy tmp/check-high --light tmp/check-light --folder tmp/check-wide --output tmp/check-wide.json
python -B -m unittest scripts.test_wide_contact
```
