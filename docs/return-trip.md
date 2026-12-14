# One continuous climb and return

**The simulation returned to within 7 mm of its starting height at both wearer weights.** It kept all four wall contacts and held for one second at each end. The model starts already supported and has no ground reaction. This tests a return to the same height. Landing, interruption, recovery and physical fit are still open.

[Explore the height trace](http://127.0.0.1:8765/#overview) | [Saved comparisons](../project/return-trip.json) | [Original climbs](wide-contact.md)

## What happened

These are straight runs with no side disturbance. Each carries a hypothetical 30 kg of gear, split into 24 kg above and 6 kg below. The table shows the finer 0.25 ms integration step. Heights refer to the simulated centre of mass relative to its initial position.

| Simulated wearer | Top after hold | Lowest on return | Final after hold | Total time |
|---|---:|---:|---:|---:|
| 60 kg | +493.4 mm | -14.0 mm | -3.0 mm | 21.585 s |
| 120 kg | +497.3 mm | -7.2 mm | -6.7 mm | 19.615 s |

The final numbers hide a lag. At its worst the 60 kg model was 129 mm away from the moving return target. It dipped 14 mm below its starting height before settling. The comparison uses a 10 mm **final** tolerance. That says little about clearance along the way. The lines also ended about 3 and 7 mm longer than at the start for the two respective masses.

**One older threshold remains unsatisfied.** The [original ascent test](integration-gate-i2-2c.md) included a minimum moving tension of 600 N per line. At 60 kg the lines started around 446 N, reached a minimum of 429 N in motion and peaked at 461 N. At 120 kg they started at 744 N and reached a minimum of 730 N. The later [contact comparison](../scripts/contact_assisted_screen.py) does not include that fixed minimum in its motion check. We report it separately. The lighter case cannot be described as passing all historical criteria.

## How we checked it

The [virtual supervisor](../scripts/return_cases.py) keeps the first hold running long enough to continue past the usual stopping point. It starts the second release on the next 5 ms controller tick after the first one-second hold. The complete outward frame sequence, including the state at that hold, reproduced the recorded hash in every run. The simulation keeps the clock, body, lines, drives, electrical and thermal state and energy accounting. Only the phase, target and hold timers change for the new leg.

We reused the model's settling controller with a gradually falling target. The reference traces a cubic curve with zero end slopes and the same peak speed as the outward cruise setting. Only the reference follows this curve. The simulation integrates the actual motion from the forces. Settling credit starts once the reference stops moving. The overall timeline is 28 seconds. The [audit](../scripts/return_trip.py) separately checks 14 seconds from the first completed hold for the return.

Both integration steps reproduced both holds. We checked 200 consecutive controller observations per hold, all four points throughout the integration, the shared commands, the energy residuals and the earlier contact checks. The earlier terminal label still describes an ascent. Its final test against +500 mm fails after a return, as expected. We retain that result and test +500 mm at the top and zero at the end. The two steps agreed within 0.031 mm on final height and 0.011 N on peak tension.

The [interrupted return comparison](descent-loss.md) measures how far the model moves after a simulated interruption while descending. Both time steps locate the fastest downward motion at 15.680 s for 60 kg and 14.735 s for 120 kg, about 24 to 25 cm above the start. We saved a hash of all frames strictly before each time so the next comparison can verify the approach. A planned return does not answer that question. This comparison cannot establish that the equipment exists at this mass or support human use.

The [foot clearance replay](sole-return.md) compares the soles against the original ground and a separate floor at their standing start. Neither surface applied force during these runs.

The [return energy audit](return-energy.md) reconciles the two simulated drives and battery in each phase. Settling used more energy than the battery gained while the target moved down.

## Reproduce

Use the quiet archive from the [earlier roll runs](roll-response.md) and fresh paths. The offline tests use public files only.

```sh
python -B -m scripts.return_cases --original tmp/roll-cases-299 --folder tmp/check-return
python -B -m scripts.return_trip --folder tmp/check-return --output tmp/check-return.json
python -B -m unittest scripts.test_return_trip scripts.test_wide_contact
```
