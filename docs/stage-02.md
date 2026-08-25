# Stage 2 - Ideal 1D Winch and Gearbox Result

## Gate status

**Approved by the user on 2026-07-19 after all 15 machine checks passed.**

The generated Stage 2 result preserves the pending state that existed when the
run was created. The later approval is recorded separately in the result bundle.
Stage 3 was authorized by this approval.

## The single question

How do prescribed motor torque and speed become line force and line speed
through a fixed-radius drum and reduction gearbox, and how do motor/drum
rotational inertias change acceleration?

## What was added

Stage 2 adds one ideal motor shaft, an ideal gear ratio, constant motoring
efficiency, motor and drum rotational inertia, a fixed-radius drum, and a taut
line that does not slip. Motor torque is prescribed; there is still no motor
electrical model.

Every new drivetrain number is a Grade-D synthetic teaching value. This stage
does not use the Flipsky 63100's 140KV rating to predict torque, speed, current,
or power.

## Conventions and equations

The reduction convention is:

```text
N = motor angular speed / drum angular speed
```

Thus `N > 1` is a speed reduction. Positive motion is upward line retraction.

```text
motor speed = N * drum speed
line speed = drum radius * drum speed
static drive force = efficiency * N * motor torque / drum radius

gearbox input torque
  = prescribed motor torque - motor inertia * motor angular acceleration

reflected rotating mass
  = drum inertia / drum radius^2
    + efficiency * N^2 * motor inertia / drum radius^2

effective mass = payload mass + reflected rotating mass
effective mass * acceleration = drive force - payload mass * gravity
```

The `N^2` inertia term is as important as the torque multiplication: more
reduction increases ideal force, but it also makes motor inertia look much
larger at the line.

## Synthetic reference case

| Input | Value |
| --- | ---: |
| Payload mass | 10 kg |
| Motor torque | 1.2 N m |
| Gear ratio `N` | 3:1 |
| Fixed drum radius | 25 mm |
| Motoring efficiency | 85% |
| Motor inertia | 0.0001 kg m^2 |
| Drum inertia | 0.0002 kg m^2 |
| Duration | 2 s |

At zero acceleration this maps 1.2 N m to `122.4 N` of static torque-map force.
During acceleration, part of the prescribed electromagnetic torque accelerates
the motor rotor before the remaining torque enters the gearbox. With that split,
the reflected rotating mass is `1.544 kg`, making the effective mass `11.544 kg`.
The resulting constant upward acceleration is:

```text
(122.4 N - 98.0665 N) / 11.544 kg = 2.10789154539 m/s^2
```

After two seconds:

| Quantity | Numerical result |
| --- | ---: |
| Position | 4.21578309078 m |
| Line/body speed | 4.21578309078 m/s |
| Implied motor speed | 4830.93156889 rpm |
| Static torque-map force | 122.4 N |
| Dynamic gearbox output force | 119.819940748 N |
| Payload cable tension | 119.145415454 N |

The three force values are different for a physical reason. Rotor acceleration
reduces the torque entering the gearbox, so dynamic gearbox output is below the
static `122.4 N` map value. Drum acceleration then uses part of gearbox output,
leaving `119.145 N` as cable tension. The payload obeys `T - mg = ma` exactly.

## Force-speed tradeoff

The sweep prescribes a synthetic `1.2 N m` and `6500 rpm` simultaneously at the
motor, with a 25 mm drum and 85% efficiency:

| Gear ratio | Drive force | Line speed | Available power |
| ---: | ---: | ---: | ---: |
| 3:1 | 122.4 N | 5.67232007 m/s | 694.291976 W |
| 20:1 | 816 N | 0.850848010 m/s | 694.291976 W |

More reduction trades speed for force; it does not create power. Drum radius
makes the same kind of trade: a smaller radius gives more force and less speed.

```text
drive force * line speed
  = efficiency * motor torque * motor speed
```

At `N = 3`, the reference motor inertia contributes to `1.544 kg` of total
reflected rotating mass including the drum. At `N = 20`, the same values would
reflect `54.72 kg` in this motoring-efficiency model. A large ratio therefore
cannot be selected from the static
force number alone.

The 6500 rpm sweep value is not a simulated speed limit or a motor capability
claim. Stage 3 must determine whether torque and speed can coexist after adding
KV, back EMF, resistance, current, voltage, ESC, and battery limits.

## Energy audit

At the two-second endpoint:

| Quantity | Result |
| --- | ---: |
| Prescribed motor-torque input work | 607.072765073 J |
| Declared gearbox loss | 89.1414494375 J |
| Mechanical energy increase | 517.931315635 J |
| Residual | 1.14e-13 J |

The motor input first splits into motor-rotor kinetic energy and work entering
the gearbox. The declared loss is 15% of gearbox input work, not 15% of the
whole motor input. Constant efficiency remains an assumption, not a gearbox
loss map.

## Verification

- Numerical position and velocity match the constant-acceleration hand solution
  to about `8e-15`.
- The largest normalized energy residual is about `8.4e-16`.
- Runs at `dt = 0.04`, `0.02`, and `0.01 s` agree to roundoff.
- Every force-speed sweep point satisfies the mechanical power identity.
- Unity efficiency produces zero declared loss and closes input work against
  mechanical energy.
- Motor input power splits into rotor kinetic-energy rate plus gearbox input,
  and gearbox output power is exactly 85% of gearbox input in the reference case.
- Gearbox output minus cable tension exactly accelerates the drum inertia.
- With unity efficiency and zero rotational inertia, a `120 N` drive-force case
  reproduces every Stage 1 endpoint to roundoff.
- Invalid radii, ratios, efficiencies, and inertias are rejected.
- A dynamic case that would move into payout is rejected because backdriving is
  outside this stage.

All 22 Stage 1 and Stage 2 automated tests pass.

## Result bundle

- [Generated report](../simulation/results/stage_02/candidate_baseline/report.md)
- [Machine summary](../simulation/results/stage_02/candidate_baseline/summary.json)
- [Primary time history](../simulation/results/stage_02/candidate_baseline/primary_time_history.csv)
- [Force-speed sweep](../simulation/results/stage_02/candidate_baseline/force_speed_sweep.csv)
- [Reflected-inertia sweep](../simulation/results/stage_02/candidate_baseline/inertia_sweep.csv)
- [Convergence table](../simulation/results/stage_02/candidate_baseline/convergence.csv)
- [Primary time-history plot](../simulation/results/stage_02/candidate_baseline/primary_time_history.svg)
- [Static tradeoff plots](../simulation/results/stage_02/candidate_baseline/winch_tradeoffs.svg)
- [User approval record](../simulation/results/stage_02/candidate_baseline/user-approval.json)

## What this establishes

The ideal one-dimensional mechanical mapping, the gear-ratio convention,
reflected-inertia equation, payload/drive force distinction, and motoring energy
accounting are internally consistent.

## What this does not establish

It does not establish real Flipsky motor torque, a safe or feasible ratio, drum
geometry, gearbox durability, cable or harness load limits, electrical current,
battery voltage, controller behavior, braking, payout, or regeneration.

The model is valid only for taut-line positive motoring. Backdriving reverses
power flow and needs a direction-dependent loss model; blindly reusing the 85%
motoring equation would be wrong.
