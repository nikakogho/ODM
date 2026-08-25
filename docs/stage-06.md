# Stage 6 — Two independent cables in 2D

## Decision

**Approved for development on 19 July 2026.**

The Stage 6 point-mass model passes all 12 development checks. It adds the
first real planar geometry: two anchors, two independent cable lengths, two
tension-only elastic lines, two anchor reactions and one 160 kg moving mass.

This stage deliberately does not yet give the body size, orientation or harness
attachment offsets. Those enter Stage 7. The point mass answers the simpler
question first: what motion and force are implied by the two cable directions?

## Coordinate system and baseline geometry

```text
y
↑
│  left anchor (−2, 4)                  right anchor (+2, 4)
│             ●────────────────────────────────●
│              ╲                              ╱
│               ╲  tension-only cables      ╱
│                ╲                          ╱
│                 ● payload (0, 0), 160 kg
└────────────────────────────────────────────────────→ x
```

Every coordinate is editable in
`simulation/scenarios/stage_06_two_cable_2d.json`. The anchors are provisional
geometry, not a placement recommendation.

| Input | Baseline |
|---|---:|
| Payload mass | 160 kg |
| Left/right anchors | (−2, 4) m and (+2, 4) m |
| Cable axial stiffness | 100,000 N/m |
| Cable axial damping | 1,200 N·s/m |
| Maximum commanded reel speed per line | 0.15 m/s |
| Operational tension boundary per line | 3.5 kN |
| Initial hold | 0.50 s |
| Post-command settling time | 3.0 s |
| Physics/output step | 0.5 ms / 5 ms |

At the initial symmetric position, each cable must carry 877.13 N. Its vertical
component is 784.53 N, so the two vertical components exactly balance the
1,569.06 N weight. Horizontal components cancel.

## Cable law

For each cable independently:

```text
distance      d = |anchor − payload|
extension     e = d − commanded_rest_length
extension rate ė = distance_rate − commanded_reel_rate
tension       T = max(0, k e + c ė), provided e > 0
```

If a line is too long, cut or otherwise disabled, its tension is exactly zero.
It never pushes the payload. The force direction is recomputed from the current
2D geometry every physics step.

The recorded anchor load is the vector force the cable applies to that anchor,
equal and opposite to the cable force applied at the payload end.

## How the two winch commands are generated

The simulation first solves the positive left/right tensions required for
static equilibrium at both the initial and requested final position. Those
tensions determine the corresponding stretched and unstretched cable lengths.

Both rest-length commands then follow a half-cosine interpolation:

- zero line speed at the beginning;
- a smooth increase to no more than 0.15 m/s;
- zero line speed at the target;
- an explicit settling interval.

This is still an ideal cable-length actuator. It uses the limits established by
earlier stages but does not rerun the motor, battery, brake, clutch or thermal
model. Their later integration uses these two commanded length and measured
tension histories.

## Results

| Case | Final result | Peak left/right tension | What it demonstrates |
|---|---|---:|---|
| Symmetric 0.5 m lift | (0.0000, 0.5000) m | 910 / 910 N | Equal geometry stays exactly on the vertical axis |
| Move to (+0.5, +0.4) m | (0.500018, 0.400002) m | 877 / 1,070 N | Right line carries more load during/right of centre |
| Mirrored move to (−0.5, +0.4) m | exact mirrored trajectory | 1,070 / 877 N | Left/right equations and implementation are symmetric |
| Right line cut at 2.0 s | swings left; final (−3.865, +0.420) m | 1,964 / 893 N before cut | Losing one line does not preserve the commanded path |
| Single-left-line pendulum | half-period 2.0070 s | 1,572 / 0 N | Reduces to the known small-angle pendulum |
| Both lines slack | exact ballistic endpoint | 0 / 0 N | Reduces to ordinary projectile motion |
| Target at (3, 1) m | rejected before integration | — | Two tension-only lines cannot statically support every requested point |

The symmetric lift requires 785.005 J of actuator work. The expected increase
in gravitational potential is `160 × 9.80665 × 0.5 = 784.532 J`; the remainder
is the small change in cable elastic energy and damping loss.

## The line-cut result matters

At 2.0 s, the right tension becomes zero. The payload accelerates into a
single-line swing around the left anchor:

- peak speed: 3.142 m/s;
- peak acceleration: 5.495 m/s²;
- peak surviving-line tension: 1.964 kN;
- horizontal excursion: almost 4.0 m from the centre line;
- elastic energy leaving the reduced model when the right line releases:
  3.943 J.

The simulation has no ground, wall, body rotation or collision, so the final
position is not a human-outcome prediction. It does establish that “the other
line will hold” is not equivalent to remaining stable. An independent backup
path and later body/contact models remain necessary.

## Positive-tension cone

At a requested static position, the two cable directions form a force cone.
Gravity can be balanced only when an upward force vector lies inside that cone.
For the target (3, 1) m, solving the two force-balance equations requires one
negative cable tension. Because a rope cannot push, Stage 6 rejects the target
as `INFEASIBLE_STATIC_TARGET` instead of inventing compression.

This will eventually constrain reachable trajectories, anchor placement and
harness routing. More motor torque cannot fix an impossible force direction.

## Verification

- Symmetric horizontal drift is numerically zero.
- Mirrored lateral cases match after swapping left and right.
- The slack case matches the analytic ballistic endpoint after 0.5 s to
  `1.2×10⁻¹⁴ m`.
- The single-line simulated half-period is 2.0070 s versus the 2.006409 s
  small-angle solution.
- The largest energy residual is 0.01895 J in the discontinuous line-cut case;
  the released cable elastic energy is explicitly recorded.
- Halving the physics step changes final symmetric position below
  `4×10⁻¹⁶ m`, peak tension below `0.000001 N`, and actuator work by 0.000006 J.
- All 92 repository tests pass.

Reproduce with:

```powershell
python simulation/scripts/run_stage_06.py --run-id candidate_two_cable_geometry
python -m unittest discover -s simulation/tests -v
```

Complete histories, events, anchor-force vectors, hashes and solver settings are
under `simulation/results/stage_06/candidate_two_cable_geometry/`.

## Design consequence without adding expensive hardware

Stage 6 does not justify a new gearbox, powered storage spool or premium
mechanism. It does justify retaining one length/speed measurement and one
tension measurement per side. A single raw dual-throttle command cannot know
whether geometric differences require 716 N on one side and 1,062 N on the
other at the final lateral position.

The simplest development architecture remains two identical straight winch
cartridges with geometry-aware coordinated commands above their individual
Stage 5 supervisors.

## Approval gate and next step

Approve Stage 6 only if the force-vector view, tension-only reachable region,
mirrored motion and one-line-loss behavior are clear.

Track A2 is now the active review stage. After A2 approval, Track A3 develops
contact/capture and then reaches Integration Gate I1. Retraction Stage 7 remains
the next body-model step and replaces this point mass with an articulated 2D
body and explicit provisional harness pickup locations.
