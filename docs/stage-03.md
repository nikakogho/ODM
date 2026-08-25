# Stage 3 - 1D Motor, Inverter, and Battery Result

## Gate status

**All 17 machine/model checks pass. The user approved the development gate on
2026-07-19 under the replaceable-input policy. The hardware-prediction gate
remains open.**

## The single question

Can a provisional battery, inverter, and Flipsky 63100 140KV motor model produce
the Stage 2 torque request as motor speed rises, and which electrical limit
becomes active first?

## What Stage 3 adds

The approved Stage 2 mechanics remain unchanged. The new power path is:

```text
battery chemical source
  -> battery resistance and bus-voltage sag
  -> averaged inverter and its loss
  -> motor terminal voltage/current
  -> motor torque, back EMF, and internal loss
  -> gearbox/drum/cable
  -> moving payload
```

The motor is a deliberately simple equivalent terminal model calibrated to the
manufacturer's 48 V curve. It uses the published `0.072 N m/A` torque constant,
plus an equivalent resistance and back-EMF constant chosen to reproduce the
manufacturer's no-load and curve points. The equivalent resistance is **not**
the published phase resistance; the conventions must not be mixed.

The inverter and battery remain provisional. The example battery is a
synthetic 12S, 10 Ah source at 80% state of charge with linear open-circuit
voltage, `0.06 ohm` lumped resistance, and an 80 A discharge limit. It is a
test input, not a purchase recommendation.

## Primary result: requested torque remains available

The primary case commands `1.2 N m` for two seconds using the same `3:1`
gearbox, 25 mm drum, 85% gearbox efficiency, and 10 kg payload as Stage 2.
The motor begins at the current required to hold gravity, then its provisional
5 ms current loop increases current to the commanded value.

| Quantity at 2 s | Result |
| --- | ---: |
| Motor current | 18.166667 A |
| Motor torque | 1.200000 N m |
| Motor speed | 4818.854 rpm |
| Payload speed | 4.205244 m/s |
| Payload position | 4.194757 m |
| DC bus voltage | 47.323648 V |
| Battery current | 15.191415 A |
| Payload line tension | 119.145415 N |
| Electrical limit active | none |

The result is slightly behind Stage 2's ideal `4.215783 m` position because
Stage 2 changes torque instantly, whereas Stage 3's current loop takes finite
time to move from the gravity-hold current to the torque-command current.
Once settled, acceleration is exactly the Stage 2 value of
`2.10789154539 m/s^2`.

## Deliberate voltage-ceiling result

The second case holds the same torque request for five seconds. Speed raises
back EMF until the requested motor voltage exceeds 95% of the sagged DC bus at
`2.377 s`. The inverter can no longer sustain `18.1667 A`, so current and
torque decrease.

At five seconds:

| Quantity | Result |
| --- | ---: |
| Payload speed | 5.077723 m/s |
| Motor speed | 5818.642 rpm |
| Motor current | 14.852502 A |
| Motor torque | 0.961380 N m |
| Acceleration | -0.000496 m/s2 |
| Bus voltage | 47.342583 V |
| Line tension | 98.061542 N |

The final torque is almost exactly the gravity-hold torque. This is why the
payload approaches a nearly constant speed instead of continuing to accelerate.
The limit is a result of the provisional battery, inverter modulation, and
equivalent motor model—not a measured speed limit for the eventual hardware.

## Energy audit

For the five-second case:

| Destination | Energy |
| --- | ---: |
| Battery chemical energy removed | 2942.810474 J |
| Battery internal loss | 50.095869 J |
| Inverter loss | 111.031438 J |
| Motor internal loss | 385.967236 J |
| Gearbox loss | 356.572796 J |
| Mechanical + magnetic energy increase | 2039.143135 J |
| Balance residual | -1.02e-7 J |

The largest normalized residual in either dynamic case is `4.57e-8`, below the
declared `1e-7` acceptance limit.

## Verification

- The model reproduces the manufacturer's 6500 rpm, 1.5 A no-load point at
  48 V exactly by construction.
- Torque, output power, and efficiency at the two selected manufacturer curve
  points remain inside the declared calibration tolerances.
- The published 163 A maximum-output curve point is marked **not allowed**
  because it exceeds the product-page 100 A maximum.
- The settled `1.2 N m` case reduces exactly to the approved Stage 2
  acceleration.
- Halving the step from 1 ms to 0.5 ms and 0.25 ms changes the endpoint only at
  floating-point roundoff for this smooth case.
- Current, voltage, battery-current, and saturation flags are explicit at every
  saved sample.
- All 35 automated tests across Stages 1-3 pass.

## Why the hardware-data gate is open

Four items still prevent a hardware-predictive result:

- the exact owned Dual 75100 variant, hardware revision, and firmware are not
  resolved;
- the final battery cells, series/parallel topology, BMS, resistance curve,
  and discharge/charge limits are not selected;
- the exact motor inductance has not been sourced or measured;
- the motor pole-pair count is unknown, so the ESC's electrical-RPM limit
  cannot be checked.

Thermal limits are intentionally postponed to Stage 5. Stage 3 also excludes
regeneration/backdriving, changing drum radius, cable compliance, and wiring or
connector losses.

## Result bundle

- [Generated report](../simulation/results/stage_03/candidate_baseline/report.md)
- [Machine summary](../simulation/results/stage_03/candidate_baseline/summary.json)
- [Primary time history](../simulation/results/stage_03/candidate_baseline/primary_time_history.csv)
- [Voltage-ceiling history](../simulation/results/stage_03/candidate_baseline/voltage_ceiling_time_history.csv)
- [Motor-curve validation](../simulation/results/stage_03/candidate_baseline/motor_curve_validation.csv)
- [Steady envelope](../simulation/results/stage_03/candidate_baseline/steady_envelope.csv)
- [Convergence table](../simulation/results/stage_03/candidate_baseline/convergence.csv)
- [Time-history plots](../simulation/results/stage_03/candidate_baseline/time_histories.svg)
- [Envelope plots](../simulation/results/stage_03/candidate_baseline/steady_envelope.svg)

## Approval meaning

Approving Stage 3 means the electrical model structure, its provisional example,
and its limitations are understood well enough to proceed to Stage 4. It does
not approve a battery purchase, declare the owned ESC identified, or validate a
human-carrying design.
