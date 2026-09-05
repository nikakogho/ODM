# Stage 2 Numerical Result - PASS

**Machine checks:** PASS  
**Stage 2 user gate:** PENDING

## Question

How do prescribed motor torque and speed become line force and line speed through
a fixed-radius drum and a reduction gearbox, and how do motor/drum inertias
change the resulting acceleration?

## Conventions and equations

`N = motor speed / drum speed`, so `N > 1` is a reduction.

```text
motor speed = N * drum speed
line speed = drum radius * drum speed
static drive force = efficiency * N * motor torque / drum radius
gearbox input torque = motor torque - motor inertia * motor acceleration
effective mass = payload mass + drum inertia / radius^2
                 + efficiency * N^2 * motor inertia / radius^2
effective mass * acceleration = drive force - payload mass * gravity
```

The `N^2` term is important: a motor rotor looks progressively heavier at the
line as reduction increases.

## Synthetic reference case

| Input | Value |
| --- | ---: |
| Payload mass | 10 kg |
| Motor torque | 1.2 N m |
| Gear ratio `N` | 3:1 |
| Fixed drum radius | 0.025 m |
| Motoring efficiency | 0.85 |
| Motor inertia | 0.0001 kg m^2 |
| Drum inertia | 0.0002 kg m^2 |
| Duration | 2 s |

Every drivetrain value in this table is a Grade-D teaching assumption. It is
not measured Flipsky 63100, gearbox, or drum data.

## Reference result

| Quantity | Result |
| --- | ---: |
| Static torque-map drive force | 122.4 N |
| Gearbox output force during acceleration | 119.819940748 N |
| Actual payload cable tension | 119.145415454 N |
| Reflected rotating mass | 1.544 kg |
| Effective translating mass | 11.544 kg |
| Constant acceleration | 2.10789154539 m/s^2 |
| Position after 2 s | 4.21578309078 m |
| Velocity after 2 s | 4.21578309078 m/s |
| Implied motor speed after 2 s | 4830.93156889 rpm |

The static torque-map force is larger than the dynamic gearbox output because
some prescribed motor torque accelerates the rotor before power reaches the
gearbox. The gearbox output then exceeds payload cable tension because it also
accelerates the drum. The payload still obeys `T_payload - m g = m a` exactly.

## Energy audit at 2 s

| Quantity | Result |
| --- | ---: |
| Motor shaft input work | 607.072765073 J |
| Declared gearbox loss | 89.1414494375 J |
| Mechanical energy increase | 517.931315635 J |
| Residual: input - loss - mechanical | 1.13686837722e-13 J |

The loss is exactly 15% of work entering the gearbox, after motor-rotor
acceleration, because this stage assumes a constant 85% motoring efficiency.
That is bookkeeping for this toy gearbox, not a real loss map.

## Force-speed meaning

At a prescribed motor torque and speed, increasing `N` multiplies drive force
in direct proportion and divides line speed in inverse proportion. Decreasing
drum radius does the same. Their product remains:

```text
drive force * line speed = efficiency * motor torque * motor speed
```

The 6500 rpm value in the sweep is only an algebraic reference. The model does
not yet say that the real motor can produce 1.2 N m at 6500 rpm, and it does not
enforce any torque-speed, voltage, current, or power limit. Those enter Stage 3.

## Stage 1 reduction

With unity efficiency, zero rotor/drum inertia, and motor torque chosen to make
120 N of drive force, the Stage 2 model gives:

| Quantity | Stage 2 reduction |
| --- | ---: |
| Acceleration | 2.19335 m/s^2 |
| Velocity at 2 s | 4.3867 m/s |
| Position at 2 s | 4.3867 m |

These are the Stage 1 hand-solution values.

## Acceptance checks

- [x] `analytic_position`
- [x] `analytic_velocity`
- [x] `energy_balance`
- [x] `force_speed_power_identity`
- [x] `stage_1_zero_loss_zero_inertia_reduction`
- [x] `unity_efficiency_has_zero_declared_loss`
- [x] `unity_efficiency_input_equals_mechanical_energy`
- [x] `step_halving_position_change`
- [x] `step_halving_velocity_change`
- [x] `invalid_parameters_rejected`
- [x] `payload_force_balance`
- [x] `drum_force_balance`
- [x] `motor_power_splits_into_rotor_and_gearbox`
- [x] `gearbox_output_power_equals_efficiency_times_input`
- [x] `backdrive_limitation_explicit`

## Domain boundary

This run is valid only for a taut line moving in the commanded retraction
direction with positive motor input power. Backdriving, payout, braking, and
regeneration reverse the power flow; the same efficiency equation cannot be
reused. This model deliberately rejects a dynamic case that would accelerate
into payout.

Passing Stage 2 verifies the ideal mechanical mapping and energy accounting. It
does not choose a gearbox or drum, predict the purchased 140KV motor, or establish
a safe human load. Stage 3 remains unauthorized until the user approves this
stage.
