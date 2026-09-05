# Stage 9B-3 changed-geometry supported-motion report

- Development acceptance: **PASS (15/15)**
- Physical motion authorization: **NO**
- Support release: **NO**
- Hardware prediction or human-use conclusion: **NO**

The old I2-2C motion is comparison data only. Stage 9B-3 reconstructs the same pre-ascent supported pose with the moved physical yoke eyes, explicit yoke mass distribution and a new cable pretension state, settles that state, and only then repeats the bounded motion.

## Reconstructed boundary

- Worst-case person/system mass remains `160.000 kg` (`120 kg` person + `40 kg` total equipment).
- Stage 9B-2 yoke mass: `9.537 kg`; remaining lower equipment allowance: `10.463 kg`.
- Lower-body COM moves `25.5 mm` after replacing the old point-mass placeholder.
- Nominal cable-eye halfspan: `355 mm`.
- Omitted product-of-inertia ratio: `0.50%`.

The yoke is rigidly reduced to the lower/pelvic body. Stage 9B-1 already established static cable-to-webbing wrench closure, but dynamic strap stretch, slip and body contact migration remain absent.

## Supported reconstruction and numerical reduction

- Four-second zero-command settling displacement: `1.538 mm`.
- Final settling speed: `5.246e-06 m/s`.
- Final segment angular speed: `2.351e-04 rad/s`.
- Full infinitesimal step versus two half steps: `3.899e-16` maximum state difference.

## Nominal changed-geometry ascent

- Achieved rise: `0.4970 m`; final error `0.0030 m`.
- Height overshoot: `60.7 mm`.
- Peak tension/current: `804.5 N / 24.26 A`.
- Peak body speed/angular speed: `0.1505 m/s / 0.0084 rad/s`.
- Minimum wall force: `167.4 N`; ground reaction remains `0.0 N`.
- Mechanical-energy residual: `0.140 J`.

## Comparison with stale virtual-connector motion

- Peak tension: `814.9 -> 804.5 N` (-1.28%).
- Peak phase current: `24.65 -> 24.26 A` (-1.58%).
- Peak body angular speed: `0.0036 -> 0.0084 rad/s`.
The increased rotation is explicitly retained. The baseline is not treated as a valid continuation or as a safety reference.

## Campaigns

- Faults: `7` cases; every detector reaches a supported spring-brake hold.
- Yoke sensitivities: `5` cases spanning 350–360 mm halfspan, ±25% yoke mass and +50% yoke inertia.
- Maximum campaign tension: `968.7 N`, or `40.0%` of the Stage 9B-2 development cable envelope.
- Half-step final-position/peak-tension differences: `4.152e-05 m / 0.098 N`.

## Acceptance checks

- [x] `sealed_stage09b2_and_baseline_dependencies_are_fresh_and_passed`
- [x] `changed_geometry_is_reconstructed_not_field_exactly_continued`
- [x] `worst_case_mass_ledger_remains_120kg_person_plus_40kg_system`
- [x] `stage09b2_yoke_mass_and_nominal_355mm_halfspan_are_imported`
- [x] `physical_pelvic_yoke_eyes_replace_the_rejected_virtual_connector`
- [x] `diagonal_inertia_reduction_reports_and_bounds_discarded_products`
- [x] `infinitesimal_step_reduction_is_converged_and_constraints_start_closed`
- [x] `supported_zero_command_rebuild_settles_before_motion`
- [x] `all_inherited_motion_energy_fault_and_convergence_gates_pass`
- [x] `nominal_changed_geometry_motion_completes_supported_and_brake_held`
- [x] `nominal_control_change_from_stale_baseline_is_bounded`
- [x] `all_declared_faults_are_detected_supported_and_brake_held`
- [x] `all_declared_geometry_mass_and_inertia_sensitivities_complete`
- [x] `dynamic_tensions_remain_inside_stage09b2_static_development_envelope`
- [x] `simulation_scope_retains_wall_support_and_prohibits_hardware_or_human_claims`

## What remains absent

- independent yoke rigid-body degrees of freedom or joint compliance relative to the pelvis
- dynamic strap stretch, sliding, hysteresis, route migration or soft-tissue motion
- full off-diagonal yoke inertia in the present diagonal-inertia body kernel
- distributed cable mass, sag, waves, bending, whip, guides or termination compliance
- nonlinear yoke joints, bolt preload, weld hot spots, fatigue life or impact damage
- measured motor, gearbox, brake, clutch, limiter, harness or body parameters
- support release, free ascent, falls, injury criteria or real-world human use

## Decision boundary

Passing Stage 9B-3 validates only this reduced wall-supported simulation boundary. It does not validate an independent moving yoke, dynamic webbing/body contact, flexible cables, real component maps, free motion, falls, or human use. The next main-track stage is Stage 10A, the flexible-cable benchmark; Track A6 attachment refinement remains separate and must join before Stage 11 fault integration.
