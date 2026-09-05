# Stage 3 Numerical Result - PASS

**Machine/model checks:** PASS  
**Hardware-data gate:** OPEN  
**Stage 3 user gate:** PENDING

## Question

Can a provisional battery, inverter, and curve-calibrated Flipsky 63100 140KV
motor produce the Stage 2 torque command as speed rises, and which electrical
limit becomes active first?

## Model added

The Stage 2 mechanics are unchanged. Stage 3 adds a synthetic 12S battery with
voltage sag and state of charge, an averaged inverter, motor back EMF,
curve-calibrated resistance, provisional inductance, a first-order current loop,
explicit current/voltage limits, and a battery-to-payload energy ledger.

This remains a positive-motoring teaching model. It excludes regeneration,
backdriving, thermal states, phase-resolved commutation, wiring losses, and real
cell/BMS behavior.

## Primary two-second case

| Quantity | Result |
| --- | ---: |
| Initial hold current | 14.853282 A |
| Final motor current / torque | 18.166667 A / 1.200000 N m |
| Final speed | 4.205244 m/s (4818.854 rpm motor) |
| Final position | 4.194757 m |
| Final bus voltage / battery current | 47.323648 V / 15.191415 A |
| Final line tension | 119.145415 N |
| First active limit | none |

Stage 3 ends slightly behind the ideal Stage 2 position because the current
loop starts at the gravity-hold current and takes finite time to reach the
commanded torque current.

## Deliberate voltage-ceiling case

The same torque command is held for five seconds. The requested motor voltage
first exceeds the inverter's provisional voltage budget at
`t = 2.377 s`. At five seconds the current has
fallen to 14.852502 A and the acceleration is
-0.000496 m/s^2, so the system approaches the
speed at which it can only support the payload against gravity.

## Five-second energy audit

| Destination | Energy |
| --- | ---: |
| Battery chemical energy | 2942.810474 J |
| Battery internal loss | 50.095869 J |
| Inverter loss | 111.031438 J |
| Motor internal loss | 385.967236 J |
| Gearbox loss | 356.572796 J |
| Stored mechanical + magnetic energy | 2039.143135 J |
| Residual | -1.016e-07 J |

## Machine acceptance checks

- [x] `manufacturer_no_load_point_reproduced`
- [x] `manufacturer_curve_torque_reproduced`
- [x] `manufacturer_curve_power_reproduced`
- [x] `manufacturer_curve_efficiency_reproduced`
- [x] `stage_2_steady_torque_reduction`
- [x] `primary_energy_balance`
- [x] `voltage_case_energy_balance`
- [x] `primary_has_no_limit_saturation`
- [x] `voltage_case_activates_voltage_limit`
- [x] `motor_current_limit_respected`
- [x] `esc_current_limit_respected`
- [x] `battery_current_limit_respected`
- [x] `step_halving_position_change`
- [x] `step_halving_velocity_change`
- [x] `invalid_parameters_rejected`
- [x] `esc_bus_voltage_range_contains_candidate_battery`
- [x] `every_saved_sample_exposes_limit_flags`

## Hardware-data gate (intentionally not passed)

- [ ] `exact_owned_esc_identity_resolved`
- [ ] `candidate_battery_has_exact_cell_and_pack_data`
- [ ] `motor_inductance_measured_or_exact_model_sourced`
- [ ] `motor_pole_pairs_known_for_erpm_check`

The exact owned ESC variant/revision, exact battery cells and topology, motor
inductance, and motor pole-pair count are still unknown. The current results
therefore validate the model structure and example arithmetic, not the final
hardware design.

The manufacturer maximum-output curve point is used only as a calibration
check. Its 163 A exceeds the product-page 100 A maximum and is never treated as
an allowed operating point.
