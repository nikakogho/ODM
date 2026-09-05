# Track A3 run report

- Scenario: `anchor_a3_engineered_receiver_contact_capture`
- Run: `candidate_engineered_receiver`
- Acceptance: **PASS**

| Case | terminal state | contact peak (N) | keeper peak (N) | added slack (m) | final output (rpm) |
|---|---|---:|---:|---:|---:|
| nominal_engineered_receiver | READY_FOR_I1_HANDOFF | 1658.3 | 2734.5 | 0.217 | 0.0 |
| flat_wall_no_receiver | BOUNCED_OR_RELEASED | 1658.3 | 0.0 | 0.079 | 3229.2 |
| keeper_too_slow | BOUNCED_OR_RELEASED | 1658.3 | 0.0 | 0.079 | 3229.2 |
| outside_receiver_throat | BOUNCED_OR_RELEASED | 1658.3 | 0.0 | 0.079 | 3229.2 |
| bad_head_orientation | BOUNCED_OR_RELEASED | 1658.3 | 0.0 | 0.079 | 3229.2 |
| weak_keeper | KEEPER_CAPACITY_EXCEEDED_RELEASED | 1658.3 | 1800.1 | 0.217 | 0.0 |
| receiver_impact_overload | RECEIVER_IMPACT_OVERLOAD | 6005.1 | 0.0 | 0.009 | 3262.0 |
| no_output_brake | CAPTURED_OUTPUT_STILL_MOVING | 1658.3 | 1238.5 | 2.971 | 1520.4 |
| no_proof_load | CAPTURED_UNPROVEN | 1658.3 | 1238.5 | 0.217 | 0.0 |

## Convergence

- Peak contact difference: `1.7241 N`
- Peak keeper difference: `0.0042 N`
- Added-slack difference: `0.000121 m`

## Acceptance checks

- [x] `nominal_reaches_proved_i1_handoff`
- [x] `nominal_proof_stays_within_keeper_capacity`
- [x] `flat_wall_never_becomes_capture`
- [x] `slow_keeper_bounces_or_releases`
- [x] `bad_offset_and_orientation_do_not_capture`
- [x] `weak_keeper_fails_under_proof`
- [x] `impact_overload_is_explicit`
- [x] `missing_output_brake_blocks_ready_state`
- [x] `missing_proof_load_blocks_ready_state`
- [x] `nominal_handoff_preserves_slack_and_stopped_output`
- [x] `normal_impulse_momentum_ledger_closes`
- [x] `time_step_refinement_is_converged`
