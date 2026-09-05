# Integration Gate I1 run report

- Scenario: `integration_i1_a3_to_stage05_continuous_handoff`
- Run: `candidate_continuous_handoff`
- Acceptance: **PASS**

| Case | terminal state | fault | inherited slack (m) | peak tension (N) | final height (m) |
|---|---|---|---:|---:|---:|
| nominal_continuous_handoff | HOLD | NONE | 0.213698 | 2555.3 | 0.497 |
| moving_output_rejected | FAULT_STOP | HANDOFF_OUTPUT_MOVING | 0.213698 | 0.0 | 0.000 |
| keeper_state_missing | FAULT_STOP | KEEPER_STATE_INVALID | 0.213698 | 0.0 | 0.000 |
| manual_slack_reset_rejected | FAULT_STOP | HANDOFF_LENGTH_DISCONTINUITY | 0.030000 | 0.0 | 0.000 |
| remote_loss_during_pickup | FAULT_STOP | REMOTE_TIMEOUT | 0.213698 | 0.0 | 0.000 |
| receiver_releases_during_seat_check | FAULT_STOP | KEEPER_OPEN_UNDER_LOAD | 0.213698 | 317.4 | 0.000 |
| insufficient_capstan_traction | FAULT_STOP | TRACTION_CAPACITY_BELOW_STATIC_LOAD | 0.213698 | 0.0 | 0.000 |

## Proof interpretation

- 160 kg payload weight: `1569.1 N`
- A3 prescribed receiver qualification load: `2593.6 N`
- Runtime line-path seat check: `300.0 N`
- Mirrored anchor elevation angle: `22.50 deg`
- One-side proof horizontal/vertical force: `2396.2 / 992.5 N`
- Minimum ground-friction coefficient for an unrestrained one-side proof: `4.16`

## Acceptance checks

- [x] `exact_a3_paid_out_length_is_loaded`
- [x] `a3_slack_is_not_reset`
- [x] `nominal_sequence_seats_lifts_and_holds`
- [x] `nominal_respects_operating_limits`
- [x] `moving_output_is_rejected_before_clutch`
- [x] `missing_keeper_state_blocks_retraction`
- [x] `manual_length_reset_is_detected`
- [x] `remote_loss_stops_before_liftoff`
- [x] `keeper_release_under_load_is_detected`
- [x] `insufficient_traction_is_rejected_preflight`
- [x] `runtime_check_is_not_misrepresented_as_structural_proof`
- [x] `time_step_refinement_is_converged`
