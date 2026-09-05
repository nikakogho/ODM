# Stage 7 run report

- Scenario: `stage_07_articulated_body_and_reduced_harness_2d`
- Run: `candidate_audited_harness`
- Acceptance: **PASS**

| Case | final COM x / y (m) | peak upper angle (deg) | peak relative joint angle (deg) | peak L / R tension (N) | peak joint force (N) |
|---|---:|---:|---:|---:|---:|
| com_attachment_stage06_reduction | 0.000 / 0.500 | 0.00 | 0.00 | 910.0 / 910.0 | 0.0 |
| centered_harness_vertical_lift | 0.000 / 0.500 | 0.00 | 0.00 | 892.6 / 892.6 | 59.9 |
| pickup_shift_right_0_12m | -0.045 / 0.481 | 110.68 | 11.89 | 1191.5 / 1447.9 | 193.6 |
| pickup_shift_left_0_12m_mirror | 0.045 / 0.481 | 110.68 | 11.89 | 1447.9 / 1191.5 | 193.6 |
| pickup_raised_0_20m | 0.000 / 0.500 | 0.00 | 0.00 | 904.8 / 904.8 | 59.9 |
| right_line_cut_centered_harness | -3.804 / 0.297 | 150.25 | 15.47 | 2133.5 / 879.0 | 306.5 |
| free_fall_articulated_body | 0.750 / 0.774 | 0.00 | 0.00 | 0.0 / 0.0 | 0.0 |
| single_left_line_pendulum | -1.912 / 0.001 | 0.00 | 0.00 | 1571.7 / 0.0 | 0.0 |

## Acceptance checks

- [x] `segment_masses_sum_to_160_kg`
- [x] `com_attachment_reduces_to_stage06`
- [x] `centered_harness_preserves_planar_symmetry`
- [x] `shifted_pickups_are_mirrored`
- [x] `pickup_position_changes_joint_load`
- [x] `harness_resultant_force_closes`
- [x] `harness_resultant_moment_closes`
- [x] `linear_momentum_balance_closes`
- [x] `angular_momentum_balance_closes`
- [x] `energy_ledgers_close`
- [x] `free_fall_matches_hand_solution_and_keeps_pose`
- [x] `pendulum_integrator_matches_small_angle_solution`
- [x] `shifted_pickup_is_explicitly_not_static_equilibrium`
- [x] `all_command_profiles_finish_before_case_end`
- [x] `line_cut_is_explicit_and_rotates_body`
- [x] `joint_soft_limit_not_crossed_in_nominal_sweeps`
- [x] `time_step_refinement_is_converged`
