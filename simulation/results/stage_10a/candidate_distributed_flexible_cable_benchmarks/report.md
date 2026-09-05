# Stage 10A distributed flexible-cable benchmark report

- Development acceptance: **PASS (18/18)**
- Integrated with moving Stage 9B-3 runtime: **NO**
- Hardware prediction or human-use conclusion: **NO**

Stage 10A validates the numerical cable kernel in isolation. The candidate rope properties are editable provisional inputs and are not treated as measurements.

## Axial wave

- Provisional wave speed: `12909.94 m/s`; 25 m one-way travel time `1.9365 ms`.
- Finest fixed-end frequency error: `0.002510%`.
- Measured-versus-discrete period error: `0.000064%`.
- Maximum energy drift: `3.855e-06`; half-timestep period change `1.866e-09 s`.

## Static sag

- 10.0 m span / 10.05 m rest length analytic sag: `0.433770 m`.
- 128-segment extensible sag: `0.433858 m`; relative difference `0.02027%`.
- Maximum node force residual: `7.806e-17 N`.

## Elastic pendulum

- Small-angle reference period: `2.837491 s`; measured `2.838955 s`.
- Period error: `0.05158%`; energy drift `7.500e-14`.
- Maximum elastic extension: `0.1581 mm`.

## Tension and bending operator

- 800 N taut-cable fundamental: `11.546730 Hz`; finest relative error `0.002510%`.
- Pure-bending reduction: `0.018137 Hz`; finest relative error `0.005020%`.
- The provisional bending term contributes negligibly at the present 800 N operating-tension benchmark; this is reported, not hidden.

## 3D kernel invariants

- Internal force residual: `2.274e-13 N`.
- Internal moment residual: `1.878e-12 N m`.
- Rotation / translation errors: `1.455e-11` / `4.428e-09 N`.
- Slack segments carry exactly zero compression; a one-segment taut cable reduces to the existing EA/L law.

## Acceptance checks

- [x] `sealed_stage09b3_dependency_is_fresh_and_passed`
- [x] `distributed_kernel_is_unilateral_and_reduces_to_ea_over_length`
- [x] `distributed_kernel_internal_force_and_moment_close`
- [x] `distributed_kernel_is_rotation_and_translation_covariant`
- [x] `lumped_mass_exactly_preserves_linear_density`
- [x] `axial_mesh_refines_to_continuum_frequency`
- [x] `axial_time_integration_matches_discrete_mode_and_conserves_energy`
- [x] `axial_time_integration_refines_with_half_timestep`
- [x] `catenary_mesh_refines_to_closed_form_sag`
- [x] `catenary_discrete_force_and_endpoint_residuals_close`
- [x] `catenary_length_sweep_changes_sag_and_horizontal_tension_physically`
- [x] `elastic_pendulum_reduces_to_small_angle_period`
- [x] `elastic_pendulum_energy_closes`
- [x] `elastic_pendulum_refines_with_half_timestep`
- [x] `tension_plus_bending_operator_refines_to_continuum_frequency`
- [x] `pure_bending_operator_refines_without_tension_term`
- [x] `property_sensitivity_changes_wave_speed_in_closed_form_direction`
- [x] `stage10a_remains_independent_and_nonpredictive`

## Remaining boundary

- guide, capstan, storage-drum or termination contact
- braid hysteresis, creep, constructional stretch or rate-dependent measured rope behavior
- air drag, aerodynamic galloping, wet or temperature-dependent cable properties
- contact with body, wall, obstacles or a severed cable whip
- integration with the moving body, winches or attachment system

## Decision

Passing Stage 10A allows Stage 10B guide/termination/capstan development. It does not yet place the distributed cable into the moving body model and does not validate the provisional rope properties.
