# Integration Gate I2-2A static 3D geometry report

- Development acceptance: **PASS (15/15)**
- Hardware predictive: **NO**
- Motor motion or support release authorized: **NO**
- Recommended path for the next dynamic model: **low-tension ground-supported approach, then designed wall contact**

This is a no-motion wrench comparison from the sealed I2-1 pose. It asks what force and moment another support must supply after the two cable forces and gravity are applied.

## What the current geometry means

At the 300 N-per-line seat proof, the lines supply `226.3 N` upward but also `554.2 N` toward the wall. Friction alone is below its limit, but the required ground center of pressure is `0.506 m` forward of the COM projection, versus the provisional `0.180 m` half-length. Therefore the existing support cannot be interpreted as ordinary feet.

To support all `160 kg` vertically at the present receiver geometry requires `2080.0 N` per line and creates `3842.5 N` of forward pull plus `90.5 N m` of pitch moment. The candidate line/drive screen is not the immediate blocker (`64.4%` utilization); support geometry is.

## Three-path comparison

| Path | Static result | What would make it real |
|---|---|---|
| A. Current receivers + retained support | Full weight passes only if a true structural brace supplies `3842 N`; a 1.5x screen calls for `5764 N`. | Design and validate a body/fixture connection and an external load path; shoes are not that brace. |
| B. Closer/higher receivers | Best of `3843` front-wall geometries cuts forward pull by `99.5%`, but still leaves `19.8 N` and `38.2 N m` unsupported. | A nearly overhead anchor plus revised harness routing, or another contact, is still required. Higher alone is not equilibrium. |
| C. Ground approach + wall contact | All `33` low-tension ground stations and all `41` full-weight wall-ascent stations through `2.0 m` pass the declared static screens. | Dynamically model tension reduction, supported approach, wall-contact acquisition and load transfer before commanding motion. |

## Selected static envelope

The proposed approach tension is `75 N` per line. At the starting pose its worst ground/support-polygon utilization is `62.4%` against an 80% gate. This only proves a stationary wrench can fit inside the provisional ground envelope; it does not model a step or claim that a person can safely walk under tension.

At the wall, full vertical support begins at `801.8 N` per line with `174.8 N` wall normal. After `2.0 m` of rise it uses `897.1 N` per line and `459.7 N` wall normal. These depend directly on the editable 0.45 m COM standoff and 0.60 m contact half-height.

## Acceptance checks

- [x] `sealed_i2_1_provenance_is_current`
- [x] `no_motion_or_support_release_is_authorized`
- [x] `checkpoint_force_replay_matches`
- [x] `force_and_moment_closure_are_exact`
- [x] `mirror_symmetry_closes`
- [x] `analytic_and_vector_solutions_agree`
- [x] `current_proof_is_not_mislabeled_as_feet_only`
- [x] `current_full_support_requires_a_structural_brace`
- [x] `current_full_support_stays_within_candidate_line_screen`
- [x] `revised_sweep_materially_reduces_forward_force`
- [x] `front_wall_receiver_sweep_does_not_fake_airborne_equilibrium`
- [x] `low_tension_ground_approach_static_envelope_passes`
- [x] `wall_contact_supports_full_weight_at_approach_endpoint`
- [x] `requested_wall_ascent_static_envelope_passes`
- [x] `recommended_path_is_explicitly_support_retaining`

## Boundary and next gate

I2-2A issues no motor command and contains no time integration. Its recommendation selects only the geometry/support sequence for I2-2B. I2-2B must start from the sealed I2-1 state, retain support, model brake/clutch/controller transitions and body-ground contact continuously, and fail closed for sensor, contact or tension faults. It may not release ground or wall support merely because this static screen passes.

Human gait, dynamic transfer, wall-pad compliance/pressure, detailed harness routing, distributed cable dynamics and real structure remain outside this result and are listed in the machine-readable summary.
