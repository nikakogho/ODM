# Stage 10B guide, termination, capstan and storage report

- Development acceptance: **PASS (18/18)**
- Hardware prediction, support release or human-use conclusion: **NO**

## Selected reduced topology

The high-side line runs through guarded guides and a constant-radius loaded traction capstan. Only the 40 N tail reaches the separate level-wound storage spool; storage-layer radius is never used as loaded drive radius.

## Capstan and guides

- Nominal 804.5 N capstan margin: `4.584x`; development 2422.81 N margin `1.522x`.
- Loaded output torque at nominal: `22.935 N m`; torque-power residual `0.000e+00 W`.
- The declared low-friction case fails the development-load stick inequality and is not silently accepted.
- 45 degree nominal guide load: `620.72 N`; support-reaction residual `0.000e+00 N`.

## Termination

- Cable-only / termination / series stiffness: `862069` / `1000000` / `462963 N/m`.
- At 804.5 N, cable extension is `0.933 mm`, termination extension `0.804 mm`.

## Distributed versus reduced dynamics

- Maximum finest-mesh dynamic-stiffness error through 25 Hz: `1.026e-06`.
- Reduced versus continuum error at 10 Hz: `8.867e-11`.
- Slack pickup: raw detailed peak `637.7 N`, final detailed mean `555.55 N`, reduced final `555.56 N`.
- Slack-pickup work/energy/dissipation relative residual: `7.668e-05`.

## Helical low-tension storage

- Detailed capacity: `39.592 m`; reduced capacity difference `0.0213%`.
- 25 m active radius: `57.5 mm`; fleet angle `0.764 deg`.
- Eight-metre launch payout energy-ledger residual: `0.000e+00 J`.

## Supported moving comparison

- Achieved rise `0.4970 m`; peak tension/current `803.2 N / 24.24 A`.
- Relative to Stage 9B-3: tension `-0.154%`, current `-0.090%`.
- Wall support remains, ground remains absent and terminal spring brakes apply.
- This comparison uses the validated low-frequency series-compliance reduction. Full distributed cable nodes are not inserted into the inherited 26-state body integrator.

## Acceptance checks

- [x] `stage10a_and_stage09b3_dependencies_are_fresh_and_passed`
- [x] `capstan_ratio_torque_and_power_match_closed_form`
- [x] `nominal_capstan_sticks_with_declared_margin`
- [x] `low_friction_development_case_is_not_silently_accepted`
- [x] `guide_capstan_law_and_support_reaction_close`
- [x] `guide_keeper_and_bend_diameter_screens_pass`
- [x] `termination_series_compliance_closes_and_stays_bounded`
- [x] `helical_storage_and_reduced_capacity_agree`
- [x] `storage_capacity_fleet_angle_and_energy_ledger_close`
- [x] `storage_remains_low_tension_and_separate_from_loaded_radius`
- [x] `distributed_dynamic_stiffness_refines_to_continuum`
- [x] `low_frequency_reduced_impedance_is_bounded_at_10hz`
- [x] `unilateral_slack_pickup_converges_to_reduced_final_tension`
- [x] `slack_pickup_work_energy_dissipation_ledger_closes`
- [x] `supported_moving_reintegration_completes_without_release_or_ground`
- [x] `supported_moving_reintegration_changes_remain_inside_declared_gates`
- [x] `all_six_friction_guide_and_termination_sensitivities_are_finite`
- [x] `stage10b_remains_nonpredictive_and_preserves_explicit_reduction_boundary`

## Remaining boundary

- measured rope-capstan friction maps over water, dirt, temperature and wear
- measured termination hysteresis, creep, cyclic degradation and rupture
- guide bearing dynamics, groove escape, keeper deformation and rope wear
- cross-layer crushing, random winding, fouling and level-wind actuator faults
- full distributed cable states inside the 26-state Stage 9B-3 body integrator
- launch-to-capture-to-retrieval continuity; this remains for Stage 12A

## Decision

Passing Stage 10B closes Stage 10's equation and reduced-model development gate. Exact friction, termination and winding data remain required before hardware prediction; continuous launch-to-capture-to-retrieval integration remains Stage 12A work.
