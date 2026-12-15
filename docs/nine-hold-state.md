# How well did the earlier calculation recover the posture?

**The pitch angles agree within 0.42 trillionths of a radian.** We repeated all four [28.16 kg returns](nine-region-motion.md), this time recording both segments' positions and velocities. For each run the original trajectory and floor logs matched byte for byte. The [earlier reconstruction](nine-twist-hold.md) was accurate enough to identify a nearby static pose. The simulated body was still moving slightly.

[Twenty snapshots](../project/nine-hold-state.json) | [Recorder](../scripts/nine_hold_state.py) | [Independent checks](../scripts/test_nine_hold_state.py)

## The suspended reading at 12 seconds

The values below come from the 0.50 ms step. We retain the 0.25 ms readings separately. Pitch is measured in the world frame, so the two angles are independent coordinates.

| Drawing | Lower pitch, rad | Upper pitch, rad | Upper rate, rad/s | Upper acceleration, rad/s^2 |
| --- | ---: | ---: | ---: | ---: |
| Short, 60 kg | 0.074887 | -0.065436 | 0.00000236 | 0.0000453 |
| Tall, 120 kg | 0.082869 | -0.094059 | -0.000322 | 0.001018 |

The recorder samples the inputs to the original integration step. Accelerations are changes in the four rates over that step divided by its duration. In addition to the suspended reading we kept the start, first loaded floor reading, lowest wall force from 22 to 23 seconds and final reading. Both time steps recover first floor contact at 21.388 seconds for the short drawing and 21.3745 seconds for the tall one. The contact forces depend on the step size.

The four coordinates are the lower centre's height and depth in metres, then the two pitch angles in radians. The recordings contain no lateral state. A [separate equilibrium calculation](nine-flex-hold.md) uses the observed posture as the reference for solving a three-dimensional hold. A solution there cannot establish a successful moving return.

## Repeat locally

Use the same contact environment and [inputs](nine-region-motion.md) with fresh paths. The original hashes must match for the recorder to publish its summary.

```powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_hold_state --generate --folder tmp/state-repeat --output tmp/state-repeat.json
python -B -m unittest scripts.test_nine_hold_state
```
