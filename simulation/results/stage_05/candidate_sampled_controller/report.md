# Stage 5 run report

- Scenario: `stage_05_sampled_controller_electrical_thermal`
- Run: `candidate_sampled_controller`
- Acceptance: **PASS**

| Case | terminal state | fault | peak tension (N) | peak phase current (A) | regen (J) | brake (J) |
|---|---|---|---:|---:|---:|---:|
| nominal_ascent_and_regen_stop | HOLD | NONE | 1807.1 | 54.52 | 124.24 | 1.15 |
| remote_heartbeat_loss | FAULT_STOP | REMOTE_TIMEOUT | 1972.5 | 54.52 | 0.00 | 0.28 |
| capstan_encoder_stuck | FAULT_STOP | ENCODER_DISAGREEMENT | 2030.4 | 60.00 | 0.00 | 0.03 |
| tension_sensor_stuck_low_during_snag | FAULT_STOP | TORQUE_LIMITER_TRIP | 3433.8 | 93.54 | 0.00 | 44.56 |
| full_battery_regen_unavailable | FAULT_STOP | REGEN_UNAVAILABLE | 2855.6 | 54.52 | 0.00 | 38.61 |
| preheated_motor_derating | HOLD | NONE | 1807.1 | 54.52 | 124.24 | 1.15 |

## Acceptance checks

- [x] `nominal_lifts_and_finishes_held`
- [x] `nominal_regeneration_stays_inside_pack_limit`
- [x] `remote_timeout_is_detected_and_stopped`
- [x] `encoder_disagreement_is_detected_and_stopped`
- [x] `hidden_snag_reaches_mechanical_limiter`
- [x] `full_battery_uses_mechanical_stop_when_regen_unavailable`
- [x] `preheated_motor_derates_current`
- [x] `all_phase_current_limits_respected`
- [x] `all_bus_voltages_respect_esc_range`
- [x] `all_operational_tension_cases_respect_cutout_or_trip`
- [x] `all_output_transients_respect_gearbox_maximum`
- [x] `time_step_refinement_is_converged`
- [x] `external_backdrive_is_not_miscredited_to_input_limiter`
