# R13 integration work — not a completion seal

R13.a now couples fixed-material distributed cable, elastic end connectors
and body-mounted finite-radius guides directly to the existing 26-state
articulated-body force kernel. All forces are evaluated at common RK stages.
The body receives connector moments and guide force/moment reactions;
guide velocity and orientation come from that same evolving body state.

The first campaign passes energy, linear/angular momentum, joint-gap and
50 randomized full-state JSON restart gates. Source and configuration hashes
bind the restart. This is a meaningful physical feedback bridge, not yet
the storage/drive/payout integration promised by R13.

Two 2 ms experiments (elastic end connector and mounted guide) have maximum
energy residual 6.9e-9 J. Fine-step cable velocity changes are about 1.1e-6
m/s and halve on refinement; do not assume fourth-order convergence through
slack/contact transitions. Five focused tests additionally check disabled
coupling against the old body kernel and reject duplicate endpoint ownership.
The cable coefficients in these bridge experiments are deliberately soft;
these are coupling tests, not a supported 120 kg ascent qualification.

Full regression at this substep: **862 tests, zero failures/errors/skips**,
exact discovered/executed IDs, unchanged source manifests, 331.5 s.
Evidence: `simulation/results/r13a/full-verification/regression.json`.

![Saved-state bridge checks](../simulation/results/r13a/body-cable-checks.png)

## Required remaining R13 substeps

- **R13.b — rotor/carrier ownership:** use one physical motor rotor shared
  by electrical and mechanical evolution. Carrier inertia must account for
  locked rotor inertia only once, then include relative rotor spin and
  gyroscopic coupling. Adding only an opposite motor torque to the old body
  would not be sufficient during arbitrary 3D rotation.
  The carrier/rotor and joint equations are now integrated and tested:
  [ownership report](r13-rotor-ownership.md), 36 focused dependency tests.
  The actual electrical state connection is part of R13.c, not yet done.
- **R13.c — drive chain on the shared clock:** connect the electrical store,
  motor, compliant gear, independent clutch/limiter/brake and traction rotor.
  Keep the R08 physical fault topology distinct from command loss. Validate
  power and heat across every connection rather than copying output traces.
  A [shared drive connection](r13-drive-connection.md) now runs with static
  holding fixed, longer stopping and mechanical limiter trip/latch tests.
  The ideal trip has explicit physics-tick timing uncertainty, not measured
  cartridge release compliance.
- **R13.d — material-transfer closure:** connect finite storage, feed, guide
  and spatial active cable with continuous material inventory. Moving cut
  momentum includes advected momentum, not tension alone. Guide reactions
  and rotor work must include that term. No artificial endpoint pin or
  prescribed spool speed may substitute for this feedback.
  A [closed 1D ALE inertia/transfer preflight](r13-material-transfer.md) now
  passes, followed by a [closed spatial finite-arc reference](r13-spatial-material-reference.md).
  Distributed/storage integration and stronger spatial campaigns remain open.
  A [closed finite storage-chain reference](r13-wound-storage-reference.md)
  now passes its initial short smooth campaign; distributed traction and the
  actual runtime connection are still required.
  [Nonuniform arc material coordinates](r13-arc-material-reference.md) now
  represent a continuous tension gradient and preserve the interfaces; actual
  pressure/friction evolution and static holding remain unqualified.
  [Separate pressure-dependent sliding and finite static-feasibility references](r13-traction-reference.md)
  now pass their campaigns and a 931-test full regression. Their hybrid
  transition/event integration is still open; this is not the R13 seal.
  A subsequent [evolving hybrid reference](r13-hybrid-traction-reference.md)
  now passes a localized rotor-stop/slip-reversal campaign and exact full-state
  restart checks. Independent event-tolerance refinement now passes all eight
  gates, with velocity differences reducing from 2.295e-8 to 4.086e-9.
  Broader transitions, finite end
  events and the actual distributed/runtime join remain open.
  [World quaternion orientation](r13-world-orientation.md) now crosses pi during
  an evolving friction/brake event campaign and passes 956 full tests.
  [Explicit remaining closure gates](r13-closure-gates.md) include the actual
  candidate's multi-turn route, not just a short single-arc reference.
  A [common articulated/material/rotor force assembly](r13-common-assembly.md)
  now passes 100 seeded force-balance cases and 36 focused dependency tests.
  This closes the instantaneous assembly prerequisite, not evolving supported
  trajectories or the remaining geometry/drive connections.
  [Separated multi-turn geometry and vector surface slip](r13-capstan-helix.md)
  are verified as primitives, not yet a solved multi-turn contact field.
  [Owned distributed free-span nodes](r13-distributed-chain.md) now preserve
  initial mass, energy and momentum under explicit refinement and actually
  evolve. [Contracted inertia derivatives](r13-contracted-inertia.md) reduce
  their cost while retaining the full-tensor reference. Evolving mesh and
  realistic-stiffness campaigns still gate completion.
  The [evolving common articulated/material system](r13-articulated-hybrid.md)
  now passes a finite brake-stop campaign with six localized mode changes and
  exact full-state restart. A [full-inertia inventory impulse](r13-inventory-impact.md)
  is verified separately; boundary localization/holding remain to be joined.
  [Dry drivetrain contacts](r13-dry-links.md) and the
  [common-stage powered join](r13-powered-material.md) now evolve with the
  material state. [Localized electrical switching](r13-switched-material.md)
  covers passive diode, BMS and dump events in short provisional references;
  the mechanical disconnecting-limiter latch and supported seal remain open.
- **R13.e — supported-runtime seal:** import the actual supported geometry
  and complete state, run legacy-off equivalence, boundary restarts, nominal
  and fault refinements, uncertainty budgets and performance checks. Only
  then mark R13 complete and advance to R14.

These are substeps under the fixed R13 ID, not renumbered checkpoints.
The exact R12 linear solver is ineligible during changing material geometry;
it cannot silently stand in for R13.d. Numerical transport discrepancy must
remain separate from physical heat.
