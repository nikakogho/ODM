# Anchor Track A5 run report

- Scenario: `anchor_a5_dual_projectile_launcher_tether_target_3d`
- Run: `candidate_dual_projectile_3d`
- Development acceptance: **PASS (15/15)**
- Hardware predictive: **NO**

| Case | Left result | Right result | dual candidate capture | peak body rotation (deg) | peak L / R tether (N) |
|---|---|---|---:|---:|---:|
| single_right_planar_a2_a3_reduction | DISABLED | CANDIDATE_CAPTURE_CLASSIFIED | no | 0.000 | 0.00 / 1.79 |
| nominal_sequential_dual_capture_3d | CANDIDATE_CAPTURE_CLASSIFIED | CANDIDATE_CAPTURE_CLASSIFIED | yes | 0.678 | 2.77 / 1.79 |
| simultaneous_symmetric_dual_capture_3d | CANDIDATE_CAPTURE_CLASSIFIED | CANDIDATE_CAPTURE_CLASSIFIED | yes | 0.000 | 1.79 / 1.79 |
| nominal_rotated_30deg_about_vertical | CANDIDATE_CAPTURE_CLASSIFIED | CANDIDATE_CAPTURE_CLASSIFIED | yes | 0.678 | 2.77 / 1.79 |
| right_yaw_error_outboard_1deg | DISABLED | GEOMETRY_REJECTED_CONTACT_RESPONSE_UNMODELED | no | 0.509 | 0.00 / 1.79 |
| left_yaw_error_outboard_1deg_mirror | GEOMETRY_REJECTED_CONTACT_RESPONSE_UNMODELED | DISABLED | no | 0.509 | 1.79 / 0.00 |
| crosswind_positive_x_12mps | GEOMETRY_REJECTED_CONTACT_RESPONSE_UNMODELED | GEOMETRY_REJECTED_CONTACT_RESPONSE_UNMODELED | no | 0.678 | 2.75 / 1.79 |
| crosswind_negative_x_12mps_mirror | GEOMETRY_REJECTED_CONTACT_RESPONSE_UNMODELED | GEOMETRY_REJECTED_CONTACT_RESPONSE_UNMODELED | no | 0.677 | 2.76 / 1.79 |
| right_target_yawed_30deg | DISABLED | GEOMETRY_REJECTED_CONTACT_RESPONSE_UNMODELED | no | 0.509 | 0.00 / 1.79 |
| right_keeper_disabled | DISABLED | BOUNCED_OR_RELEASED | no | 0.509 | 0.00 / 1.79 |
| right_tether_exhausted_at_5m | DISABLED | TETHER_LIMIT_DETECTED_NO_STOP_LOAD_MODEL | no | 0.508 | 0.00 / 1.79 |
| right_launcher_misfire | DISABLED | MISFIRE | no | 0.000 | 0.00 / 0.00 |

## Acceptance checks

- [x] `approved_a2_a3_a4_and_stage08b_dependencies_are_loaded`
- [x] `planar_3d_flight_reduces_to_a2`
- [x] `planar_3d_capture_classification_matches_a3`
- [x] `nominal_independent_dual_launch_reaches_two_candidate_capture_classifications`
- [x] `i2_handoff_is_explicitly_blocked_until_a5b_continuity_closure`
- [x] `contact_snapshot_contains_actual_3d_flight_state`
- [x] `all_four_receiver_geometry_inputs_change_outcomes`
- [x] `simultaneous_symmetric_recoil_has_negligible_rotation`
- [x] `coordinate_rotation_preserves_the_3d_solution`
- [x] `left_right_out_of_plane_launch_errors_are_mirrors`
- [x] `angled_target_does_not_silently_capture`
- [x] `missing_keeper_does_not_capture`
- [x] `short_tether_detection_and_misfire_are_explicit`
- [x] `quaternions_remain_bounded`
- [x] `time_step_refinement_is_converged`

## Interpretation

A5 puts two independent A1 muzzle-exit handoffs, body-mounted guide points, rigid projectile attitudes, tension-only reduced tethers, body recoil moments, wind and oriented receiver planes on one continuous 3D flight timeline. Each receiver-frame impact is checked against four independent geometry gates, then passed to A3 only as a detached response estimate with prescribed proof disabled.

A5 records the actual contact pose, velocity, attitude, spin, guide state, paid length, payout speed, tension and reduced effective mass. It deliberately does not call this an I2 handoff: A5B must couple contact, one canonical cable, proof, output rotor, drivetrain, controller and the Stage 8B body/harness without resetting any field.

The internal launcher energy source remains the approved A1 muzzle-exit boundary. Flexible tether waves, detailed guide contact, wall structure, the articulated harness body and physical validation remain outside A5.
