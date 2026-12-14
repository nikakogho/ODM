# Does the simulated climb recover when the disturbance ends?

**[Updated geometry results](endpoint-review.md)**. This earlier analysis drew the lines to the fixture centres. The revised estimates use the force model's endpoints.

**No. In all 16 runs the model kept tipping until it reached the limit.** The two lines exerted a turning moment in the same direction as the disturbance after it ended. That makes the position of the pull points worth testing. The body was already rotating, so the line forces alone cannot explain the result.

[Dashboard chart](http://127.0.0.1:8765/#overview) | [Motion results](../project/pulse-response.json) | [Frozen poses](../project/pulse-geometry.json) | [Earlier sustained disturbance](common-command.md)

## How long after the disturbance did the model reach the limit?

| Simulated wearer | Separate requests | Shared request | Tilt at release, separate | Tilt at release, shared |
|---|---:|---:|---:|---:|
| 60 kg | 0.285 s | 1.465 s | 0.115 rad | 0.041 rad |
| 120 kg | 0.125 s | 0.875 s | 0.157 rad | 0.065 rad |

Both controllers used two drives. Sharing their average current request delayed the fault. The times matched for both directions and both integration steps. The angles and dashboard curves show the positive direction at the finer step. The controller checks the rotation magnitude of the lower segment every 5 ms, with a limit of 0.2 rad. Every reading after the disturbance showed more tilt than the previous one.

We retained the supported half-metre climb with 40 kg of virtual equipment, the same settings and both wearer mass endpoints. The external turning moment rose from zero at 1.5 s to a peak at 2 s and returned smoothly to zero at 2.5 s. The squared sine pulse has the same peak and the same angular impulse over the first second as the earlier sustained disturbance. It reaches its peak earlier. This changes the motion before release as well as the subsequent input. We have no measured disturbance to calibrate its size.

## What the lines did

We reconstructed each line force from its recorded tension and direction. For each recorded frame from 2.5 s until just before the fault, we took the moment about the combined centre of mass and projected it onto the axis of the applied turn. A positive sign means the line pair adds to the turn. In this model the two wall reactions are normal to the wall and contribute no moment about this axis.

All 560 frame observations had a positive sign. These readings are correlated. The modes run for different lengths of time, and mirrored directions and time steps repeat similar motion. The count describes the observed histories. It is not a sample of independent people or a success probability.

## Which geometry to test next

For each prepared start we moved each virtual pull point along its initial line toward the fixed end. We measured the rise vertically, stored the displacement in the lower body's local coordinates and carried it through each recorded pose. We kept the recorded tension magnitudes, recomputed the line directions and verified the initial forces and moment were unchanged to numerical precision. The local offsets differ slightly by wearer mass.

| Virtual rise | Frames opposing the turn, separate | Frames opposing the turn, shared |
|---|---:|---:|
| 0 mm | 0 of 88 | 0 of 472 |
| 50 mm | 4 of 88 | 472 of 472 |
| 100 mm | 88 of 88 | 472 of 472 |

The [calculation](../scripts/pulse_geometry.py) sampled rises through 300 mm in 50 mm increments. **100 mm was the first tested rise to reverse the sign everywhere.** The points also moved outward and toward the wall. This is a choice for the next virtual comparison. The replay omitted changes in tension, body motion, carried mass, fit and clearance. The [new equilibrium checks and moving trials](raised-response.md) found a delay in the tilt fault. All 16 disturbed climbs still failed.

## Verification and stopping rule

- The [runner](../scripts/pulse_cases.py) and [analysis](../scripts/pulse_response.py) verify the input and initial-state hashes, match 76 initial frames to the corresponding archived quiet control, check both drive requests and compare pulse exposure against its analytic integral. The pulse remained zero after release.
- Both wall contacts stayed loaded. The smaller share stayed above 36% in every run. The maximum accumulated interface energy error through the decision was below 0.00659 J against the 0.020 J limit. Body and rotor checks also passed. Halving the step from 0.5 to 0.25 ms changed the tilt magnitude by less than 0.000084 rad at controller updates and either tension by less than 0.226 N at matched states.
- Every run ended at its first tilt fault. The collector stops after saving the decision and uses the incoming ledger for that instant. The final integration interval beyond the decision is excluded. No result covers later stopping, stability across the full wearer range or human use.

## Reproduce

Use the local simulation inputs from the earlier [shared request study](common-command.md) and fresh paths. The tests require only the published results and source files.

```sh
python -B -m unittest scripts.test_pulse_response scripts.test_common_command desk.test_server
python -B -m scripts.pulse_cases --folder tmp/new-pulse
python -B -m scripts.pulse_response --folder tmp/new-pulse --output tmp/new-pulse.json
python -B -m scripts.pulse_geometry --folder tmp/new-pulse --output tmp/new-geometry.json
```

The geometry calculation checks the recorded frames against the published motion hashes before using them.
