# Stage 6 run report

- Scenario: `stage_06_two_independent_cables_2d_point_mass`
- Run: `candidate_two_cable_geometry`
- Acceptance: **PASS**

| Case | outcome | final x (m) | final y (m) | peak left (N) | peak right (N) | peak speed (m/s) |
|---|---|---:|---:|---:|---:|---:|
| symmetric_vertical_lift | COMPLETED | 0.0000 | 0.5000 | 910.0 | 910.0 | 0.170 |
| lateral_target_right | COMPLETED | 0.5000 | 0.4000 | 877.5 | 1070.1 | 0.168 |
| lateral_target_left_mirror | COMPLETED | -0.5000 | 0.4000 | 1070.1 | 877.5 | 0.168 |
| right_line_cut_during_lift | COMPLETED | -3.8648 | 0.4202 | 1964.3 | 893.3 | 3.142 |
| single_left_line_pendulum | COMPLETED | -1.9118 | 0.0010 | 1571.7 | 0.0 | 0.200 |
| both_lines_slack_ballistic | COMPLETED | 0.7500 | 0.7742 | 0.0 | 0.0 | 3.268 |
| outside_tension_cone_target | INFEASIBLE_STATIC_TARGET | — | — | — | — | — |

## Acceptance checks

- [x] `symmetric_case_remains_on_vertical_axis`
- [x] `symmetric_case_settles_at_target`
- [x] `mirrored_lateral_targets_are_symmetric`
- [x] `lateral_cases_settle_at_targets`
- [x] `right_line_cut_is_explicit_and_goes_slack`
- [x] `all_two_line_operational_tensions_respect_boundary`
- [x] `all_commanded_reel_speeds_respect_limit`
- [x] `ballistic_slack_case_matches_hand_solution`
- [x] `single_line_case_matches_small_angle_pendulum`
- [x] `outside_tension_cone_target_is_rejected`
- [x] `energy_ledgers_close`
- [x] `time_step_refinement_is_converged`
