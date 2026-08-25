# Stage 8A - constrained 3D mechanics kernel

## Development result

Stage 8A passes all 17 declared development checks. The planar Stage 7 body has
been lifted into a real three-dimensional rigid-body calculation with two
independently oriented bodies, quaternion orientation, a constrained joint,
three-axis provisional joint torque, full 3D anchor/pickup geometry and two
unilateral cables.

The most important new result is structural, not a peak number: **two cables do
not provide arbitrary 3D static control**. Gravity must lie in the force plane
spanned by the two current cable directions. Stage 8A checks this condition and
rejects a deliberately non-coplanar target instead of finding fictional cable
tensions.

This is the verified 3D mechanics kernel. It is still not hardware-predictive,
not a detailed harness model and not a safety result.

## Coordinate and body model

The world frame is right-handed:

```text
x = right / lateral
y = up
z = forward / out of the old front-view plane
```

Each body has 13 states: centre position, unit quaternion, linear velocity and
world angular velocity. The complete two-body state therefore has 26 values.
The lower and upper joint points are constrained to coincide in all three
directions. A three-axis passive rotational law allows relative orientation;
it is a replaceable development input, not an anatomical claim.

Forces and torques are evaluated at the actual body-fixed reduced-harness
points. The cable endpoint used for length is the same weighted point used to
split load between the two bodies, so both the resultant force and resultant
moment close exactly.

## Governing mechanics

For each rigid body:

```text
m a_com = external force + joint constraint force
I_world alpha + omega x (I_world omega) = external torque + joint torque
q_dot = 0.5 [0, omega] q
```

The ball-joint reaction is solved from a 3 by 3 acceleration constraint. The
joint position and velocity errors are driven toward zero with critically
damped Baumgarte stabilization. Quaternions are normalized after integration.

The joint elastic potential is expressed in the relative SO(3) rotation vector.
For anisotropic stiffness, its gradient is not itself the physical torque at
finite rotation. The implementation applies the inverse left-Jacobian
transpose before converting that gradient to world torque; this is why the
reported joint energy and work agree even in the out-of-plane case.

## Why two-cable 3D equilibrium is conditional

At a proposed pose, the model asks whether positive tensions exist such that:

```text
T_left u_left + T_right u_right + [0, -m g, 0] = 0
T_left > 0, T_right > 0
```

There are three force components but only two tension magnitudes. A solution
exists only when gravity is in the plane of the two cable directions and the
required coefficients are positive. A generic out-of-plane pickup shift breaks
that condition. The explicit
`generic_noncoplanar_two_cable_equilibrium_rejected` case ends at
`INFEASIBLE_3D_FORCE_PLANE` before integration.

This does not say that 3D motion is impossible. It says the two lines cannot
hold every arbitrary 3D pose statically. Geometry, permitted swing, body/contact
reactions or another independently directed force must resolve the missing
degree of actuation.

## Baseline scenarios

| Case | Key result |
|---|---|
| Centred planar reduction | Reproduces Stage 7 to numerical precision; final COM `(0, 0.500, 0) m`; peak lines `892.6 / 892.6 N`. |
| Shifted planar reduction | Reproduces Stage 7 shifted-pickup result; peak relative rotation `11.89 deg`. |
| Symmetric out-of-plane anchors | Remains laterally/forward symmetric but produces `1.19 deg` relative 3D rotation. |
| Right pickup/anchor forward 0.12 m | Final COM `(-0.043, 0.457, -0.098) m`; peak out-of-plane excursion `0.247 m`; peak relative rotation `20.08 deg`; target error `0.116 m`. |
| Backward mirror | Exactly reverses the `z` signs and preserves scalar loads/rotation. |
| Geometry yawed 30 deg | Rotated solution agrees with the unrotated solution to `1.11e-16 m`. |
| Deliberately non-coplanar equilibrium | Rejected as infeasible before dynamics. |
| Right-line cut with 3D anchors | Surviving line peaks at `2.024 kN`; COM exits to `(-3.787, 0.271, -1.152) m`; this is a no-contact fault trajectory. |
| 3D free fall | Matches the analytic vector solution. |
| Torque-free principal-axis spin | Preserves rate and angular momentum. |

The right-pickup sweep uses a matching 0.12 m right-anchor offset so its initial
two-cable force plane can balance gravity. Leaving that anchor unchanged is the
separate deliberately rejected case. This distinction is intentional and is
visible in the scenario data.

## Verification

The canonical run is
`simulation/results/stage_08a/candidate_mechanics_kernel/summary.json`.

| Check | Result | Gate |
|---|---:|---:|
| Development checks | 17 / 17 pass | all pass |
| Centred final-COM difference from Stage 7 | `5.55e-17 m` | `< 0.003 m` |
| Shifted final-COM difference from Stage 7 | `9.96e-12 m` | `< 0.01 m` |
| Coordinate-rotation final-COM error | `1.11e-16 m` | `< 1e-6 m` |
| Maximum joint position gap | `2.41e-11 m` | `< 2e-4 m` |
| Maximum joint velocity gap | `7.29e-10 m/s` | `< 0.002 m/s` |
| Maximum quaternion norm error | `2.22e-16` | `< 1e-8` |
| Maximum harness moment closure error | `1.88e-12 N m` | `< 1e-6 N m` |
| Maximum linear-momentum residual | `9.67e-12 N s` | `< 0.1 N s` |
| Maximum angular-momentum residual | `1.17e-8 N m s` | `< 0.1 N m s` |
| Maximum energy residual | `2.33e-4 J` | `< 0.5 J` |
| Half-step final-COM difference | `1.97e-11 m` | `< 0.002 m` |
| Half-step peak-tension difference | `6.89e-7 N` | `< 5 N` |

The checks include Stage 7 reductions, a 30-degree coordinate rotation,
out-of-plane mirrors, free fall, torque-free spin, line cut, force/moment
closure, momentum/energy ledgers, constraint drift, quaternion norm and
time-step refinement. The complete repository suite passes all 175 tests.

## Inputs that adapt without code changes

The scenario accepts exact replacement values for:

- both body masses, three principal inertias and local joint offsets;
- each body's initial 3D pose, velocity and angular velocity;
- three-axis joint stiffness, damping, limits and limit laws;
- all four provisional harness point coordinates and their load fraction;
- both anchor coordinates and per-case offsets/rotations;
- cable stiffness/damping, reel speed, line boundary and command target;
- gravity, drag, solver step and case duration.

Changing these values does not require changing the equations. Exact future
measurements belong in the data files and the expanded
`simulation/data/exact-input-template.json`.

## Deliberately absent from Stage 8A

- Stage 5/I1 motor, ESC, battery, gearbox, capstan, clutch, brake, limiter,
  controller, regen and thermal states;
- exact harness webbing, connector, sliding, body pressure/contact and fit;
- detailed anatomical segments and validated biomechanical limits;
- cable mass, sag, bending, guide/drum contact and failure;
- chassis, pulley, mount and anchor compliance/failure;
- ground, wall, obstacle, equipment and self-contact;
- A5 launchers, projectiles, tether flight, recoil, target contact and capture;
- independent backup/fall-arrest and rescue states.

## Approval gate

Stage 8A is complete at its development gate and awaits explicit approval before
Stage 8B. Approval means the user accepts that:

- this is a 3D mechanics verification step, not the final combined simulation;
- generic static 3D poses are not controllable by two cable tensions alone;
- exact body and reduced-harness values remain replaceable placeholders;
- large no-contact fault trajectories identify missing physics rather than
  predicting a real person's motion;
- Stage 8B must connect the actual actuator/control state without weakening any
  of the mechanics checks above.

Reproduce with:

```powershell
python simulation/scripts/run_stage_08a.py --run-id candidate_mechanics_kernel
python -m unittest simulation/tests/test_stage08a_multibody_3d.py -v
```
