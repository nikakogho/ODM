# Can the suspended model balance while free to twist? (#644)

**The whole body can balance, but the two parts need an extra turning force at their joint.** Letting the model turn slightly makes the right and left wall reactions unequal. That resolves the [earlier yaw discrepancy](nine-roll-hold.md). When the upper and lower body remain locked together, the joint must also supply about 0.65 N m around the roll axis. Its modelled springs cannot supply that at the frozen angles.

These virtual cases use the [28.16 kg returns](nine-region-motion.md) at the suspended 12-second reading. The estimated offset comes from [the box centres](nine-region-bias.md). Both time steps give the same rounded result for a positive 65.8 kg mm first moment.

| Drawing and wearer | Rightward shift, mm | Yaw, microradians | Roll, microradians | Right minus left wall force, N | Extra joint roll torque, N m |
| --- | ---: | ---: | ---: | ---: | ---: |
| Short 60 kg | 0.310 | -35.58 | -57.32 | 0.2135 | 0.6514 |
| Tall 120 kg | 0.183 | -36.20 | -39.34 | 0.2172 | 0.6524 |

Reflecting the first moment reverses all five signs. Centering it removes the side shift and both side rotations. The model still needs a small additional pitch torque in those centred cases, up to 0.0087 N m. The recorded posture comes from a moving trajectory. Solving for zero velocity and acceleration changes the equilibrium.

## What was solved

We reconstruct the frozen pose from the recorded centre height, sole gap, relative joint angle and two row loads. Both sole edges are considered. Only one root matches the clearance and weaker row within the 0.1 N reconstruction window. We infer the wall depth from its total normal reaction at zero speed. The largest weak row and spring pull discrepancies against the recordings are 0.00582 and 0.05537 N respectively. This is an approximation to the saved state.

The origin follows the midpoint of the two line attachments. The axes point right, up and toward the wall. Translation is free along all three axes. The body rotates as a unit about that midpoint, first pitch about x, then yaw about y, then roll about z. The displaced centre of mass rotates with it. Each of the two fixed endpoints has an independent tension-only spring at the recorded equal paid length. Four points take the normal reactions from the two mirrored wall rows. Each acts toward negative z with one quarter of the model's stiffness and force cap. There is no floor contact or tangential wall force.

Newton updates drive the three net forces and three net moments below 1e-8 N or N m componentwise. The derivative uses centred differences of 1e-6 m or rad. The local search stops beyond 0.01 m or rad in any coordinate, at ten updates, on a deficient rank or outside the active spring and wall regime at a root. Singular values use coordinates in metres and radians and a rank cutoff of 1e-10 times the largest singular value. All 12 external solutions have rank six, both lines taut and all four wall points positive and below their cap. The largest residual component is under 1.7e-9. An independent analytic derivative agrees.

We apply the [upper equipment first moment](nine-lateral.md) to the upper mass when checking that segment separately. About its joint, we compare gravity and the frozen-angle spring torque. All 12 fail this separate 1e-8 N m test. The next comparison needs to let this joint rotate. Neither external balance nor a full-rank derivative establishes stability, dynamic tracking, body fit or suitability for human use.

[Results](../project/nine-twist-hold.json) | [Pose reconstruction](../scripts/nine_twist_input.py) | [Solver](../scripts/nine_twist_hold.py) | [Independent tests](../scripts/test_nine_twist_hold.py)

Use the [recordings](nine-region-motion.md#reproduce) from a matching local run and a new output file.

```powershell
$env:PYTHONPATH='tmp/pose-study'
$env:OPENBLAS_NUM_THREADS='1'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_twist_hold --folder tmp/region-motion/first --output tmp/twist-check.json
.venv-contact-dev/Scripts/python.exe -B -m unittest scripts.test_nine_twist_hold scripts.test_nine_twist_input
```
