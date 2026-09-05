# Track A1 run report

- Scenario: `anchor_a1_prescribed_1d_launch_and_payout`
- Run: `candidate_flaked_rope`
- Acceptance: **PASS**

| Case | outcome | arrival (s) | arrival speed (m/s) | peak capstan (rpm) | peak tether tension (N) | energy residual (J) |
|---|---|---:|---:|---:|---:|---:|
| nominal_flaked_horizontal | ARRIVED_AT_TARGET_PLANE | 0.6693 | 13.453 | 4922.6 | 109.3 | 0.000009 |
| minimum_launch_drag | ARRIVED_AT_TARGET_PLANE | 0.6462 | 14.687 | 4943.8 | 108.2 | 0.000008 |
| maximum_launch_drag | ARRIVED_AT_TARGET_PLANE | 0.7322 | 10.559 | 4880.3 | 111.4 | 0.000011 |
| insufficient_launcher_energy | STALLED_BEFORE_TARGET | — | 0.000 | 1696.5 | 15.3 | 0.000000 |
| supported_15_degree_upward | ARRIVED_AT_TARGET_PLANE | 0.6914 | 12.308 | 4905.2 | 108.9 | 0.000009 |
| optional_high_speed_storage_spool | ARRIVED_AT_TARGET_PLANE | 0.7853 | 11.227 | 4073.0 | 185.4 | 0.000005 |
| commercial_1000_rpm_clutch_reference | ARRIVED_AT_TARGET_PLANE | 0.6693 | 13.453 | 4922.6 | 109.3 | 0.000009 |

## Acceptance checks

- [x] `nominal_flaked_case_reaches_target`
- [x] `launch_drag_sweep_remains_explicit_and_monotonic`
- [x] `insufficient_energy_stalls_before_target`
- [x] `upward_supported_case_reaches_target`
- [x] `nominal_custom_output_rotor_speed_screen_passes`
- [x] `commercial_1000_rpm_reference_failure_is_visible`
- [x] `optional_storage_spool_speed_problem_is_visible`
- [x] `motor_and_gearbox_side_remains_stationary`
- [x] `energy_ledgers_close`
- [x] `zero_tether_hand_speed_matches`
- [x] `horizontal_free_recoil_momentum_closes`
- [x] `time_step_refinement_is_converged`
