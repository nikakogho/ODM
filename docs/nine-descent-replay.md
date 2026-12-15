# Does the centred 3D descent reproduce the planar return? (#672)

**Yes, until the first floor reaction.** With equal line commands, centred mass and the same update rule, both virtual models stayed in the original plane. The largest lower-centre height difference was under 1e-13 m. Pitch differed by less than 1.6e-13 rad, wall force by less than 4e-9 N and line pull by less than 2.9e-8 N. These small numbers measure agreement between calculations.

The matched calculation and a second integration method both reached the last scheduled sample without an earlier stop. The table shows maximum absolute differences between the second calculation and the original record over every included tick.

| Drawing and wearer | Step, ms | Last included time, s | Lower centre height, micrometres | Larger segment pitch error, microradians | Wall force, N | Line pull, N |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Short 60 kg | 0.25 | 21.38775 | 0.0146 | 0.453 | 0.00076 | 0.00198 |
| Short 60 kg | 0.50 | 21.38750 | 0.0285 | 0.907 | 0.00150 | 0.00404 |
| Tall 120 kg | 0.25 | 21.37425 | 0.0170 | 0.470 | 0.00087 | 0.00257 |
| Tall 120 kg | 0.50 | 21.37400 | 0.0332 | 0.940 | 0.00175 | 0.00537 |

The earlier floor model first reacted at 21.388 s and 21.3745 s respectively, while its geometric sole gap was still slightly positive. We excluded those samples. The remaining gaps immediately beforehand were only 1.1 to 2.4 micrometres. Contact timing needs its own calculation.

## What the comparison isolates

We use the original 881 cells per side, 28.16 kg of equipment and the [full lower inertia](nine-region-tensor.md) derived from the 10 m comparison. The upper diagonal inertia and gravity centres come from the earlier [motion runs](nine-region-motion.md). The electronics are centred for this test. The lower tensor's extra term couples the two transverse rotations to one another. It leaves the original pitch inertia unchanged.

The [three-dimensional model](nine-hold-decay.md) starts at the [recorded position and rates](nine-hold-state.md) at 12 seconds. We feed it only the original paid length and payout speed on each tick, the same on both sides. All later positions and contact forces are observations for comparison. Both line springs and dampers change with paid length. The four wall reactions respond to compression and inward velocity.

We use the measured model payout rate in the line damping term. With positive extension, moving the spring reference by the damping coefficient times payout speed divided by stiffness gives the same tension. We check both extensions and correct the corresponding instantaneous stored energy and damping rate. We stop on a loss of line tension, wall contact, pressure-centre allowance or joint margin. No motor, battery or control loop responds to this replay.

## Time stepping and stopping

The matched calculation converts the joint acceleration back to the lower mass centre, advances the velocities and then updates positions and orientations using those velocities. This matches the original [semi-implicit step](../scripts/floor_return.py). The second calculation integrates in joint coordinates using fourth-order Runge–Kutta. It linearly interpolates each of the two input channels independently between samples. This changes both the integration method and how the input is represented within a step.

The comparison includes positive sole gaps only. The original first positive floor reaction sets an exclusive cutoff even if the replay still has a positive gap. We check the two sole edges used in the centred calculation. A replay that reaches the floor earlier stops at the last positive sample. A centred match alone cannot test one-sided support, split line payout, tilted feet or a new landing. No impact, physical suitability or stability follows from it.

[Results](../project/nine-descent-replay.json) | [Solver](../scripts/nine_descent_replay.py) | [Independent checks](../scripts/test_nine_descent_replay.py)

Use the matching [input archive](../project/nine-descent-input.json), including its locally generated arrays. Choose fresh output paths in the contact environment. The first run compiles the equations with Numba.

```powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
$env:NUMBA_NUM_THREADS='1'
$env:NUMBA_CACHE_DIR='tmp/replay672/cache'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_descent_replay --folder tmp/descent670 --work tmp/replay672/repeat --output tmp/replay672/check.json
.venv-contact-dev/Scripts/python.exe -B -m unittest scripts.test_nine_descent_replay
```
