# The lower ceiling in the virtual interruption

**The model stopped with a 32 Nm ceiling on each side. It dropped 96.1 mm, compared with 83.2 mm at 40 Nm and 78.4 mm with the original response.** This comparison uses a 120 kg wearer model with a separate 30 kg equipment allowance. It covers the first three seconds after interrupting both drives during the descent.

[Scrub the first second on the desk](http://127.0.0.1:8765/#overview) · [Recorded controls and new results](../project/lower-stop.json) · [Why compare 32 Nm](stop-room.md)

## How the model responded

| After interruption at 0.25 ms resolution | Original | 40 Nm | 32 Nm |
| --- | ---: | ---: | ---: |
| Maximum drop, mm | 78.41 | 83.22 | 96.11 |
| First low point, s | 0.356 | 0.414 | 0.510 |
| Final drop, mm | 77.78 | 82.80 | 95.69 |
| Peak line tension, N | 1,039 | 922 | 854 |
| Combined equivalent brake work, J | 105.16 | 111.65 | 127.91 |
| Speeds stay below both bounds from, s | 0.776 | 0.626 | 0.695 |
| Maximum interface energy mismatch, J | 0.01732 | 0.01634 | 0.01551 |

Reducing the ceiling from 40 to 32 Nm increased the drop by **12.9 mm** and the work by **16.25 J**, while peak line tension fell by **68 N**. The work difference uses unrounded values. The earlier fixed-motion calculation found a shortfall because it held angular travel constant. Here each output turned through 3.15 radians after interruption, up from 2.72 at 40 Nm.

The first low point is the first change from downward to upward motion of the centre of mass. Later motion can produce a slightly larger drop. The speed comparison measures when both centre-of-mass speed and maximum segment spin stay within the earlier 0.015 m/s and 0.030 rad/s bounds to the end. This check is separate from the requested brake fraction.

## What was held fixed

The [original interruption](descent-loss.md) uses the earlier virtual body above the floor with wall support and 6 kg of the equipment assigned to the lower segment. It interrupts the drives at 14.735 s with immediate detection. The electrical bus stays powered. This differs from the [floor return](stance-return.md) with 7.01 kg assigned below and from the [price comparison](stop-room.md). The model does not include a fitted harness, a specific commercial brake or independent protection.

The archives contain traces and rendered samples without a complete restart state. We reran the approach from the original inputs. The [analysis](../scripts/lower_stop.py) reproduces the earlier 40 Nm summary from its raw files and checks the same initial frames, event time, position and velocity against the new case. The histories of energy, tension and angular travel match the original exactly up to the first limited step. The only intervention caps the simulated equivalent brake torque on each path. The requested fraction remains unchanged. We also recompute the work bound from each shaft’s motion and check that neither path disconnected.

## What remains uncertain

The [40 Nm replay](limited-stop.md) timed out at 0.125 ms before interruption. The original 0.50 ms energy failure also remains in the record. All three 0.25 ms runs met the existing checks. For 32 Nm, the first limit took effect after 0.230 s. The model stayed above the original support height by at least 149.76 mm. The 0.02 J interface mismatch threshold was unchanged. This single time step cannot establish convergence.

## Checking the result at half the time step

The [32 Nm repeat at 0.125 ms](../project/lower-stop-fine.json) completed within the original ten-minute solver limit. The solver took 536 seconds, compared with 269 seconds at 0.25 ms. The maximum drop was **96.02 mm**, a change of 0.09 mm. On this finer grid the original response gave 78.35 mm, so the difference between responses persisted at 17.67 mm. The 40 Nm timeout still prevents a three-way comparison at this step.

Both 32 Nm runs met the original numerical and outcome checks. Final centre-of-mass rise differed by 0.086 mm and peak line tension by 0.37 N, within the existing 2 mm and 2 N comparison limits. Maximum interface mismatch fell to 0.00764 J. Combined equivalent brake work was 127.77 J. This is agreement between two discretizations of one unoccupied model. Timing, geometry, contact assumptions and physical braking remain unverified.

**Next decision.** The [return with a floor](return-clearance.md) has two distinct moments worth testing. The interval ending at 16 seconds has the fastest sampled downward motion of the centre of mass. At 20 seconds the body is nearly still but the floor still carries no weight. The overhead interruption does not answer what happens in either state.

## Reproduce

Start with the quiet [roll archive](roll-response.md), the [energy traces](return-energy.md) and the earlier [40 Nm folder](limited-stop.md). Use new output paths. The tests use only tracked summaries.

```sh
python -B -m scripts.lower_stop_cases --original tmp/roll-cases-299 --folder tmp/check-32
python -B -m scripts.lower_stop --folder tmp/check-32 --control tmp/check-cap --archive tmp/check-energy --output tmp/check-32.json
python -B -m unittest scripts.test_lower_stop scripts.test_limited_stop scripts.test_descent_loss

# After checking the tracked first-grid result, run the separate half-step comparison.
python -B -m scripts.lower_stop_fine_cases --original tmp/roll-cases-299 --folder tmp/check-32-fine
python -B -m scripts.lower_stop_fine --folder tmp/check-32-fine --previous tmp/check-32 --archive tmp/check-energy --output tmp/check-32-fine.json
python -B -m unittest scripts.test_lower_stop_fine
```
