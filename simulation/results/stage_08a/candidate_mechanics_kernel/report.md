# Stage 8A run report

- Scenario: `stage_08a_constrained_two_body_dual_cable_3d`
- Run: `candidate_mechanics_kernel`
- Development acceptance: **PASS**
- Hardware predictive: **NO**

| Case | Status | final COM x / y / z (m) | peak L / R tension (N) | peak relative rotation (deg) | max joint gap (mm) |
|---|---|---:|---:|---:|---:|
| planar_centered_stage07_reduction | completed | 0.000 / 0.500 / 0.000 | 892.6 / 892.6 | 0.00 | 0.0000 |
| planar_shift_right_stage07_reduction | completed | -0.045 / 0.481 / 0.000 | 1191.5 / 1447.9 | 11.89 | 0.0000 |
| symmetric_out_of_plane_anchor_pair | completed | 0.000 / 0.499 / 0.000 | 906.8 / 906.8 | 1.19 | 0.0000 |
| right_pickup_forward_0_12m | completed | -0.043 / 0.457 / -0.098 | 992.2 / 1017.3 | 20.08 | 0.0000 |
| right_pickup_backward_0_12m_mirror | completed | -0.043 / 0.457 / 0.098 | 992.2 / 1017.3 | 20.08 | 0.0000 |
| generic_noncoplanar_two_cable_equilibrium_rejected | deliberately rejected | - | - | - | - |
| planar_geometry_rotated_30deg_about_vertical | completed | 0.000 / 0.500 / 0.000 | 892.6 / 892.6 | 0.00 | 0.0000 |
| right_line_cut_3d | completed | -3.787 / 0.271 / -1.152 | 2023.6 / 891.4 | 15.15 | 0.0000 |
| free_fall_3d | completed | 0.750 / 0.774 / -0.000 | 0.0 / 0.0 | 0.00 | 0.0000 |
| torque_free_principal_axis_spin | completed | -0.000 / 1.000 / 0.000 | 0.0 / 0.0 | 0.00 | 0.0000 |

## Acceptance checks

- [x] `all_expected_dynamic_cases_are_feasible`
- [x] `masses_and_planar_inertias_preserve_stage07`
- [x] `centered_planar_case_reduces_to_stage07`
- [x] `shifted_planar_case_reduces_to_stage07`
- [x] `coordinate_rotation_preserves_solution`
- [x] `out_of_plane_pickup_mirror_is_symmetric`
- [x] `ball_joint_constraint_is_bounded`
- [x] `quaternions_remain_normalized`
- [x] `harness_force_and_moment_close`
- [x] `linear_and_angular_momentum_ledgers_close`
- [x] `energy_ledgers_close`
- [x] `free_fall_matches_analytic_3d_solution`
- [x] `torque_free_principal_spin_preserves_rate_and_momentum`
- [x] `line_cut_is_explicit_and_surviving_tension_bounded`
- [x] `generic_two_cable_noncoplanar_equilibrium_is_rejected`
- [x] `all_command_profiles_finish`
- [x] `time_step_refinement_is_converged`

## Interpretation

Stage 8A verifies the 3D mechanics kernel only. It does not yet couple the Stage 5 motor, battery, brake, clutch, controller or thermal states, and it does not represent the detailed harness or launch system.
