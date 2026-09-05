# Stage 9B-1 routed static 3D harness report

- Development acceptance: **PASS (17/17)**
- Topology: **bilateral rigid pelvic yoke + eight tension-only routed branches**
- Body/runtime advance: **NO**
- Hardware predictive: **NO**
- Motion or support release authorized: **NO**

Stage 9B-1 is a static topology gate. It asks whether one explicit 3D load path can balance the inherited Stage 9A cable loads without hiding forces in a virtual connector. It does not validate a manufactured yoke, a selected harness, or body motion.

## Why the connector changed

- The inherited virtual connector is `-65.5 mm` inside a provisional body proxy.
- Each replacement cable eye moves about `204.2 mm` and has `52.4 mm` minimum proxy clearance.
- The closest sampled yoke member surface has `31.0 mm` clearance.
- This relocation makes every earlier motion result stale. The static inherited cable tensions are reused only as a load case; motion must be rerun from the changed geometry in a later gate.

## Nominal static solution

- Inherited cable tension per side: `807.60 N`.
- Full-yoke force residual: `3.035e-13 N`; moment residual: `4.082e-14 N m`.
- Branch range: `129.44` to `549.17 N`; all eight remain in tension.
- Maximum modeled elastic take-up: `0.979 mm` versus `15.0 mm` provisional travel.

| Branch | Tension (N) | Straight span (mm) | Sized reference length (mm) |
|---|---:|---:|---:|
| `left_waist_front` | 149.38 | 145.6 | 145.4 |
| `left_waist_back` | 129.44 | 143.0 | 142.8 |
| `left_leg_front` | 475.83 | 182.0 | 181.1 |
| `left_leg_back` | 549.17 | 179.3 | 178.3 |
| `right_waist_front` | 149.38 | 145.6 | 145.4 |
| `right_waist_back` | 129.44 | 143.0 | 142.8 |
| `right_leg_front` | 475.83 | 182.0 | 181.1 |
| `right_leg_back` | 549.17 | 179.3 | 178.3 |

## Routed contact and friction

- Finest route mesh: `256` segments per branch; last-refinement maximum length change `0.157 mm`.
- Maximum penetration into an undeclared body proxy: `0.000e+00 m`.
- Maximum declared-proxy chord sag in the displayed polyline: `0.000 mm`; contact vertices themselves remain projected to the surface.
- Body force/moment ledger closure: `1.028e-10 N`, `5.681e-11 N m`.
- Minimum nominal capstan-style stick-capacity margin: `1.463x`.
- Reported pressure is descriptive model output only. There is no comfort, injury, fit, or human-acceptance threshold in this gate.

## 27-case adaptation stress sweep

The sweep combines three harness-fit scales (0.90/1.00/1.10), three yoke halfspans (330/340/350 mm), and three provisional friction coefficients (0.25/0.30/0.35).

- Feasible cases: `27/27`.
- Tension envelope: `59.21` to `586.26 N`.
- Minimum cable-eye/member clearance: `36.9` / `21.0 mm`.
- Minimum friction-capacity margin: `1.237x`.

These are software development gates around provisional dimensions, not tolerance certification or a 120 kg human-use claim.

## Independent cable-load stress sweep

Each inherited cable load is independently multiplied by 0.80/1.00/1.20, producing nine symmetric and asymmetric static load cases.

- Feasible cases: `9/9`.
- Branch tension envelope: `69.92` to `659.84 N`.
- Minimum friction-capacity margin: `1.455x`.
- This is a static imbalance screen, not a transient shock or slack-pickup simulation.

## Acceptance checks

- [x] `sealed_stage09a_and_stage09b0_dependencies_are_fresh_and_field_exact`
- [x] `static_gate_does_not_advance_or_change_parent_runtime`
- [x] `all_numeric_design_inputs_have_declared_provenance`
- [x] `physical_cable_eyes_and_rigid_frame_clear_the_provisional_body`
- [x] `eight_tension_only_branches_close_the_full_rigid_yoke_wrench`
- [x] `routed_webbing_force_and_moment_ledgers_close_on_the_body`
- [x] `declared_contact_is_projected_and_unmodeled_tunneling_is_absent`
- [x] `route_contact_mesh_is_refined`
- [x] `waist_and_leg_wraps_remain_inside_the_tested_stick_capacity`
- [x] `sized_reference_lengths_are_positive_and_inside_adjuster_travel`
- [x] `mirrored_inputs_produce_mirrored_branch_tensions`
- [x] `arbitrary_rigid_transform_preserves_the_static_wrench`
- [x] `fit_frame_and_placement_stress_sweep_remains_feasible`
- [x] `independent_cable_load_and_imbalance_sweep_remains_feasible`
- [x] `connector_relocation_is_explicit_and_invalidates_stale_motion`
- [x] `pressure_is_descriptive_and_has_no_biomechanical_acceptance_gate`
- [x] `motion_support_release_hardware_and_human_use_remain_prohibited`

## Still absent

- rigid yoke material section strength buckling fatigue fasteners welds stitching or certification
- selected harness product geometry webbing weave hysteresis creep wear moisture temperature or manufacturing tolerance
- anatomical soft tissue clothing pressure injury comfort or acceptability criteria
- nonuniform finite-width contact edge loading and measured body surface curvature
- sliding distance heat wear stick-slip transients or adjuster internal geometry
- dynamic frame body motion cable elasticity changes caused by the relocated cable eyes or any support release
- independent head arm leg soft-body or clothing dynamics
- hardware rating procurement human use or real-world safety approval

The next gate must select or parameterize the yoke section, joints, fasteners, webbing terminations and harness interface, then check structural stresses and manufacturability. Only after that static hardware model is sealed should the relocated-eye geometry be reintegrated into the coupled 3D motion model.
