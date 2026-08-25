# Stage 9B-1 — explicit routed static 3D harness

## Decision

**Development gate passed: 17/17 model checks, 21/21 focused tests and 345/345
full repository tests.** The
candidate is a bilateral rigid pelvic yoke with eight routed, tension-only
webbing branches. It closes the complete static 3D force and moment balance,
clears the current provisional body proxies, remains in the modeled friction
stick region, and passes all 27 fit/geometry/friction cases plus nine
independent cable-load cases.

This is not a manufactured design, a motion result, or a human-safety result.
The yoke section, joints, fasteners, terminations, stitching, selected harness,
soft-tissue response and structural ratings remain unmodeled. The cable eyes
have moved, so all earlier motion results are now explicitly stale and must be
rerun after the static hardware is detailed.

The canonical result is
`simulation/results/stage_09b1/candidate_bilateral_pelvic_yoke_3d`.

## What changed and why

Stage 9A used a weighted connector point to preserve the older reduced body
wrench. Stage 9B-0 showed that joining that point directly to only the upper
and lower strap landmarks cannot balance the actual cable direction: the best
nonnegative two-branch solution leaves a 7.39% force residual.

Stage 9B-1 also finds that the inherited virtual connector lies about `65.5 mm`
inside a provisional body proxy. It therefore cannot simply become a ring at
the same coordinates.

The candidate moves each cable eye approximately `204.2 mm`, gives the cable
eyes `52.4 mm` minimum proxy clearance, and gives the closest sampled yoke
member surface `31.0 mm` clearance in the nominal case. A rigid bilateral yoke
then transfers the two cable loads to four branch types on each side:

1. waist front;
2. waist back;
3. leg front;
4. leg back.

This is the first explicit physical topology in the main harness track. It is
still an editable candidate rather than a selected part.

## Inputs and adaptation contract

The JSON scenario contains the yoke center offset, cable-eye halfspan, rear
crossbar depth, tube envelope, four strap-eye offsets, webbing properties,
contact groups, wrap angles, contact radii, friction and all gate tolerances.
Every physical numerical design value is attached to a declared source record.

The nominal case continues the conservative Stage 9A allocation:

- `120 kg` person;
- `40 kg` carried-system allowance;
- `160 kg` total moving mass in the inherited dynamics;
- approximately `807.60 N` inherited tension in each cable at the sealed pose.

When exact body, harness or fabricated-yoke measurements arrive, they replace
the scenario values. Geometry, branch directions, stiffness, reference lengths,
contact routes, clearances, wrench balance and stress cases are recomputed; the
result is not a fixed animation.

## Static 3D equilibrium model

For cable eye position `r_c`, cable force `F_c`, frame center `o`, branch-eye
position `r_i`, and unit branch direction `u_i`, each load contributes the 6D
wrench

```text
w(r, F) = [ F ; (r - o) x F ]
```

The eight nonnegative branch tensions solve

```text
A T = -sum(w_cable)
T_i >= 0
minimize sum(T_i^2 / k_i)
```

where `k_i = EA/L_i`. Because there are only eight branches, the solver checks
every active-set combination deterministically. No hidden optimizer or
prescribed 55/45 split is used. The nominal solution keeps all eight branches
active:

| Branch pair | Tension per side |
|---|---:|
| Waist front | `149.38 N` |
| Waist back | `129.44 N` |
| Leg front | `475.83 N` |
| Leg back | `549.17 N` |

The full-yoke residual is below `1e-12` in both force and moment in the
canonical run. A hand-solvable six-axis identity case, a required-compression
rejection case, left/right mirror symmetry and an arbitrary rigid transform are
independent tests of the solver.

## Webbing sizing state

Each branch uses the tested Stage 9B-0 unilateral elastic law. Its provisional
reference length is sized from the solved static tension:

```text
L0 = L / (1 + T/EA)
```

The nominal branch tension range is `129.44–549.17 N`. The maximum modeled
elastic take-up is `0.979 mm`, below the provisional `15 mm` adjuster-travel
input. This proves only internal consistency of the candidate static state. It
does not specify a buckle, sewn termination, adjustment procedure or rated
harness.

## Contact and friction model

Each straight eye-to-body branch is sampled and any point entering one of its
declared body proxies is projected to that proxy surface. When adjacent samples
land on different faces of a box proxy, the exact shared box-edge point is
inserted; the displayed/ledger polyline therefore does not cut through the
corner between two valid surface points. Equal-tension turning reactions are
applied at the routed points, so each branch and the full body have separate
force and moment ledgers.

At the finest `256`-segment mesh per branch:

| Check | Canonical result |
|---|---:|
| Last-refinement maximum route-length change | `0.157 mm` |
| Maximum corrected declared-contact penetration | `4.72e-16 m` |
| Maximum declared-surface polyline chord penetration | `8.05e-16 m` |
| Maximum penetration into undeclared proxies | `0 m` |
| Whole-body force closure | `1.03e-10 N` |
| Whole-body moment closure | `5.68e-11 N m` |

Front/back pairs are checked against the capstan stick bound
`T_high/T_low <= exp(mu theta)`. With nominal `mu = 0.30`, the smallest modeled
capacity margin is `1.463x`. The route solution does not yet model sliding
distance, heat, wear, hysteresis or adjuster geometry.

The reported pressure and foundation penetration are descriptive outputs of a
provisional line-contact model. No comfort, injury or acceptability threshold
exists in either the scenario gates or the code.

## Adaptation and stress tests

The 27-case sweep is the Cartesian product of:

- harness fit scale: `0.90 / 1.00 / 1.10`;
- yoke cable-eye halfspan: `330 / 340 / 350 mm`;
- friction coefficient: `0.25 / 0.30 / 0.35`.

All `27/27` cases retain eight tensile branches, close the frame wrench, clear
the provisional body proxies and remain inside the modeled stick capacity.

| Stress envelope | Result |
|---|---:|
| Branch tension | `59.21–586.26 N` |
| Minimum cable-eye clearance | `36.9 mm` |
| Minimum frame-member clearance | `21.0 mm` |
| Minimum friction-capacity margin | `1.237x` |

This is a software sensitivity envelope, not a manufacturing tolerance stack.
The fit scale updates Stage 9A harness landmarks; it does not turn the current
coarse body proxies into measured anatomy.

Each left/right cable load is also independently multiplied by
`0.80 / 1.00 / 1.20`. All `9/9` combinations close the full wrench and remain
inside the modeled friction capacity. Across those cases the branch range is
`69.92–659.84 N`, and the smallest friction margin is `1.455x`. This is a
static imbalance screen, not a transient shock, snag or slack-pickup model.

## What the visualization means

The Stage 9B-1 viewer separates the model into inspectable layers:

- translucent body proxies: collision/contact geometry, not anatomy;
- gray yoke members: the rigid load-transfer topology, not a strength-sized
  tube design;
- orange cable segments: inherited static cable loads redirected to the moved
  eyes;
- colored routed branches: the eight solved tension paths;
- dashed red inherited points: the rejected virtual connector locations;
- force/tension and clearance panels: numerical outputs from the saved run.

The view can orbit, pan, zoom and isolate layers. It displays saved physics
results and never feeds changes back into the solver.

## Verification coverage

The focused suite checks checkpoint hashes and exact runtime inheritance,
declared provenance, hand-solvable and infeasible 6D wrench systems, cable-eye
and frame clearances, unilateral branch activity, reference-length
reconstruction, per-route and whole-body action/reaction ledgers, projected
contact, undeclared-proxy tunneling, route-mesh refinement, capstan identities,
mirror and rigid-transform invariance, live parameter recomputation, all 27
fit/geometry/friction stress cases, nine independent cable-load cases,
forbidden pressure semantics, invalid sources/meshes/topology,
failed-gate sealing, canonical hashes and checkpoint integrity.

The final full regression completed in `1480.363 s` with all `345` tests
passing. This reran every earlier launch/capture, controller, drivetrain,
1D/2D/3D body, supported-motion, Stage 9A geometry and Stage 9B-0 component
test against the new canonical checkpoint.

## What is still missing

The following remain blockers to any stronger claim:

- yoke section material, thickness, buckling, yield, fatigue and mass;
- joint, weld or bolted-connection geometry and stress;
- cable-eye bearings, pins, edge radii and termination load paths;
- selected harness geometry, webbing weave, stitching and adjuster hardware;
- measured friction, stiffness, creep, wear, moisture and temperature behavior;
- finite-width contact, clothing and soft-tissue response;
- manufactured tolerances and exact body/harness fit measurements;
- dynamic effects caused by moving the cable eyes;
- independent backup/fall-arrest and rescue behavior;
- hardware ratings, procurement, certification or human-use approval.

## Next gate

Stage 9B-2 should turn the massless rigid-yoke envelope into an explicit static
hardware candidate. It must parameterize candidate sections, materials, joints,
pins, bearings, fasteners, webbing terminations and manufacturing tolerances;
calculate member/joint reactions and structural margins; and reject geometries
that cannot be fabricated or assembled. Purchased order codes or vendor
drawings remain editable inputs.

After 9B-2 is sealed, Stage 9B-3 should reintroduce the changed cable-eye and
harness geometry into the coupled 3D body/winch model, starting from supported
zero-motion checks and only then advancing dynamics. No old motion checkpoint
may be reused as if the connector had not moved.

## Reproduce

```powershell
python simulation/scripts/run_stage_09b1.py
python -m unittest simulation.tests.test_stage09b1_routed_static_harness_3d -v
python -m unittest discover -s simulation/tests -v
```
