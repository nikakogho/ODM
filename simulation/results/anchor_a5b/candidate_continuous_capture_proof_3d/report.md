# Anchor Track A5B run report

- Development acceptance: **PASS (17/17)**
- Hardware predictive: **NO**
- Human-use validation: **NO**

| Case | Terminal | Fault | I2 snapshot | End time (s) |
|---|---|---|---:|---:|
| nominal_supported_dual | READY_FOR_I2_SNAPSHOT | NONE | yes | 6.3352 |
| right_keeper_disabled | FAULT_BLOCKED_I2 | RIGHT_NOT_RETAINED | no | 0.6055 |
| right_catch_brake_failed | FAULT_BLOCKED_I2 | CATCH_BRAKE_FAILED_OUTPUT_MOVING | no | 0.7015 |
| right_clutch_open | FAULT_BLOCKED_I2 | RIGHT_CLUTCH_INTERLOCK | no | 0.6555 |
| standing_support_absent | FAULT_BLOCKED_I2 | SUPPORT_INTERLOCK_OPEN | no | 0.0000 |
| right_tether_end_at_5m | FAULT_BLOCKED_I2 | RIGHT_TETHER_END_STOP | no | 0.3187 |

## Geometry result

At the current 8 m wall geometry, vertical support of 160 kg needs about `2066.1 N` per line and simultaneously creates `3812.5 N` forward pull.
The 300 N-per-line operational check creates `553.6 N` forward and `227.8 N` upward; a provisional braced test-fixture wrench remains active in the snapshot.

## Acceptance

- [x] `a1_3d_handoff_is_state_continuous`
- [x] `a1_launch_linear_and_angular_momentum_close`
- [x] `nominal_ready_for_i2_snapshot`
- [x] `operational_seat_proof_motor_generated`
- [x] `settled_proof_is_spring_brake_held_with_motor_current_decayed`
- [x] `structural_proof_not_claimed`
- [x] `canonical_cable_is_5mm_and_ea_over_l`
- [x] `contact_reaction_closure`
- [x] `tether_internal_force_closure`
- [x] `stationary_current_state_and_one_second_window_pass`
- [x] `stage8_joint_constraint_closed`
- [x] `orientation_gate_has_two_degree_margin`
- [x] `all_declared_faults_block_snapshot`
- [x] `standing_support_is_serialized_and_not_released`
- [x] `wall_geometry_forward_force_is_exposed`
- [x] `zero_duration_i2_is_field_exact`
- [x] `flight_contact_and_proof_refinement_converges`

## Boundary

A5B now provides the declared reduced-state, self-consistency-checked I2 initial snapshot without replaying A3 or resetting the Stage 8 body. The checksum is not authentication or proof of simulation history. It does not authorize lifting: I2 must continue the braced support state and explicitly choose wall traversal, a different receiver geometry, or a body/ground/wall contact model before support release.
The cable is massless in A5B dynamics. Its density is retained only as metadata; distributed cable mass, sag, waves and guide contact are mandatory I2/final-model additions.
The 300 N check is an operational connection check. The old 2.594 kN-per-line load and 22.2 kN structural requirement remain offline fixture/structural qualifications.
