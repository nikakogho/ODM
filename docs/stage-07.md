# Stage 7 — articulated 2D body and provisional harness load path

## Audited development decision

Stage 7 was approved, then re-audited before starting Stage 8. The audited
development model passes all 17 declared checks. It replaces the
Stage 6 point mass with two rigid body assemblies joined by an exact planar
lumbar pin joint and a passive rotational spring/damper. Both cable forces act
through editable body-fixed upper and lower harness points rather than being
silently applied at the whole-body centre of mass.

The important result is that pickup placement is now a first-order simulation
input. A perfectly centred reduced harness preserves the Stage 6 vertical
motion. Moving the whole reduced load path 0.12 m sideways creates large
in-plane body rotation and appreciable left/right load imbalance even though
the motor command and anchors are unchanged.

This is a planar development model, not a human-safety result. Its large-angle
cases identify missing 3D/contact physics; they are not predictions of injury or
comfort.

## Body and coordinate model

The Stage 7 plane is the same front-view `x/y` plane as Stage 6. Rotation in
this model is therefore in-plane body roll. Out-of-plane pitch, yaw and twist
begin in Stage 8.

```text
 left anchor                                              right anchor
      ●                                                        ●
       ╲                                                      ╱
        ╲  left cable                           right cable   ╱
         ● upper/lower reduced pickup      reduced pickup ●
                   ┌──── upper assembly ────┐
                   │ 82 kg; angle φ_upper  │
                   └──────────●─────────────┘
                              lumbar pin
                   ┌──────────●─────────────┐
                   │ 78 kg; angle φ_lower  │
                   └──── lower assembly ────┘
```

The generalized coordinates are the lower-assembly centre position and the
two absolute segment angles:

```text
q = [x_lower, y_lower, φ_lower, φ_upper]
```

The upper centre follows from the exact joint constraint. There is no penalty
spring holding the two segment endpoints together, so the lumbar joint cannot
numerically separate.

## Editable provisional inputs

All values are in
`simulation/scenarios/stage_07_articulated_body_2d.json`.

| Input | Baseline |
|---|---:|
| Total moving mass | 160 kg |
| Lower / upper assembly mass | 78 / 82 kg |
| Lower / upper planar inertia | 10.5 / 8.0 kg·m² |
| Lower COM to lumbar | 0.320 m |
| Lumbar to upper COM | 0.280 m |
| Lumbar passive stiffness | 450 N·m/rad |
| Lumbar passive damping | 90 N·m·s/rad |
| Provisional relative soft limit | ±20° |
| Upper / lower harness load fraction | 55% / 45% |
| Upper pickup lateral coordinate | ±0.180 m |
| Lower pickup lateral coordinate | ±0.140 m |
| Physics / output step | 1 / 10 ms |

The two segment masses include the 120 kg worst-case person and the same 40 kg
equipment allowance used earlier. Their distribution, inertias, dimensions,
joint law and harness coordinates are Grade-D placeholders. The schema accepts
exact replacements later without equation changes.

## What “reduced harness” means here

For each side, the cable load is divided between one point fixed to the upper
assembly and one point fixed to the lower assembly. The baseline split is 55%
upper and 45% lower.

The cable endpoint used for length and velocity is the same weighted point:

```text
p_pickup = 0.55 p_upper + 0.45 p_lower
v_pickup = 0.55 v_upper + 0.45 v_lower
```

Applying the corresponding force fractions at those two body points preserves
the cable's total force and total moment exactly. The audited run checks force
and moment closure separately; the largest moment closure error is
`1.82×10⁻¹² N·m` in the discontinuous line-cut case.

This abstraction exposes where the load enters the articulated body. It does
not yet represent individual straps, sliding, body pressure or connector
contact; those belong to Stage 9.

## Equations and balances

The two rigid-body kinetic energies generate a configuration-dependent 4×4
mass matrix. At every integration evaluation, the model solves:

```text
M(q) q̈ = cable generalized forces
          + passive lumbar torque
          + gravity and drag
          − Coriolis/configuration terms
```

Each cable retains the Stage 6 unilateral law. It can pull but not push. The
Stage 6 anchors, cable stiffness/damping, 0.15 m/s line command and 3.5 kN
development tension boundary are inherited directly.

The saved whole-body angular momentum is independently checked against the
integral of external cable, gravity and drag moments. Internal lumbar forces
and torques cancel from that whole-body ledger.

The lumbar joint force is recovered from the upper assembly's linear momentum
balance. This is a model reaction force, not a biological load limit.

## Baseline results

| Case | Final COM x / y | Peak upper angle | Peak relative lumbar angle | Peak left / right tension | Peak lumbar force |
|---|---:|---:|---:|---:|---:|
| Stage 6 COM reduction | 0.000 / 0.500 m | 0° | 0° | 910 / 910 N | ≈0 N |
| Centred reduced harness | 0.000 / 0.500 m | 0° | 0° | 893 / 893 N | 59.9 N |
| Pickup shifted right 0.12 m | −0.045 / 0.481 m | 110.7° | 11.9° | 1,191 / 1,448 N | 193.6 N |
| Mirrored left shift | +0.045 / 0.481 m | −110.7° | −11.9° | 1,448 / 1,191 N | 193.6 N |
| Both pickups raised 0.20 m | 0.000 / 0.500 m | 0° | 0° | 905 / 905 N | 59.9 N |
| Right line disabled at 2.0 s | −3.804 / 0.297 m | 150.3° | 15.5° | 2,133 / 879 N | 306.5 N |

The shifted and line-loss cases rotate through orientations at which a planar
body would likely encounter ground, wall, equipment or out-of-plane motion.
Those contacts are absent, so the later portions of these trajectories are
fault-screening evidence only.

## Why the centred harness differs from the COM reduction

In the reduction case, each complete cable resultant is mathematically applied
at the whole-body COM and generates no body moment. It reproduces Stage 6 to:

- `3.3×10⁻¹⁶ m` final-position difference;
- `0.0091 N` peak-tension difference.

In the centred harness case, the same total external load enters through real
segment-fixed locations. The body remains symmetric, but the upper/lower load
fractions produce a 59.9 N peak transfer across the lumbar joint. That is the
new information Stage 6 could not provide.

The selected 55/45 split happens to be close to the 82/78 kg mass split. This
helps explain why the centred lumbar reaction is small. It must not be treated
as a measured harness property.

## The 0.12 m shift result

The horizontal sweep moves every upper and lower pickup coordinate, while the
anchors and reel commands stay unchanged. The right-shifted load path produces:

- 110.7° peak upper-assembly rotation;
- 11.9° peak relative lumbar rotation;
- 1.448 kN peak on the more-loaded line;
- 193.6 N peak lumbar joint reaction;
- 0.048 m final target error after the fixed settling window.

The mirrored case changes every lateral sign and swaps left/right tensions to
numerical precision. This proves the effect comes from geometry rather than an
implementation bias.

It also establishes a design requirement for later stages: harness placement
and load path cannot be entered only after the winch has been sized. Their
coordinates must be part of the same simulation input.

## Line-loss interpretation

Disabling the right line at 2.0 s produces a single-line swing and body roll:

- surviving-line peak: 2.133 kN, below the 3.5 kN development boundary;
- peak upper rotation: 150.3°;
- peak relative lumbar angle: 15.5°;
- peak lumbar reaction: 306.5 N;
- COM excursion: 3.804 m left of the original centreline.

The reported `545.8 m/s³` peak COM jerk is caused by making the line force drop
discontinuously and differencing acceleration at the 10 ms output interval. It
means “this fault needs a finite release/failure-time model,” not that a real
body would experience an exactly known jerk.

## Audited verification

- all 17 Stage 7 acceptance checks pass;
- all 175 repository tests pass, including the Stage 7 audit regressions and
  the new Stage 8A reduction tests;
- centred geometry remains exactly symmetric;
- shifted geometry mirrors exactly after swapping left and right;
- free fall matches the analytic COM endpoint within `9×10⁻¹⁵ m` and preserves
  body pose;
- the RK4 pendulum benchmark gives 2.0070 s versus 2.006409 s;
- the pendulum benchmark now runs through the actual Stage 7 articulated-body
  solver rather than a separate oscillator;
- the discontinuous line-cut case closes the linear-momentum ledger to
  `3.53×10⁻⁸ N·s`, the angular-momentum ledger to `1.48×10⁻⁸ N·m·s`, and the
  energy ledger to `8.30×10⁻⁵ J` after RK4-stage impulse/work quadrature;
- convergence now covers centred, shifted-pickup, and line-cut cases. The worst
  half-step differences are `1.29×10⁻⁴ m` final COM, `0.00711 N` peak tension,
  and `0.00209 N` peak lumbar force.

Reproduce with:

```powershell
python simulation/scripts/run_stage_07.py --run-id candidate_audited_harness
python -m unittest discover -s simulation/tests -v
```

Complete histories, event files, hashes and the report are under
`simulation/results/stage_07/candidate_audited_harness/`.

## What remains deliberately absent

- out-of-plane pitch, yaw, twisting and roll-axis coupling;
- separate head, arm and leg joints;
- exact harness make, size, adjustment or anatomical landmark measurements;
- webbing elasticity, sliding, friction, connector motion and body pressure;
- ground, wall, equipment and self-contact;
- motor, brake, electrical, thermal and A4 command states on this body model;
- validated biomechanical limits.

## Audit decision and next step

Stage 7 is ready to serve as the verified planar dependency for Stage 8A, with
these interpretation constraints still in force:

- a COM-applied cable force hides joint and harness loads;
- centred geometry is a special symmetric case, not a robust assumption;
- the 0.12 m sweep is a sensitivity case, not a recommended harness position;
- large rotations flag missing 3D/contact physics rather than predicting a
  human outcome;
- the provisional lumbar and harness laws are replaceable inputs, not real
  ratings.

Stage 8A now moves the verified dual-cable/body mechanics to rigid-body 3D.
Stage 8B will reconnect the already verified Stage 5/I1 drivetrain,
electrical, thermal, brake, clutch and controller states. Track A5 then adds
the 3D launchers, projectiles, tethers and targets. Stage 8B and A5 must pass
before Integration Gate I2 joins deployment, attachment, harness motion and
retraction on one continuous 3D timeline.
