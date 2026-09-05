# Stage A6 detailed attachment and target-uncertainty report

- Development acceptance: **PASS (19/19)**
- Hardware prediction, support release or human-use conclusion: **NO**

## Imported boundary

The nominal offset, orientation and incidence are copied field-exactly from the sealed A5B contact result. This stage does not advance or reset the continuous runtime; it is a candidate target/contact submodel for later integration.

## Nominal detailed contact

- Classification: `CAPTURED_RETAINED`.
- Peak force / total penetration / duration: `3612.3 N` / `17.18 mm` / `4.864 ms`.
- Restitution: `0.8763`; energy residual `8.291e-11`; momentum residual `1.135e-15` relative.
- Keeper closes at `2.500 ms`; capacity after `10000` modeled cycles is `3680.0 N`.
- Development pull capacity factor is `1.519x` against a required `1.400x` provisional screen.

## Failure cases

- `nominal_a5b_geometry` -> `CAPTURED_RETAINED`
- `left_mirror_nominal` -> `CAPTURED_RETAINED`
- `near_left_lip_marginal` -> `MARGINAL_RETAINED`
- `outside_right_lip` -> `GEOMETRY_MISS`
- `alignment_outside_gate` -> `GEOMETRY_MISS`
- `incidence_outside_gate` -> `GEOMETRY_MISS`
- `below_speed_gate` -> `SPEED_WINDOW_MISS`
- `above_speed_gate` -> `SPEED_WINDOW_MISS`
- `slow_keeper_bounce` -> `BOUNCE_NO_CAPTURE`
- `weak_keeper_pullout` -> `PULLOUT`
- `high_energy_damage_screen` -> `DAMAGE_SCREEN`
- `soft_wall_damage_screen` -> `DAMAGE_SCREEN`
- `stiff_wall_peak_force` -> `CAPTURED_RETAINED`

## Uncertainty campaigns

- Deterministic grid: `2835` cases; `{'GEOMETRY_MISS': 1610, 'SPEED_WINDOW_MISS': 490, 'CAPTURED_RETAINED': 294, 'MARGINAL_RETAINED': 441}`.
- Halton campaign: `4096` cases; `{'MARGINAL_RETAINED': 426, 'CAPTURED_RETAINED': 623, 'GEOMETRY_MISS': 2579, 'SPEED_WINDOW_MISS': 357, 'BOUNCE_NO_CAPTURE': 111}`.
- Retained fraction over the deliberately broad Halton box: `25.61%`. This is not a real-world probability because no input distribution has been measured.

## Acceptance checks

- [x] `a5b_dependency_hashes_integrity_and_boundary_are_fresh`
- [x] `stage_a6_remains_simulation_only_without_advancing_or_releasing_support`
- [x] `series_hertz_layer_force_identity_closes`
- [x] `elastic_zero_damping_reference_returns_energy`
- [x] `nominal_contact_energy_and_momentum_ledgers_close`
- [x] `contact_timestep_refinement_is_bounded`
- [x] `hertz_speed_scaling_reduction_is_bounded_against_detailed_sweep`
- [x] `nominal_a5b_geometry_is_captured_retained_and_screened`
- [x] `geometry_speed_and_marginal_boundaries_are_explicit`
- [x] `late_keeper_produces_bounce_not_false_capture`
- [x] `weak_keeper_produces_pullout_not_false_retention`
- [x] `high_energy_and_soft_wall_damage_screens_trip`
- [x] `stiff_wall_response_increases_peak_force`
- [x] `keeper_cycle_degradation_and_development_factor_are_explicit`
- [x] `operational_proof_deflection_is_bounded_without_structural_proof_claim`
- [x] `grid_and_halton_campaigns_expose_multiple_failure_regions`
- [x] `all_27_material_rate_sensitivities_are_finite`
- [x] `left_right_mirror_preserves_all_scalar_contact_results`
- [x] `damage_outputs_remain_provisional_proxies_not_structural_validation`

## Remaining boundary

- selected_wall_or_receiver_material_constitutive_curves
- mesh_resolved_stress_fracture_delamination_or_fastener_failure
- measured_contact_damping_restitution_or_rate_temperature_dependence
- surface_roughness_wear_contamination_water_or_corrosion
- continuous_flight_contact_retrieval_timeline
- hardware_certification_or_human_safety_prediction

## Decision

Passing A6 means the attachment submodel distinguishes geometric miss, speed-window miss, marginal retention, late-keeper bounce, pullout and provisional damage-screen outcomes. It does not prove the wall, receiver, projectile or keeper. Selected material coupons and fixture tests remain mandatory before hardware prediction.
