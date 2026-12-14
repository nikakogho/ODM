# What happened when the simulated wearer tipped sideways?

**[Updated geometry results](endpoint-review.md)**. This earlier analysis drew the lines to the fixture centres. The revised estimates use the force model's endpoints.

**All four straight climbs finished. All eight sideways disturbances triggered the tilt limit.** The simulator also failed an energy check in all eight disturbed climbs. The [timing replay](roll-timing.md) later confirmed the controller detected excessive tilt before the numerical error crossed its limit. The full-run failures remain.

[Dashboard](http://127.0.0.1:8765/#overview) | [Results](../project/roll-response.json) | [Earlier force comparison](central-pull.md) | [Slower climb](approach-study.md)

## What changed

We kept the supported half-metre climb, both pull points, both drives and the 10% lower requested cruise speed. The two virtual wearer masses were 60 and 120 kg. Both carried an assumed 40 kg of equipment, with 24 kg above and 16 kg below the joint. This is a simulation input. A finished rig has yet to be weighed.

The disturbance acted on the lower segment about the fixed front-to-back axis (world Z). The previous disturbance acted about X. We applied a turning moment in either direction, rising smoothly from zero at 1.5 s to 14.71 or 29.42 N·m at 2.5 s, then held it through the rest of the run, even after a fault. The amplitude is wearer mass times 9.80665 m/s² times 0.025 m. This represents an artificial external torque. We have no measurement of a person moving this way.

## What the simulation recorded

Both time steps and both disturbance directions gave the same first recorded times at each mass. The tilt limit uses the magnitude of lower-body rotation, which can include rotation about other axes. Events are sampled every 20 ms.

| Wearer | First tilt fault | First sample with a contact lost | Last sample included in tension comparison |
|---|---:|---:|---:|
| 60 kg | 2.90 s | 4.06 s | 2.88 s |
| 120 kg | 2.78 s | 3.98 s | 2.76 s |

The following provisional values use the 0.25 ms integration step. We paired frame and sensor readings strictly before the first fault. The peak tension difference reversed sign when we reversed the disturbance. In the four quiet controls, even the largest difference was below 0.001 N.

| Wearer | Peak travel difference | Peak tension difference | Smallest contact share | Peak change in moment with equal tensions |
|---|---:|---:|---:|---:|
| 60 kg | 140.60 mm | 57.72 N | 36.6% | 19.97 N·m |
| 120 kg | 141.71 mm | 87.64 N | 46.0% | 30.41 N·m |

Travel measures change in paid length since the start. The contact share is the smaller normal load divided by the total at each sample. Peaks can occur at different times. For the final column we froze the positions and directions of both lines, divided their summed tension equally and recalculated the moment about the midpoint. This calculation cannot say how an equal-tension system would move or what caused the fault.

## Why we are checking the solver first

The eight disturbed runs continued to 14 s and never completed the mission. Both body and rotor energy checks passed, but the maximum cumulative interface energy mismatch exceeded the 0.020 J limit. At 120 kg the two runs for each direction also disagreed on the maximum tension by more than the allowed 2 N. Final rise differed by less than 0.04 mm in each pair.

| Wearer | Mismatch at 0.5 ms | Mismatch at 0.25 ms | Difference in full-run peak tension |
|---|---:|---:|---:|
| 60 kg | 0.04729 J | 0.02360 J | 0.0125 N |
| 120 kg | 0.08191 J | 0.04087 J | 25.235 N |

The summary gives maxima over the entire run. The subsequent [time history](roll-timing.md) separates the first fault from the later numerical errors. Agreement on a sampled timestamp alone does not settle that question.

All four quiet input, initial state, trajectory and frame hashes matched the earlier 40 kg controls. Each disturbed run shared 76 initial frames with its control and passed the applied torque and timing checks. The historical heavy start used 66.743 kg of equipment, hence the separate false `matchesOlderHeavyStart` flag. We retained the phase label difference at 1.10 s and any unpaired final frames. No missing reading was filled in.

## Reproduce

The offline tests check the published records. Repeating the integrations also requires the earlier local simulation traces used by the [slower climb](approach-study.md). Use fresh paths and keep raw traces local.

```sh
python -B -m unittest scripts.test_roll_response scripts.test_central_pull desk.test_server
python -B -m scripts.roll_cases --folder tmp/new-roll
python -B -m scripts.roll_response --folder tmp/new-roll --output tmp/new-roll.json
```
