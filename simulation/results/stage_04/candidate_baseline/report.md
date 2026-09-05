# Stage 4A Parameterized Sizing Screen

**Development checks:** PASS  
**Hardware-prediction gate:** OPEN  
**User gate:** PENDING

This algebraic screen consumes the scenario file rather than hard-coding mass,
gear ratio, battery, drum, cable, or operating requirements. Replacing an input
changes the forces, torque, current, speed, voltage, capacity, and pass/fail
checks without changing model code.

## Current provisional requirement and candidate

- Maximum person mass: 120 kg
- Provisional carried system allowance: 15 kg
- Evaluated moving mass: 135.000 kg
- Candidate battery: synthetic 18S
- Candidate gearbox: synthetic 30:1, 80% worst-case motoring efficiency
- Drum: 25 mm core, 65 mm flange radius, 120 mm usable width
- Cable: synthetic 4 mm, 2500 N working-load input

These are design variables, not selected products or safety-approved values.

## Most demanding declared case

The provisional single-line transient case requests
`2188.347 N` per line. At a full drum it
requires:

| Quantity | Value |
| --- | ---: |
| Gearbox output torque | 142.243 N m |
| Motor torque | 5.927 N m |
| Motor current | 83.816 A |
| Motor speed | 881.474 rpm |
| Loaded battery current | 28.019 A |

The approximate discrete-layer spool capacity is
`76.341 m` per side versus a provisional 25 m
requirement.

## Checks

- [x] `maximum_person_mass_is_at_least_120_kg`
- [x] `all_load_cases_respect_motor_and_esc_current`
- [x] `all_load_cases_respect_motor_and_gearbox_input_speed`
- [x] `all_load_cases_respect_gearbox_output_torque`
- [x] `all_load_cases_respect_candidate_cable_working_load`
- [x] `all_load_cases_fit_inverter_voltage_budget_at_minimum_battery_ocv`
- [x] `all_load_cases_respect_candidate_battery_current`
- [x] `drum_stores_required_cable_length`
- [x] `drum_core_respects_cable_minimum_bend_radius`
- [x] `battery_voltage_range_is_inside_candidate_esc_range`
- [x] `unknown_exact_inputs_remain_explicit`

## Meaning of the pass

This pass establishes only that one provisional parameter set clears the
declared algebraic envelopes. The transient multiplier, cable working load,
gearbox rating, battery model, thermal capacity, fatigue, anchor capacity,
harness loads, redundancy, and human-injury criteria are not validated.

Exact unknown inputs remain machine-visible and keep the hardware-prediction
gate open.
