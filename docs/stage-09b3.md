# Stage 9B-3 — changed-geometry supported-motion reintegration

## Decision

**Development gate passed: 15/15 model checks, 18/18 focused tests and 386/386
tests in the complete repository regression.**

The coupled 3D motion boundary now uses the physical `355 mm`-halfspan cable
eyes and the explicit Stage 9B-2 yoke mass distribution. The previous I2-2C
motion is comparison data only; it is not field-exactly continued through the
geometry change. Wall contact remains active, ground support remains disabled,
and support release is prohibited.

Passing this stage is not hardware validation and does not authorize building,
wearing, lifting, free motion or human use.

The canonical result is
`simulation/results/stage_09b3/candidate_changed_yoke_supported_motion_3d`.

## What was changed

The old motion model applied each cable through a virtual connector that split
load `55/45` between the upper and lower rigid bodies. Stage 9B-0 and Stage
9B-1 established that this was not a defensible physical interpretation of the
new harness. Stage 9B-3 therefore applies each cable force at its explicit yoke
eye and transfers the resulting force and moment to the lower/pelvic body. The
body joint then transmits load to the upper body dynamically.

This is a reduced rigid-yoke boundary. Stage 9B-1 established static
cable-to-eight-branch webbing wrench closure, but Stage 9B-3 does not yet give
the yoke its own six degrees of freedom or reintegrate webbing stretch, sliding
and body-contact migration on every timestep.

## Mass accounting

The `9.53699 kg` yoke is not added on top of the `160 kg` boundary. It replaces
part of the existing lower-body equipment placeholder:

| Allocation | Mass |
|---|---:|
| Maximum person | `120.000 kg` |
| Total carried system | `40.000 kg` |
| Stage 9B-2 yoke within lower equipment | `9.537 kg` |
| Remaining lower equipment allowance | `10.463 kg` |
| Complete modeled moving mass | `160.000 kg` |

Treating the old yoke placeholder as a point mass at the old lower-body COM is
an explicit Grade-D assumption. Replacing it with the resolved yoke moves the
lower-body COM by `25.54 mm` and changes its diagonal inertia from
`[6.0, 10.5, 10.5]` to approximately
`[6.622, 11.779, 11.901] kg m2`.

The mass-property reduction uses 22 uniform tube centerlines and point masses
at the flange, lug and pin nodes. The largest omitted product of inertia is
`0.00634 kg m2`, or `0.50%` of the largest yoke diagonal term. Exact component
solids can replace this reduction later.

## Reconstruction before motion

The stage starts from the same sealed I2-2B pre-ascent physical pose used by
the old I2-2C run. It then performs these declared reconstruction operations:

1. Replace the lower-body point-mass placeholder with the yoke distribution.
2. Rebase the lower-body COM and joint arm without moving the physical joint.
3. Put the cable eyes at the Stage 9B-2 local coordinates.
4. Recompute paid cable length from chord, `EA` and static support tension.
5. Preserve the existing wall-pad compression.
6. Run a four-second, brakes-applied, zero-command supported settling interval.

The settling interval moves the overall COM by `1.538 mm`. Its final COM speed
is `5.25e-6 m/s`, final maximum segment angular speed is
`2.35e-4 rad/s`, and the joint-position gap remains below `1e-13 m`.

An independent `0.1 ms` infinitesimal-step check compares one RK4 step with two
half steps. Its maximum state difference is `3.90e-16`; the initial joint
position gap is `7.38e-14 m`.

## Nominal 160 kg supported ascent

| Quantity | Changed yoke result | Old virtual-connector comparison |
|---|---:|---:|
| Final rise | `0.49695 m` | `0.49705 m` |
| Height overshoot | `60.70 mm` | `59.86 mm` |
| Peak cable tension | `804.48 N` | `814.88 N` |
| Peak phase current | `24.26 A` | `24.65 A` |
| Peak body speed | `0.15050 m/s` | `0.15052 m/s` |
| Peak body angular speed | `0.00843 rad/s` | `0.00360 rad/s` |
| Minimum wall normal | `167.42 N` | `163.31 N` |
| Maximum ground reaction | `0 N` | `0 N` |

The similar tension and current do not make the old result reusable. Applying
the load at the physical pelvic yoke more than doubles the modeled peak body
angular speed. It remains inside this development envelope, but it is direct
evidence that connector geometry affects body dynamics even when cable loads
look almost unchanged.

The changed result has a `0.140 J` maximum mechanical-energy residual,
`1.34e-10 N m s` angular-momentum residual, and approximately `1.82e-12 m`
maximum cable/endpoint residual.

## Fault, sensitivity and numerical campaigns

All seven inherited faults are detected and terminate in a wall-supported
spring-brake hold. The most demanding remains the right tension sensor biased
low: peak tension reaches `968.65 N`, peak body speed reaches `0.195 m/s`, and
peak angular speed reaches `0.669 rad/s` before detection and stopping. This is
a serious simulated transient, not evidence that the response is safe for a
person.

Five yoke sensitivities complete:

- cable-eye halfspan `350 mm` and `360 mm`;
- yoke mass `-25%` and `+25%`, always replacing equipment inside the fixed
  `160 kg` mass ledger;
- yoke inertia `+50%`.

All also complete the supported rise without ground support or support release.
The maximum tension over the nominal, fault, controller/contact and yoke
sensitivity campaigns is `968.65 N`, which is `40.0%` of the Stage 9B-2
`2422.81 N` static development cable envelope.

The half-step rerun differs by `4.15e-5 m` at the final position, `0.098 N` in
peak tension and `0.005 s` in ascent duration. The `0.75 m` stress case needs
`12.145 s` to complete, so Stage 9B-3 declares a `14.0 s` maximum simulation
window. No controller gain, force limit or acceptance threshold was changed.

## Verification record

The canonical campaign passes all `15/15` declared acceptance gates. The
Stage 9B-3 focused suite passes `18/18` tests. On 2026-08-25, the complete
historical regression passed `386/386` tests in `725.189 s` with no skipped or
failed test. A separate parse and finite-number audit covered all `23` canonical
JSON datasets and `103,076` numeric values without a malformed document, `NaN`
or infinity.

## What remains unknown

- independent yoke motion and compliance relative to the pelvis;
- dynamic webbing stretch, hysteresis, route migration, adjuster slip and
  finite-width body contact;
- exact yoke solid mass properties and the omitted off-diagonal inertia tensor;
- distributed cable mass, sag, waves, bending, whip, guide contact and
  termination compliance;
- measured drivetrain maps, inertias, latency and brake behavior;
- flexible receiver, wall, chassis and attachment structures;
- support release, falls, backup systems, injury criteria and every human-use
  question.

## Next approval gate

The next main-track gate is Stage 10A: implement a short distributed flexible
cable and validate it against analytic axial-wave, sag and pendulum reductions
before substituting it into this moving 3D system. Track A6 attachment and wall
uncertainty remains a separate parallel track and must join before Stage 11.

Stage 10A is not started until Stage 9B-3 is approved.

## Reproduce

```powershell
python simulation/scripts/run_stage_09b3.py
python -m unittest simulation.tests.test_stage09b3_changed_geometry_motion_3d -v
python -m unittest discover -s simulation/tests -v
```
