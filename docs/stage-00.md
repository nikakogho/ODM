# Stage 0 — Toy Scenario Definition and Data Ledger

## Status

**Approved by the user on 2026-07-16. Stage 1 implementation authorized.**

Stage 0 does not run the simulation. It freezes the question, assumptions,
inputs, outputs, hand solution, and pass/fail criteria for Stage 1. Code begins
only after this specification is understood and approved.

## Project constraints recorded

Bought constraints:

- 2 × Flipsky 63100 **140KV** BLDC motors;
- 1 × user-described Flipsky Dual 75100 Pro VESC;
- Flipsky VX1 Pro remote;
- Flipsky Bluetooth module.

Everything else remains changeable. In particular, 6S, 20:1 gearboxes, drum
geometry, cable, anchors, frame, harness, attachment points, control method,
braking, and layout are not frozen.

The exact ESC identity still needs confirmation before its data are used. The
current manufacturer catalogue distinguishes “Dual 75100” from single-channel
“75100 Pro” products. Until a board/label/receipt identifies it, published Dual
75100 data are recorded only as a candidate match.

## Stage 0 question

> Can our numerical method reproduce the analytically known vertical motion of
> a point mass under gravity and a prescribed, constant, non-negative cable
> tension?

This question intentionally excludes every purchased component. The first model
tests coordinates, signs, units, integration, plots, and energy bookkeeping
before motor complexity can hide an error.

## Coordinate and force convention

- One coordinate `y` in metres.
- `+y` is vertically upward.
- Gravity is `-m g`.
- Cable tension `T` acts upward and cannot be negative.
- Cable paid-out length is not yet a state. The ideal tension source retracts or
  pays out a massless, inextensible line as required to maintain the prescribed
  tension; drum kinematics arrive in Stage 2.
- `y(0) = 0` is an arbitrary reference height.
- Gravitational potential energy is `U = m g y` relative to that height.

The governing equation is:

```text
m y_ddot = T - m g
```

## Primary toy case

```text
mass m             = 10.000 kg
gravity g          = 9.80665 m/s²
constant tension T = 120.000 N
initial y          = 0 m
initial velocity   = 0 m/s
duration           = 2.000 s
```

All values are synthetic Grade-D teaching inputs except standard gravity. They
make no claim about wearer mass or hardware capability.

### Hand solution

```text
acceleration a(2 s)        = 2.19335 m/s²
velocity v(2 s)            = 4.38670 m/s
position y(2 s)            = 4.38670 m
kinetic energy K(2 s)      = 96.21568445 J
potential energy U(2 s)    = 430.18831555 J
cable work W_T(2 s)        = 526.40400000 J
energy residual W_T-K-U    = 0 J analytically
```

Since the acceleration is constant:

```text
a = T/m - g
v(t) = a t
y(t) = 1/2 a t²
```

## Equilibrium control case

Set `T = m g = 98.0665 N` with the same initial conditions. The mass should
remain at `y = 0` and `v = 0` for the full two seconds. This catches force-sign
and gravity mistakes immediately.

## Outputs required from Stage 1

- time;
- position, velocity, and acceleration;
- prescribed tension and gravitational force;
- kinetic and gravitational potential energy;
- cumulative cable work;
- absolute and normalized energy residual;
- analytic-versus-numerical error;
- solver settings and time-step/tolerance convergence table.

## Acceptance criteria for Stage 1

1. Primary-case endpoint errors are at most `1e-8 m` in position and
   `1e-8 m/s` in velocity.
2. Equilibrium-case drift is at most `1e-10 m` and `1e-10 m/s` over two
   seconds.
3. Normalized work-energy residual is at most `1e-10`, using
   `max(1 J, |W_T|)` as the denominator.
4. Halving the chosen maximum integration step changes endpoint position by
   less than `1e-9 m` and endpoint velocity by less than `1e-9 m/s`.
5. The implementation rejects negative prescribed tension.
6. Every plot declares units and sign convention.
7. The numerical result, hand result, and plain-language interpretation agree.

These thresholds apply only to this exceptionally simple smooth problem. Later
slack/contact stages will need physically appropriate tolerances.

## Machine-readable artifacts

- Scenario: [`simulation/scenarios/stage_01_toy_1d.json`](../simulation/scenarios/stage_01_toy_1d.json)
- Component/design ledger: [`simulation/data/components.yaml`](../simulation/data/components.yaml)
- Source register: [`simulation/data/sources.md`](../simulation/data/sources.md)

## Open facts that do not block the toy model

- exact 63100 shaft option/SKU;
- exact Dual 75100 board revision and firmware;
- chosen battery voltage/cell/pack;
- target wearer/payload anthropometry;
- performance objective and allowed acceleration/jerk;
- gearbox, drum, cable, brake, frame, and anchor selections;
- harness model, attachment coordinates, and body load criteria.

They remain explicitly unknown in the ledger and will become gates only before
the first stage that consumes them.

## Stage 0 gate checklist

- [x] Question is singular and testable.
- [x] Coordinate/sign convention is explicit.
- [x] Every toy input has a value, unit, and confidence status.
- [x] Hand solution is recorded.
- [x] Outputs and numerical acceptance criteria are recorded.
- [x] Bought constraints and open design variables are separated.
- [x] User understands and approves the specification for Stage 1 implementation.
