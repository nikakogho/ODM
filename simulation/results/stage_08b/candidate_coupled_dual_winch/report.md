# Stage 8B run report

- Scenario: `stage_08b_coupled_independent_dual_winch_3d`
- Run: `candidate_coupled_dual_winch`
- Development acceptance: **PASS (15/15)**
- Hardware predictive: **NO**

| Case | State / fault | final COM x / y / z (m) | peak L / R tension (N) | peak L / R current (A) |
|---|---|---:|---:|---:|
| centered_nominal_coupled_lift | HOLD / NONE | 0.000 / 0.492 / 0.000 | 968.2 / 968.2 | 34.4 / 34.4 |
| centered_yawed_30deg | HOLD / NONE | 0.000 / 0.492 / 0.000 | 968.2 / 968.2 | 34.4 / 34.4 |
| right_pickup_forward_coupled | HOLD / NONE | -0.051 / 0.448 / -0.109 | 998.4 / 1022.3 | 33.6 / 35.2 |
| right_pickup_backward_coupled_mirror | HOLD / NONE | -0.051 / 0.448 / 0.109 | 998.4 / 1022.3 | 33.6 / 35.2 |
| right_remote_timeout | FAULT_STOP / REMOTE_TIMEOUT | 0.000 / 0.268 / 0.000 | 1041.4 / 1041.4 | 34.4 / 34.4 |
| right_encoder_stuck | FAULT_STOP / ENCODER_DISAGREEMENT | 0.000 / 0.260 / 0.000 | 1040.8 / 1040.8 | 34.4 / 34.4 |
| right_preheated_motor | HOLD / NONE | 0.000 / 0.492 / 0.000 | 968.2 / 968.2 | 34.4 / 34.4 |
| right_insufficient_traction_preflight | PREFLIGHT_REJECTED / RIGHT_TRACTION_CAPACITY_BELOW_STATIC_LOAD | - | - | - |

## Acceptance checks

- [x] `approved_dependencies_are_hash_fresh`
- [x] `nominal_two_axis_lift_reaches_target_and_holds`
- [x] `operational_cases_have_no_ideal_rest_command`
- [x] `independent_axes_share_the_same_physical_cable_state`
- [x] `coordinate_rotation_preserves_coupled_solution`
- [x] `out_of_plane_mirror_preserves_coupled_solution`
- [x] `remote_timeout_coordinates_fault_stop_without_target_override`
- [x] `encoder_disagreement_coordinates_fault_stop`
- [x] `preheated_right_axis_derates_independently`
- [x] `insufficient_right_traction_is_rejected_preflight`
- [x] `all_dynamic_cases_respect_current_tension_speed_and_bus_limits`
- [x] `body_constraints_quaternions_and_harness_splits_remain_bounded`
- [x] `mechanical_and_electrical_ledgers_close`
- [x] `time_step_refinement_is_converged`
- [x] `i1_absolute_length_mismatch_is_not_hidden`

## Interpretation

Stage 8B couples two independent sampled winch axes to the same 3D cable lengths, rates and tensions used by the Stage 8A articulated body. Operational cases contain no ideal cable-length override.

The I1 supervisor pattern and Stage 5 actuator states are retained, but the I1 absolute 8.836 m paid-out path is deliberately not injected into the current approximately 4.4 m Stage 8A reduced-harness geometry. That exact 3D deployment-to-harness path transformation remains an Integration I2 gate.
