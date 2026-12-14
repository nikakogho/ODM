# The feet took the weight back, but the simulation stopped early

**Simply reversing the line request failed in all six runs.** The model came back to floor level. Its feet had moved about 1 cm towards the wall, so the lines lost tension before the end of the request. No run reached the planned one-second pause back on the floor.

[Explore the return](http://127.0.0.1:8765/#overview) · [90 kg replay](../project/floor-return.json) · [All six runs](../project/landing-check.json) · [Stance comparison](../project/return-stance.json)

## Where it stopped

The unoccupied model uses one body drawing and 30 kg of assumed equipment in addition to each wearer mass. The table shows the finer 0.25 ms step. The first contact time marks the first step with a floor reaction. The floor force at the last step is a snapshot of an interrupted motion.

| Wearer | First contact on return | Stop | Initial floor force | Floor force at stop | Rear sole shift towards wall |
| --- | ---: | ---: | ---: | ---: | ---: |
| 60 kg | 21.392 s | 22.541 s | 803 N | 882 N | 9.75 mm |
| 90 kg | 21.390 s | 22.548 s | 1,098 N | 1,177 N | 11.96 mm |
| 120 kg | 21.396 s | 22.621 s | 1,392 N | 1,470 N | 9.76 mm |

The feet were initially sharing the weight with two taut lines. At the stop the floor carried almost all of it. Tension in each line fell below the [drive model's lower bound](drive-transfer.md) of about 0.434 N. We retained the first invalid step and stopped there. The blank part of the dashboard trace is the remaining time in the planned 24 seconds.

## Why the same length no longer works

We separately calculated static balance at the initial and returned foot locations, keeping the same friction assumption. Restoring the initial line tension at the returned location required 0.91 to 1.11 mm less line in this model. Even at zero tension, the distance between the attachment points was 0.82 to 1.02 mm shorter than the original paid length. The simulated drive still had about that much travel left when it stopped.

This explains why returning to the starting height was insufficient. It does not show that the moving system can settle into the new balance. The [adjusted return](stance-return.md) tests that question and keeps these failed runs as controls.

## Checks and limitations

- Each run reproduced all 481 recorded samples of its [continuous climb](continuous-climb.md) and the energy totals at 12 seconds. We then reversed the length request while letting the state continue forward. The drive remained active. The earlier [return without a floor](return-trip.md) had no way to test this contact.
- Halving the step from 0.50 to 0.25 ms changed the stop time by at most 1 ms. The pattern of brief contact interruptions was sensitive to step size. At 120 kg the model lost floor force again for about 56 ms after the initial 50 ms window. The simulated gap was under 0.008 mm during that later interruption.
- The first 50 ms of floor impulse agreed within 0.7% across time steps. Peak values in the same window disagreed substantially. For the 90 kg example the peak changed from 441 to 969 N. The rigid floor gives step-averaged forces and cannot establish physical impact loads.
- The peak body energy discrepancy was below 0.003 J and decreased at the smaller step. The battery and drive ledgers include electrical losses and separate work from assumed tail tension. The model has no measured friction, compliant footwear, human balance response or demonstrated physical fit. These results cannot authorise human use.

## Reproduce

Use the [same dependencies](posture-path.md) with fresh output paths. The stance comparison reads the tracked results for both earlier calculations and verifies their inputs.

```sh
python -B -m scripts.floor_return --output tmp/check-floor-return.json
python -B -m scripts.landing_check --output tmp/check-landing.json
python -B -m scripts.return_stance --output tmp/check-return-stance.json
python -B -m unittest scripts.test_floor_return scripts.test_continuous_climb
```
