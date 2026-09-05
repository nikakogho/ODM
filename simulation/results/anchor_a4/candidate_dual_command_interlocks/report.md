# Track A4 run report

- Scenario: `anchor_a4_dual_command_interlocks_and_faults`
- Run: `candidate_dual_command_interlocks`
- Acceptance: **PASS**

| Case | final global state | left / right | rewind denied | retraction | final height (m) |
|---|---|---|---:|---|---:|
| nominal_sequential_dual_capture | I1_HOLD | HOLD / HOLD | 0 | yes | 0.497 |
| trigger_held_during_arm | ARM_BLOCKED | SAFE / SAFE | 1 | no | 0.000 |
| misfire_reset_retry_success | I1_HOLD | HOLD / HOLD | 1 | yes | 0.497 |
| partial_launch_recovery_required | RECOVERY_REQUIRED | RECOVERY_REQUIRED / READY_FOR_RETRACTION | 1 | no | 0.000 |
| tether_snag_during_left_flight | RECOVERY_REQUIRED | RECOVERY_REQUIRED / READY_FOR_RETRACTION | 1 | no | 0.000 |
| premature_contact_left | RECOVERY_REQUIRED | RECOVERY_REQUIRED / READY_FOR_RETRACTION | 1 | no | 0.000 |
| left_contacts_but_does_not_capture | RECOVERY_REQUIRED | RECOVERY_REQUIRED / READY_FOR_RETRACTION | 1 | no | 0.000 |
| accidental_rewind_during_flight | I1_HOLD | HOLD / HOLD | 1 | yes | 0.497 |
| capture_switch_stuck_true | RECOVERY_REQUIRED | RECOVERY_REQUIRED / READY_FOR_RETRACTION | 1 | no | 0.000 |
| remote_loss_while_arming | FAULT_LATCHED | FAULT_LATCHED / FAULT_LATCHED | 1 | no | 0.000 |

## Acceptance checks

- [x] `nominal_two_channels_reach_i1_hold`
- [x] `launch_command_never_energizes_rewind_drive`
- [x] `held_trigger_blocks_arming_and_launch`
- [x] `misfire_requires_reset_then_retry`
- [x] `partial_launch_cannot_auto_reset_or_rewind`
- [x] `snag_and_premature_contact_block_rewind`
- [x] `contact_without_capture_blocks_rewind`
- [x] `accidental_early_rewind_is_denied_but_later_valid_request_works`
- [x] `stuck_capture_switch_is_not_accepted_as_qualification`
- [x] `remote_timeout_while_arming_prevents_launch`
- [x] `inherited_i1_limits_remain_respected`
- [x] `controller_step_refinement_is_stable`
