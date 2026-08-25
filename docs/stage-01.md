# Stage 1 — Toy 1D Point-Mass Result

## Gate status

**Approved by the user on 2026-07-16 after all machine checks passed.**

The generated Stage 1 summary preserves the pending state that existed when the
run was created. The later approval is recorded separately in the result bundle.
Stage 2 was authorized by this approval.

## What was simulated

A 10 kg point mass moves only vertically. Up is positive. Gravity pulls down
with `m g = 98.0665 N`, and an ideal variable-length line pulls upward with a
prescribed non-negative tension.

```text
m y_ddot = T - m g
```

There is no motor, ESC, battery, gearbox, drum, cable stretch, slack, drag,
rotation, second line, controller, thermal state, or hardware claim.

## Primary case

The upward tension is 120 N, so:

```text
net force = 120 N - 98.0665 N = 21.9335 N upward
acceleration = 21.9335 N / 10 kg = 2.19335 m/s² upward
```

Starting from rest, after two seconds the simulation gives:

| Quantity | Numerical result | Hand result |
| --- | ---: | ---: |
| Position | 4.3867 m | 4.3867 m |
| Velocity | 4.3867 m/s | 4.3867 m/s |
| Acceleration | 2.19335 m/s² | 2.19335 m/s² |
| Kinetic energy | 96.21568445 J | 96.21568445 J |
| Potential energy | 430.18831555 J | 430.18831555 J |
| Cable work | 526.404 J | 526.404 J |

The cable work equals the total increase in mechanical energy:

```text
96.21568445 J + 430.18831555 J = 526.404 J
```

The saved numerical energy residual is approximately `1.14e-13 J`, which is
floating-point roundoff.

## Equilibrium control case

The tension is set equal to weight, `98.0665 N`. The net force is mathematically
zero, so acceleration, velocity, and displacement remain zero. The saved
endpoint displacement is approximately `3.55e-15 m`, far below the approved
`1e-10 m` tolerance and attributable to binary floating-point representation.

## Numerical method

The state `(position, velocity, cumulative cable work)` is integrated with a
fixed-step classical fourth-order Runge–Kutta method at `dt = 0.01 s`.

Runs at `dt = 0.04`, `0.02`, and `0.01 s` agree to roughly `1e-14`. This problem
has constant acceleration, so RK4 integrates its low-order polynomial state to
roundoff. That excellent agreement must not be assumed for later nonlinear,
slack, impact, or contact models; those will require fresh convergence studies.

## Checks passed

- numerical position versus analytic position;
- numerical velocity versus analytic velocity;
- equilibrium position and velocity drift;
- primary and equilibrium work–energy balance;
- time-step halving for position and velocity;
- rejection of negative cable tension;
- explicit units on every plot panel.

Nine automated tests pass.

## Result bundle

- [Human-readable generated report](../simulation/results/stage_01/approved_baseline/report.md)
- [Machine summary](../simulation/results/stage_01/approved_baseline/summary.json)
- [Primary time history](../simulation/results/stage_01/approved_baseline/primary_constant_tension.csv)
- [Equilibrium time history](../simulation/results/stage_01/approved_baseline/equilibrium.csv)
- [Convergence table](../simulation/results/stage_01/approved_baseline/convergence.csv)
- [Primary plot](../simulation/results/stage_01/approved_baseline/primary_constant_tension.svg)
- [Equilibrium plot](../simulation/results/stage_01/approved_baseline/equilibrium.svg)
- [User approval record](../simulation/results/stage_01/approved_baseline/user-approval.json)

## What this establishes

The sign convention, constant-force dynamics, integration, analytic comparison,
and energy bookkeeping are internally consistent for the toy problem.

## What this does not establish

It says nothing yet about the real 140KV motors, allowable line force, human
acceleration, gearbox ratio, drum size, speed, battery, controller, heating,
braking, harness loads, or safety.
