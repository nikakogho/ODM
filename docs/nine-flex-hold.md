# Can the upper body balance without locking the joint? (#653)

**Yes, at a nearby static pose in both virtual models.** Once the torso can turn, its joint spring supplies the balancing torque. The [locked comparison](nine-twist-hold.md) required an extra constraint to hold that particular posture. Releasing the joint increases the predicted sideways shift and changes the force split between sides.

The comparison uses [the same 28.16 kg equipment](nine-region-motion.md), both archived time steps and the suspended reading at 12 seconds. The following values are for the estimated positive 65.8 kg mm first moment of the upper equipment. Both time steps agree at the precision shown.

| Drawing and wearer | Rightward shift with locked joint, mm | Rightward shift with free joint, mm | Joint rotation vector z, mrad | Right minus left vertical pull, N | Right minus left wall force, N |
| --- | ---: | ---: | ---: | ---: | ---: |
| Short 60 kg | 0.310 | 0.412 | -1.920 | 1.611 | 0.284 |
| Tall 120 kg | 0.183 | 0.311 | -2.464 | 2.054 | 0.370 |

Reflecting the offset reverses these signs. Centering it removes the side response. The joint's z component is part of the relative rotation vector in lower-body coordinates. It differs from the roll of the lower segment in the world, which is only -0.076 and -0.067 mrad respectively.

## Matching the recorded posture

The [state archive](../project/nine-hold-state.json) provides the exact lower position and segment pitches at the input to the 12-second step. The earlier force-based reconstruction agrees in pitch within 5e-13 radians. Replacing its inferred normal compression changes the eye-to-wall distance by at most 0.78 micrometres. The first six equations and the native joint law reproduce the locked solution's residual when its joint is frozen.

The recorded state still has small velocities and accelerations. We keep its two equal paid lengths and fixed endpoints, then seek a nearby equilibrium at rest. The time steps distinguish the two starting samples. The static solver performs no time integration.

## What was checked

- The lower segment can translate in three directions and rotate in pitch, yaw and roll. The upper body can rotate about the shared joint. We assign the [nominal box offset](nine-region-bias.md) entirely to the upper segment and recompute the whole-body centre after each orientation change.
- Two tension-only lines and four independent normal wall reactions use the same zero-rate laws as the locked comparison. We solve the three external forces, three external moments about the moving attachment midpoint and three upper-body moments about the joint. The [original rotation law](../simulation/src/odm_sim/stage08a_multibody_3d.py) converts the local elastic gradient into a world torque. The joint remains inside its original soft limits in every case.
- The spherical joint transmits the force opposing the upper body's weight. With the opposite force and torque on the lower body, a separate check recomputes its net force and its moment about the joint. Across the 12 controls the largest segment residuals were below 8.1e-9 N and 9.1e-10 N m.
- The stopping tolerance is 1e-8 per force or moment component. The numerical derivative uses centred differences at 1e-6 m or rad with a rank cutoff of 1e-10 times its largest singular value. The search is local to 0.01 m or rad per component and ten Newton updates. All 12 results have rank nine. Both lines stay taut. All four wall reactions remain positive and below their limits.

This establishes a local static solution for the [original 881 cells per side](nine-region.md). The [smaller layout](nine-trim-mass.md) has a different mass distribution and requires a separate check. Stability, the response to motion, fit across wearers and physical suitability remain unknown. The [two floor interruptions](nine-region-motion.md) in the earlier planar returns remain unresolved.

[Results](../project/nine-flex-hold.json) | [Solver](../scripts/nine_flex_hold.py) | [Independent checks](../scripts/test_nine_flex_hold.py)

To reproduce from the archived inputs, use a new output path.

```powershell
$env:OPENBLAS_NUM_THREADS='1'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_flex_hold --output tmp/flex-hold-check.json
.venv-contact-dev/Scripts/python.exe -B -m unittest scripts.test_nine_flex_hold
```
