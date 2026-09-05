# Track A2 run report

- Scenario: `anchor_a2_two_dimensional_tethered_projectile`
- Run: `candidate_reduced_tether`
- Acceptance: **PASS**

| Case | outcome | time (s) | terminal y (m) | speed (m/s) | incidence (deg) | peak tension (N) | max sag (m) |
|---|---|---:|---:|---:|---:|---:|---:|
| nominal_33_5_degree | TARGET_INTERSECTION_NO_CAPTURE_MODEL | 0.6445 | 4.4975 | 10.724 | 5.59 | 1.79 | 0.656 |
| low_27_degree | MISSED_TARGET_LOW | 0.6014 | 3.5387 | 11.391 | 0.93 | 1.96 | 0.629 |
| high_40_degree | MISSED_TARGET_HIGH | 0.7051 | 5.5214 | 9.921 | 9.47 | 1.79 | 0.693 |
| large_projectile_drag | TARGET_INTERSECTION_NO_CAPTURE_MODEL | 0.6773 | 4.3654 | 9.676 | 2.19 | 1.79 | 0.654 |
| five_metre_tether | TETHER_EXHAUSTED_BEFORE_TARGET | 0.3257 | 3.5920 | 12.651 | 21.62 | 269.39 | 0.202 |
| midcourse_obstacle | OBSTACLE_INTERSECTION | 0.2480 | 3.1949 | 13.247 | 24.84 | 1.79 | 0.128 |
| vacuum_no_tether | MISSED_TARGET_HIGH | 0.5899 | 4.7657 | 13.144 | 11.97 | 0.00 | 0.000 |
| zero_g_mirror_up | TARGET_INTERSECTION_NO_CAPTURE_MODEL | 0.5399 | 1.7570 | 12.549 | 4.00 | 2.70 | 0.000 |
| zero_g_mirror_down | TARGET_INTERSECTION_NO_CAPTURE_MODEL | 0.5399 | 0.6430 | 12.549 | -4.00 | 2.70 | 0.000 |
| five_m_per_s_headwind | TARGET_INTERSECTION_NO_CAPTURE_MODEL | 0.6507 | 4.5144 | 10.505 | 5.63 | 1.79 | 0.754 |

## Verification

- Vacuum analytic position error: `5.561e-09 m`
- Zero-gravity mirror error: `1.332e-15 m`
- Refined-step target-y difference: `1.117e-08 m`
- Refined-step terminal-speed difference: `2.008e-09 m/s`

## Acceptance checks

- [x] `nominal_finite_target_is_intersected`
- [x] `target_intersection_never_claims_capture`
- [x] `under_and_over_aim_remain_visible_misses`
- [x] `larger_drag_reduces_terminal_speed`
- [x] `short_tether_exhaustion_is_explicit`
- [x] `obstacle_intersection_preempts_target`
- [x] `vacuum_no_tether_matches_analytic_ballistics`
- [x] `zero_gravity_planar_mirror_symmetry_passes`
- [x] `payout_and_sag_outputs_are_finite`
- [x] `time_step_refinement_is_converged`
