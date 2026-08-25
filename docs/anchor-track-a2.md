# Anchor Track A2 — Two-dimensional tethered trajectory

## Decision

**Approved for development on 19 July 2026.**

> **I1 compatibility revision:** the executable baseline now uses a 33.5°
> launch toward a provisional 4.3–4.7 m target interval and the same 100 kN/m
> reduced tether stiffness as Stage 5. Nominal contact is at 4.4975 m and
> 10.724 m/s. This supersedes older 10° / 1.0–1.8 m narrative values below; the
> authoritative current run is `simulation/results/anchor_a2/candidate_reduced_tether/`.

Track A2 passes all 10 development checks. It starts from the saved A1
muzzle-exit state, rotates that state into an editable launch angle, and then
integrates a planar projectile, supported launcher-body recoil, aerodynamic
drag, a tension-only payout path, finite target geometry, ground and obstacles.

The result `TARGET_INTERSECTION_NO_CAPTURE_MODEL` means only that the finite
projectile overlaps the finite target surface. It does not mean that a hook,
clamp, penetrator, magnet, adhesive or any other attachment has captured. That
question begins at A3.

## Geometry

```text
y
^                                      target surface x = 8.0 m
|                                                |
|                               trajectory       | y = 1.0 to 1.8 m
| guide (0, 1.2) o------------------------------|
|                  \ reduced sagging tether      |
|                   \__                          |
|                                                |
+------------------------------------------------+--> x
ground y = 0
```

The synthetic nominal launch angle is 10 degrees. The projectile is represented
by a 35 mm collision radius, so its centre first touches the target plane at
`x = 8.000 - 0.035 = 7.965 m`. Target overlap also includes that radius in the
vertical test.

Every value is replaceable in
`simulation/scenarios/anchor_a2_trajectory.json`. Exact dimensions later change
the data file, not the equations.

## Baseline inputs

| Input | Baseline | Status |
|---|---:|---|
| A1 projectile exit speed | 15.4199 m/s | synthetic A1 handoff |
| A1 payout speed | 15.4638 m/s | synthetic A1 handoff |
| Initial deployed line | 0.4569 m | synthetic A1 handoff |
| Launch guide | (0.0, 1.20) m | provisional |
| Target | x = 8.0 m; y = 1.0–1.8 m | provisional |
| Projectile | 0.450 kg; 0.0030 m²; Cd 0.70 | provisional |
| Projectile collision radius | 0.035 m | provisional |
| Air | 1.225 kg/m³; zero wind | standard nominal / provisional condition |
| Tether | 0.015 kg/m; 3 mm diameter; normal Cd 1.20 | provisional |
| Tether axial law | 5,000 N/m and 20 N·s/m | provisional reduced law |
| Launch guide resistance | 2.0 N | inherited A1 synthetic case |
| Open output reflected payout mass | 0.200 kg | A1 `I/r²` candidate |
| Capstan radius | 30 mm | provisional |
| Recoil support | 8,000 N/m and 800 N·s/m, isotropic | provisional reduced body support |
| Physics/output step | 0.10 ms / 2.0 ms | development solver settings |

No listed projectile, tether, drag coefficient, target or support value is a
purchased-hardware claim.

## Equations and sign conventions

Let `p` be projectile position, `b` launcher-body displacement, `g0` the fixed
guide position, `d = |p - (g0+b)|` the straight chord, and `L` the paid-out
unstretched length. The unit vector `u` points from the moving guide to the
projectile.

The tension-only axial law is:

```text
extension       e = d - L
extension rate  e_dot = d_dot - L_dot
T = max(0, k e + c e_dot) when e > 0; otherwise T = 0
```

Payout is a separate dynamic coordinate:

```text
m_equiv L_ddot = T - guide_drag - payout_damping L_dot
L_dot >= 0
L <= total stored length
```

The projectile drag is quadratic in its air-relative velocity:

```text
F_drag = -0.5 rho Cd A |v - wind| (v - wind)
```

The straight-line tether drag uses only air velocity normal to the chord and is
distributed half to the projectile and half to the launcher endpoint. Stored
tether mass stays with the body; half of deployed tether mass is assigned to
each endpoint. This is an explicit reduced model, not a flexible-rope solver.

Launcher-body displacement is opposed by the provisional isotropic spring and
damper. It receives the equal-and-opposite cable force, so recoil remains a
dynamic state instead of a fixed animation.

## Reduced tether shape

The dynamics use the straight chord for axial force. For understanding line
clearance, every saved sample also computes a distributed-load parabolic sag
estimate:

```text
midpoint sag = transverse load per length × chord² / (8 × effective tension)
```

The nominal maximum is 0.494 m, with sag/chord ratio 0.062. That ratio is small
enough for this development diagnostic to remain interpretable, but half a
metre is not geometrically negligible. Obstacles cannot be checked against only
the projectile path in the final system; they must also be checked against the
tether envelope.

A segmented flexible-tether model with waves, whip and large-sag coupling is
still required at A5/Stage 10. The current sag curve must not be used as a
clearance guarantee.

## Results

| Case | Outcome | Terminal y | Speed | Incidence from surface normal | Main meaning |
|---|---|---:|---:|---:|---|
| Nominal 10° | target intersection, no capture model | 1.193 m | 12.718 m/s | −13.16° | Synthetic finite target is geometrically reached |
| Low 4° | miss below target | 0.372 m | 13.093 m/s | −18.51° | Small aim change produces a clear miss |
| High 22° | miss above target | 2.833 m | 11.833 m/s | −2.99° | More elevation is not automatically better |
| Large area/high Cd | target intersection, no capture model | 1.110 m | 11.714 m/s | −15.25° | Projectile geometry changes both speed and arrival angle |
| Only 5 m tether | tether exhausted at x = 4.983 m | 1.599 m | 13.582 m/s | −2.60° | Stored length is a hard launch interlock input |
| Midcourse obstacle | obstacle intersection at x = 3.465 m | 1.605 m | 14.139 m/s | +2.05° | Obstacle contact preempts target contact |
| Vacuum, no tether | target intersection | 1.403 m | 15.341 m/s | −8.16° | Analytic ballistic benchmark |
| 5 m/s headwind | target intersection, no capture model | 1.184 m | 12.550 m/s | −13.46° | Wind must be an input, not hidden inside an aim correction |

The nominal body-support model moves at most 4.46 mm with a peak recoil speed of
0.0438 m/s. This is only a point-support translation; body rotation, launcher
offset and harness coupling are not present yet.

## Tether exhaustion is deliberately a failure

The 5 m case terminates when the paid-out length reaches its limit before the
target. The reduced axial model reports a 274 N transient at that discontinuity.
That number is not a qualified end-stop load: termination compliance, knots,
guides, body rotation and flexible-wave propagation are absent and could change
the peak substantially.

The valid conclusion is simpler: a launch must be inhibited unless measured
remaining deployable tether exceeds the geometrically required path plus an
explicit margin. Increasing launcher energy would make this failure worse.

## Verification

- Vacuum/no-tether target height differs from the analytic parabola by
  `1.19×10⁻⁸ m`.
- Zero-gravity +4° and −4° trajectories reflect exactly about the launcher
  height; target-height error is below machine display precision.
- Halving the physics step changes nominal target height by `1.82×10⁻⁹ m`,
  terminal speed by `3.01×10⁻¹⁰ m/s`, and peak tension by less than `0.000001 N`.
- Finite projectile radius is included in target, obstacle and ground events.
- All target events explicitly save `capture_claimed = false`.
- All 104 repository tests pass.

Reproduce with:

```powershell
python simulation/scripts/run_anchor_a2.py --run-id candidate_reduced_tether
python -m unittest discover -s simulation/tests -v
```

Complete histories, target/obstacle/exhaustion events, hashes and solver
settings are under `simulation/results/anchor_a2/candidate_reduced_tether/`.

## Cheap and buildable design consequences

A2 does not justify buying a complicated aiming computer or powered storage
spool. It does justify retaining these inexpensive provisions in the candidate
architecture:

- a mechanically repeatable, adjustable launcher elevation reference;
- a line-exit guide whose exact height and offset can be measured;
- remaining-line measurement or a conservative pre-launch length interlock;
- a flaked storage path with a known clear exit corridor;
- projectile mass, frontal area and orientation treated as controlled design
  inputs rather than an arbitrary hook tied to rope.

The nominal 10° result is not an aim recommendation. The synthetic 0.8 m target
was chosen to expose the geometry and its sensitivity.

## Approval gate and next step

Approve A2 only if the distinction between trajectory intersection and capture,
the target-radius geometry, aim sensitivity, line sag and tether-exhaustion
failure are clear.

A3 is now the active review stage. It adds a specified engineered receiver,
contact impulse, bounce/release, keeper timing, proof state and post-impact
output rotation. Because Retraction Stages 4 and 5 are already developed, A3 is
the last independent step before Integration Gate I1.
