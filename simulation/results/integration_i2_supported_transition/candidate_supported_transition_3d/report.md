# Integration Gate I2-2B supported transition report

- Development acceptance: **PASS (16/16)**
- Hardware predictive: **NO**
- Support release or unsupported ascent authorized: **NO**

I2-2B starts at the sealed I2-1 state and performs the first force-driven motion. It retains a declared support boundary throughout: braced fixture, finite ground contact, or finite compliant wall pad.

## Nominal sequence

| Event | Elapsed I2-2B time (s) |
|---|---:|
| `state_brake_release_clutch_retained` | 0.250 |
| `state_controlled_proof_tension_reduction` | 0.600 |
| `low_tension_settled` | 10.635 |
| `state_brace_to_ground_transfer` | 10.635 |
| `brace_load_zero_ground_support_and_low_tension_verified` | 13.630 |
| `state_force_driven_ground_approach` | 13.630 |
| `compliant_wall_contact_confirmed` | 39.515 |
| `state_ground_to_cable_wall_load_transfer` | 39.515 |
| `full_vertical_cable_load_and_wall_contact_settled` | 47.230 |
| `state_supported_brake_hold` | 47.230 |

## Final supported state

- Final line tension: `801.127 / 801.127 N`; recomputed full-support target `801.127 N`.
- Final wall normal and penetration: `163.308 N`, `5.444 mm`.
- Final ground normal: `0.000000 N`; the ground boundary remains available but unloaded.
- Final COM speed and body angular speed: `1.200e-13 m/s`, `1.867e-12 rad/s`.

## Dynamic maxima

- Peak line tension/current: `801.21 N`, `23.45 A`.
- Ground/wall utilization: `79.5%`, `21.9%`.
- Wall force/penetration: `190.5 N`, `6.30 mm`.
- Body speed/angular speed: `0.350 m/s`, `0.152 rad/s`.
- Motor/ESC temperature: `25.38 / 25.65 deg C`.

## Numerical and invariant checks

- State import max error: `0.000e+00`.
- Cable/endpoint residual: `4.381e-12`.
- Linear/angular momentum residual: `7.555e-13 N s`, `1.206e-11 N m s`.
- Mechanical-energy residual: `1.241e-02 J`.
- Half-step final-position/peak-tension/event-time differences: `2.351e-08 m`, `1.296e-01 N`, `3.553e-15 s`.

## Fault cases

| Case | Detected fault | Terminal | Observed duration (s) |
|---|---|---|---:|
| `support_feedback_loss` | `SUPPORT_FEEDBACK_LOSS` | `I2_2B_FAULT_STOPPED` | 3.000 |
| `right_encoder_stuck` | `RIGHT_ENCODER_DISAGREEMENT` | `I2_2B_FAULT_STOPPED` | 15.130 |
| `right_keeper_feedback_loss` | `RIGHT_KEEPER_FEEDBACK_LOSS` | `I2_2B_FAULT_STOPPED` | 11.000 |
| `wall_contact_sensor_stuck_low` | `WALL_CONTACT_SENSOR_DISAGREEMENT` | `I2_2B_FAULT_STOPPED` | 40.320 |
| `remote_heartbeat_loss` | `REMOTE_TIMEOUT` | `I2_2B_FAULT_STOPPED` | 10.250 |
| `excessive_motion_command` | `COMMAND_RANGE_REJECTED` | `I2_2B_FAULT_STOPPED` | 2.000 |
| `right_tension_bias_low` | `LINE_TENSION_MISMATCH` | `I2_2B_FAULT_STOPPED` | 22.560 |

## Acceptance checks

- [x] `sealed_state_import_is_field_exact`
- [x] `nominal_reaches_supported_brake_hold`
- [x] `no_support_release_or_unsupported_ascent`
- [x] `body_motion_is_force_driven_not_prescribed`
- [x] `clutches_remain_verified_locked`
- [x] `cable_transport_and_endpoint_pairs_close`
- [x] `multibody_joint_closure_stays_bounded`
- [x] `final_body_is_at_wall_and_settled`
- [x] `tension_control_stays_inside_dynamic_gates`
- [x] `ground_and_wall_contacts_stay_inside_declared_gates`
- [x] `receiver_retention_survives_transition`
- [x] `drive_current_speed_and_limiter_stay_nominal`
- [x] `momentum_and_energy_ledgers_are_bounded`
- [x] `all_injected_faults_are_detected_and_coordinated_stopped`
- [x] `fault_cases_never_release_support`
- [x] `time_step_refinement_is_converged`

## Model boundary

The articulated body remains a continuous 26-state 3D model. A5B already resolved projectile impact and keeper closure at microsecond-scale contact steps; I2-2B therefore uses an explicit rigid keeper constraint at each exact sealed projectile pose and recomputes receiver reactions at every force evaluation. The body-to-wall pad remains compliant and unilateral.

The 0.33 kg m^2 output inertia remains a generalized controller coordinate. Separate motor, gear, capstan and brake inertias are not known, so physical drivetrain angular momentum and housing reaction are not claimed. Distributed cable physics, gait/feet, anatomical wall-pad pressure, actual harness routing, and structure remain future gates.
