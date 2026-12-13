# Why the 90 kg replay freezes at 3.86 seconds

The first recorded tilt fault occurs while the fixed-offset load is still rising at **0.137 m/s**. The display freezes on this sample. It does not show a completed stop. The 20 ms records cannot resolve the exact trigger time.

| Elapsed time | Fixed offset, rad | Moving contact, rad | Fixed run phase |
| ---: | ---: | ---: | --- |
| 3.84 s | 0.192864273 | 0.000003150 | ASCENT |
| 3.86 s | 0.203902327 | 0.000000712 | FAULT_STOP |

At 3.86 s the two runs have risen 247.6 and 250.1 mm respectively. Only the first has exceeded the model's 0.20 rad threshold. Its contact height stays 156.953 mm above the combined moving centre of mass. A fixed vertical offset is a mathematical constraint. It does not specify a physical pad or represent a fixed point on a rotating body.

## What the graph measures

The [supervisor](../simulation/src/odm_sim/stage12a2_owned_kernel.py) checks the magnitude of the [lower rigid body's rotation error](../simulation/src/odm_sim/integration_i2_supported_transition_3d.py) against the [scenario threshold](../simulation/scenarios/integration_i2_supported_ascent_3d.json). The reference is the lower quaternion in the [I2-1 checkpoint](../simulation/results/integration_i2/candidate_braced_hold_3d/i2_1_checkpoint.json), which differs slightly from the first replay frame. Multiply the current normalized quaternion by the conjugate of that normalized reference, convert to a shortest rotation vector and take its norm. This measures angular deviation in radians across all axes. It does not measure the angle between body segments.

The [payload](../project/tilt-replay.json) retains 194 fixed-offset frames in the [motion replay format](motion-replay.md). Every frame adds the fault code, `tilt_rad` for the fixed offset and `active_tilt_rad` for the matched moving-contact run. Both angles use unrounded archived quaternions. The active reference comes from the original 90 kg recording, which the [control comparison](../work/contact-passive-v1/summary.json) reproduced.

## Verification and reproduction

The [exporter](../scripts/tilt_replay.py) checks the summary, input, initialization, first frame and complete sampled trajectories against the recorded hashes. The original comparison hashed the sampled values and first pose only. The exporter separately pins the full fixed-frame prefix. The two zero-time samples also differ by rounding in an unused utilization field. No pressure point, body orientation or force was replaced.

With committed files alone, the [tests](../scripts/test_tilt_replay.py) recover both angular series from stored orientations using the supervisor function and an independent quaternion chord formula. They also check the recorded fault and the held offset. If the local full trace exists, they additionally verify byte-for-byte regeneration. No simulation runs in these checks.

```powershell
python -B -m unittest scripts.test_tilt_replay
```

Full export requires the local fixed-offset trace. The compact comparison summary alone cannot recover the missing body poses. To regenerate from an existing trace, use the second command below. The optional first command creates fresh local traces from the frozen comparison if needed. It runs the original simulation campaign and requires new output paths. A changed hash fails verification.

```powershell
python -B -m scripts.contact_passive --traces tmp/tilt-reproduction --output tmp/tilt-reproduction.json
python -B -m scripts.tilt_replay --trace tmp/tilt-reproduction/fixed-90kg-0.5ms.json --output tmp/tilt-replay.json
```
