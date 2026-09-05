# Stage 9A parameterized 3D human/harness geometry report

- Development acceptance: **PASS (17/17)**
- State advance: **NO**
- Hardware predictive: **NO**
- Motion or support release authorized: **NO**

Stage 9A replaces the four unexplained pickup dots with a person-shaped proxy, two editable harness fit frames, 24 explicit harness landmarks, two derived cable connectors and nine visible routes. It imports the sealed I2-2C pose and loads without advancing its clock.

## What is represented

The torso, head, arms, pelvis and legs are visible geometry proxies. They are not yet independent anatomical bodies: they remain attached to the existing upper/lower rigid-body dynamics. The harness paths are geometric centerlines, not simulated webbing.

- Planned load case: `120.0 kg` person + `40.0 kg` carried system = `160.0 kg`.
- Input/provenance records parsed: `55`.
- Visible routes: `9`; shortest segment `0.1360 m`.
- Static sealed line tensions: left `807.60 N`, right `807.60 N`.

## Exact inherited-boundary checks

- Checkpoint import error: `0.000e+00`.
- Local/world/local transform error: `4.588e-16 m`.
- Declared mirror error: `0.000e+00 m`.
- Detailed connector to inherited fairlead error: `0.000e+00 m`.
- Distributed force closure: `0.000e+00 N`.
- Distributed moment closure: `3.212e-13 N m`.

Each cable force is split 55% to the upper load node and 45% to the lower load node. The connector is the same weighted centroid. That construction preserves both the net force and the moment of the sealed reduced model exactly to floating-point tolerance.

## Editable-input response checks

| Case | Total drawn route (m) | Smallest connector change (m) |
|---|---:|---:|
| `compact_fit_90pct` | 7.2471 | 0.0204 |
| `large_fit_110pct` | 8.6509 | 0.0204 |
| `harness_shift_forward_50mm` | 7.9377 | 0.0499 |
| `harness_shift_right_50mm` | 7.9488 | 0.0500 |

Every edited case preserves its own distributed force/moment closure but no longer matches the sealed nominal fairlead. Each is therefore explicitly marked as requiring a dynamics rerun; the saved I2-2C trajectory is not reused as its result.

A separate `81`-case numerical sweep covers 75–125% independent torso/pelvis scale and ±100 mm common x/z shifts. All coordinates remain finite; worst transform error is `4.942e-16 m`, worst moment closure is `7.407e-13 N m`, and the shortest route segment is `0.1129 m`.

## Acceptance checks

- [x] `sealed_i2_2c_checkpoint_import_is_field_exact`
- [x] `geometry_gate_does_not_advance_time_or_runtime_state`
- [x] `person_plus_carried_mass_preserves_160kg_case`
- [x] `all_numeric_geometry_has_declared_provenance`
- [x] `body_harness_world_local_transforms_roundtrip`
- [x] `declared_left_right_geometry_is_mirrored`
- [x] `detailed_connectors_exactly_match_inherited_fairleads`
- [x] `distributed_load_forces_close_exactly`
- [x] `distributed_load_moments_close_exactly`
- [x] `routes_are_connected_nonzero_and_direction_invariant`
- [x] `required_landmarks_and_route_categories_are_present`
- [x] `arbitrary_rigid_transform_preserves_lengths_forces_and_moments`
- [x] `input_dimension_changes_propagate_without_code_changes`
- [x] `edited_geometry_closes_its_wrench_and_invalidates_stale_motion`
- [x] `broad_fit_and_placement_stress_sweep_remains_numerically_valid`
- [x] `support_release_and_motion_remain_prohibited`
- [x] `strap_contact_and_anatomy_claims_remain_explicitly_out_of_scope`

## What is still absent

- strap stiffness damping tension redistribution sliding friction or one-way adjusters
- body or clothing contact pressure comfort injury or anatomy-based acceptance criteria
- independent head arm leg dynamics; the visible proxies remain attached to the existing upper/lower rigid bodies
- connector dimensions rotations clearances hardware strength or certification
- distributed cable mass sag bending guide contact or winding
- physical motion; the exact I2-2C body cable drive battery and thermal state is not advanced

This is a passed software geometry gate, not evidence that a harness fits, is comfortable, is injury-safe, or is suitable for lifting a person. Stage 9B must add strap mechanics and body/contact representation before any such load distribution can be assessed.
