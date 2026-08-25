# Integration Gate I2 — continuous full-3D reunion

## Current decision

I2-1 is implemented, passes its development gate and has user approval.
I2-2A has now completed the required no-motion three-path comparison and awaits
approval before the dynamic I2-2B transition begins. See
`docs/integration-gate-i2-2a.md`.

This result authorizes neither motion nor support release. It establishes that
the exact A5B end state can be advanced on one continuing clock, with the body,
harness pickups, both projectiles, receivers, cables, locked drive axes,
battery, thermal states and provisional braced fixture all remaining coupled.

## The plain-language picture

At A5B's end, both projectiles are seated in engineered receivers and each
cable carries about 303.4 N. Both spring-applied holding brakes are engaged.
The person-shaped articulated body is not being supported by ordinary foot
friction; a declared braced test fixture supplies the force and moment needed
to prevent the wall-directed cable loads from moving it.

I2-1 imports that exact state at absolute simulation time
`6.33520000000231 s`. It does not recreate the pose or reset velocities,
temperatures, controller memory, paid cable length or battery state. It then
advances all coupled equations for `2.0 s`, ending at
`8.33520000000356 s`, while both capstan commands remain zero.

The capstans do not rotate and the paid cable lengths do not change. The body,
receiver and compliant cable/contact states settle by microscopic amounts, and
the ESC idle power still drains and heats the electrical system. This is why
the result is a dynamic continuation rather than a frozen picture.

## Coupled model used in I2-1

The integrator advances one common 52-state vector:

- the Stage 8 articulated 3D body and harness-pickup state;
- the left rigid projectile position, attitude and rates;
- the right rigid projectile position, attitude and rates.

At every RK4 stage it recomputes cable extension and damping, fairlead and
harness geometry, receiver contact/keeper forces, gravity, air loads, joint
constraints and the braced support wrench. Body and projectile reactions are
therefore evaluated at the same intermediate state rather than passed between
separate stale solvers.

The high-side cable resultant is applied once at the reduced fairlead. The
capstan's internal line torque is

```text
tau_line = (T_high - T_tail) R
```

and every rotor torque has an equal-and-opposite housing reaction. No second
`T_high R` static torque is added to the body. Nonzero algebraic fixtures test
this convention even though the accepted hold itself has zero shaft motion.

The Stage 5 `J_eq = 0.33 kg m^2` value is an output-referred generalized-axis
inertia. It is used in the locked-axis equation but is not claimed as measured
physical angular momentum in the body model. Real moving-rotor momentum must
wait for exact motor/gear/capstan inertias and ratios.

## Nominal result

| Quantity | Result | Development limit or interpretation |
|---|---:|---|
| Continued time | `2.00000000000125 s` | full 2 s required |
| Body COM maximum excursion | `0.000123538 mm` | below `0.1 mm` |
| Projectile maximum excursion | `0.000069047 mm` | below `0.05 mm` |
| Projectile attitude excursion | `0.000001168 deg` | below `0.0573 deg` |
| Maximum tension span | `0.003512997 N` | below `1 N` |
| Final left/right tension | `303.398893 / 303.398893 N` | inside the A5B proof window |
| Paid-length change | `0 m` | locked |
| Shaft speed/displacement | `0 rad/s / 0 rad` | locked |
| Minimum holding-brake capacity factor | `18.26` | at least `1.5` required |
| Fixture horizontal utilization | `69.70%` | below the `80%` gate |
| Fixture moment utilization | `27.22%` | below the `80%` gate |

The horizontal fixture demand is the most heavily used modeled capacity. It
passes, but it also reinforces that this state cannot silently be re-labelled
as an unbraced person standing on the ground.

The battery state of charge falls from `0.7999178847` to `0.7999067463` and the
left ESC model rises from `25.081650 C` to `25.107517 C`. Motor and gearbox
mechanical power, capstan work and static-brake work remain zero.

## Numerical and conservation audit

| Diagnostic | Maximum/final residual |
|---|---:|
| Per-step force balance | `2.09e-13 N` |
| Per-step moment balance | `1.21e-12 N m` |
| Final physical linear momentum | `5.78e-15 N s` |
| Final physical angular momentum | `7.70e-14 N m s` |
| Final mechanical energy | `1.58e-10 J` |
| Instant electrical power | `1.89e-12 W` |
| Half-step final tension difference | `3.30e-10 N` |
| Half-step final temperature difference | `2.28e-8 deg C` |

The mechanical energy boundary includes rigid-body/projectile kinetic energy,
gravity, joint and cable stored energy; support/receiver/constraint work;
axis work; and air, joint and cable dissipation. The electrical audit separately
balances battery chemical energy, bus energy, ohmic loss, two axis loads and
motor/ESC/battery thermal storage and cooling.

## Fault results

| Fault | Result |
|---|---|
| Support feedback absent at import | blocked at `0 s`, before any RHS evaluation or clock advance |
| Support feedback lost during hold | blocked at `0.75 s`, before the next RHS evaluation |
| Right holding-brake feedback lost | blocked at `0.75 s` |
| Nonzero motion command attempted | blocked at `0.75 s` |
| Right receiver keeper feedback lost | blocked at `0.75 s` |

No blocked case writes an I2-1 passing checkpoint.

The dynamics function produces only an unsealed `I2_1_BRACED_HOLD_CANDIDATE`.
The runner changes that to `I2_1_BRACED_HOLD_PASSED` only after all 16 coarse,
fine-resolution and fault gates are true. A failed rerun refuses the seal and
removes any stale passing checkpoint under the reused run ID. A negative test
sets an impossible movement limit and proves that no passing checkpoint can be
created.

## What I2-1 proves

- the frozen A5B state imports field-exactly and continues without a reset;
- the common 3D body/projectile/contact/cable system remains stationary while
  both output brakes and the support stay active;
- support demand remains unsaturated under the provisional fixture model;
- internal cable and rotor/housing reactions close without line-torque double
  counting;
- force, moment, momentum, mechanical-energy, electrical and thermal ledgers
  close at the declared step size; the half-step run independently passes the
  same physical gate set and its endpoint/residual differences converge;
- loss of support, brake, motion-command or keeper interlocks blocks the stage.

## What it does not prove

- a person can stand unbraced against these cable loads;
- the first moving capstan command, support release, lifting or traversal;
- real motor/gear/capstan physical inertia, bearing loads or shaft compliance;
- exact component placement, because mount coordinates and shaft directions
  are still Grade D editable assumptions;
- distributed cable mass, sag, waves, whip, bending or guide contact;
- detailed harness webbing routing, anatomy/contact pressure or injury risk;
- receiver, wall, frame or fastener structural capacity;
- arbitrary-wall hook attachment, hardware certification or human safety.

## I2-2 approval gate

I2-2 must compare three explicitly modeled paths before any nonzero motion is
allowed:

1. retain a braced/ground support through the first retraction movement;
2. change receiver height/range to reduce forward force and pitch moment;
3. model intentional forward/upward wall traversal with body-ground-wall
   contacts and a defined transition sequence.

I2-2A performs this parameterized comparison and selects a low-tension,
ground-supported wall approach followed by designed wall contact. The selection
does not authorize motion. The recommended next simulation is I2-2B: a
continuous, support-retaining dynamic transition beginning at the sealed I2-1
state.

## Reproduce

```powershell
python simulation/scripts/run_integration_i2.py --run-id candidate_braced_hold_3d
python -m unittest simulation.tests.test_integration_i2_braced_hold_3d -v
```

Canonical results are in
`simulation/results/integration_i2/candidate_braced_hold_3d/`.
