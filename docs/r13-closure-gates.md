# R13 closure gates still outstanding

These are substeps of R13, not new R numbers and not passed checkpoints.
The user-requested endpoint remains R33.

The executable, stable stopping-point breakdown is now
[R13.01–R13.22](r13-numbered-substeps.md). The D/E gates below remain the
acceptance obligations; the numbered plan maps every one of them explicitly.

Progress within these still-open gates: the common articulated assembly now
evolves through contact events; dry drivetrain links, the electrical/gear join
and localized electrical switching are implemented in short soft-material
references. This does not close the realistic-stiffness, finite-end, multi-turn,
supported-runtime acceptance requirements below. The mechanical limiter latch
now passes its short event campaign. Motor/gear thermal cooling and resistance
feedback pass short hot/cold partition, refinement and restart tests; useful-
duration thermal qualification, other component temperatures and broader/
compound fault behavior remain open.

| Substep | Required implementation | Evidence needed before acceptance |
|---|---|---|
| D1: common inertia assembly | Expose unprojected material force balance; solve body joint, storage constraints and traction pressure together | Recover standalone material and old articulated-body limits; joint/contact force and power residuals; arbitrary orientation and rotor axes |
| D2: distributed outer spans | Refine free-span material geometry, not merely integration quadrature | 1D/2D limits; successive spatial meshes; slack pickup peak and energy convergence; material-interface continuity |
| D3: finite inventory events | Resolve full/empty storage with a declared end attachment/stop law | Event-time and impulse refinement; rebound/release direction; restart on both sides; no numerical span singularity mislabeled as a physical stop |
| D4: actual multi-turn routing | Represent separated capstan turns and enough storage for the selected inventory | Pitch/clearance, curvature and surface-slip checks; mass/tensor inventory; contact-field refinement; no overlapping circular turns |
| D5: electrical/drivetrain join | Use the same motor, gear, clutch, limiter, brake and traction states as the material solve | Power conjugacy; no duplicated inertia; command loss versus power loss; passive and driven limits; event/restart equivalence |
| E1: supported configuration | Import the actual forward-wall receivers, articulated state and retained support/contact law | Legacy-off equivalence; supported hold and motion; realistic stiffness and declared person/carried mass; no substituted overhead geometry |
| E2: seal campaign | Integrate and stress the complete enabled chain | Nominal/fault/refinement campaigns; source-bound restarts; full regression; practical runtime; explicit unsupported regimes |

## Current uncertainties are not all the same

Numerical uncertainty can be reduced on the computer with independent methods,
refinement and conservation checks. Missing integration must be implemented;
passing isolated component tests does not remove it. Unknown real parameters
(friction, brake release, cable/termination properties, exact purchased variants)
must stay provisional until evidence exists. A physically inadmissible result
must stay a failure or trigger a design change, not a wider solver tolerance.

The present closed material reference costs many wall-clock seconds per
millisecond near mode events. Profiling a single step identifies repeated
configuration-dependent inertia/elastic integration as the dominant work,
not the small linear solve. No real-time or long-endurance performance claim
is currently justified. Optimization must preserve the reference results and
stateless/restart contracts before it is used for broad campaigns.

## Parameter audit item retained

The storage-chain reference embeds the earlier spatial parameter record. Its
`left_mass` field is not a physical mass in this chain: the left point is a
storage-exit mesh coordinate, and the total translational mass is carrier mass
plus right-end mass plus the entire material inventory. The inherited field
must be removed or explicitly deprecated in the consolidated parameter contract;
changing it currently does not add a connector mass. A real finite connector
must be represented as its own physical inertia/connection, not inferred from
that unused inherited field.
