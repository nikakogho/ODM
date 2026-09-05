# Stage 9B-0 strap/contact component benchmark report

- Development acceptance: **PASS (17/17)**
- Body/runtime advance: **NO**
- Hardware predictive: **NO**
- Motion or support release authorized: **NO**

This gate tests individual mathematical component laws before they are allowed into the routed 3D harness. It does not yet solve the Stage 9A harness network.

## Inherited load and webbing benchmark

- Mean sealed Stage 9A line load: `807.602 N`.
- Provisional axial stiffness: `100000.0 N/m`; analytic extension `8.076 mm`.
- Dynamic final extension error/speed: `1.804e-16 m`, `5.336e-15 m/s`.
- Maximum dynamic energy residual: `7.292e-11 J`; half-step final difference `3.469e-18 m`.

## Parallel branch load sharing

| Case | Left force (N) | Right force (N) | Active branches |
|---|---:|---:|---|
| `equal_branches` | 403.80 | 403.80 | yes/yes |
| `right_2mm_loose` | 603.80 | 203.80 | yes/yes |
| `right_10mm_loose` | 807.60 | 0.00 | yes/no |
| `right_half_stiffness` | 538.40 | 269.20 | yes/yes |

A 2 mm adjustment offset changes an equal 50/50 split to approximately 75/25. At 10 mm the loose branch remains inactive, so the other branch carries the whole modeled load. This is a load-sharing result, not an acceptability conclusion.

## Direct-bridle feasibility warning

- Best left/right direct two-branch equilibrium residual: `7.4%` / `7.4%` of cable force.
- Therefore the Stage 9A virtual 55/45 split cannot be treated as a physical two-strap bridle. Stage 9B-1 needs explicit routed wraps/contact or a different connector topology.

## Frictional wrap

- 500 N tail case: `STICK`; capacity `937.23 N`.
- 250 N tail case: `SLIP`; transferable `468.61 N`; unsupported `338.99 N`.

## Circular contact benchmark

- Descriptive uniform model pressure: `112.17 kPa`; foundation penetration `5.61 mm`; area `0.01508 m²`.
- Finest mesh relative resultant error: `2.789e-06`; rotation covariance error `1.902e-12 N`.
- The pressure number has no injury, comfort, fit, rating or pass/fail threshold.

## Acceptance checks

- [x] `sealed_stage09a_checkpoint_is_fresh_and_field_exact`
- [x] `benchmark_does_not_advance_or_change_parent_runtime`
- [x] `all_measurements_have_declared_units_and_provenance`
- [x] `strap_is_strictly_unilateral`
- [x] `static_webbing_extension_matches_hooke_solution`
- [x] `damped_dynamic_strap_settles_to_static_solution`
- [x] `dynamic_energy_ledger_and_half_step_refinement_close`
- [x] `equal_parallel_branches_split_load_equally`
- [x] `small_adjustment_offset_changes_load_share_without_losing_closure`
- [x] `sufficient_slack_makes_one_branch_inactive_not_compressive`
- [x] `stiffness_asymmetry_changes_share_in_analytic_ratio`
- [x] `naive_direct_two_branch_hardware_mapping_is_explicitly_rejected`
- [x] `friction_wrap_distinguishes_stick_slip_and_zero_friction`
- [x] `circular_contact_resultant_converges_to_membrane_solution`
- [x] `contact_pressure_identity_and_rotation_covariance_close`
- [x] `pressure_is_descriptive_and_has_no_biomechanical_acceptance_gate`
- [x] `routed_harness_motion_and_human_use_remain_explicitly_out_of_scope`

## Still absent

- the complete Stage 9A routed harness network or connector surfaces
- webbing bending torsion weave hysteresis creep wear temperature moisture or stitching
- finite-width edge effects nonuniform curvature or body anatomy
- strap sliding distance heat stick-slip dynamics or one-way adjuster internals
- clothing layers skin tissue pressure injury comfort or acceptability criteria
- independent body-segment motion or any advance of the sealed Stage 9A runtime
- hardware strength rating certification manufacturing tolerance or human use

The next gate is Stage 9B-1: assemble these tested laws on the Stage 9A routes, introduce explicit connector/body surfaces, solve static equilibrium, reject tunneling or compression, and refine strap/contact discretization before any body motion.
