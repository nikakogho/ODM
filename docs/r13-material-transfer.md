# R13.d — material-transfer integration work

R13.d is not complete. The drive/body bridge still owns fixed-material cable.
The new closed two-span preflight is a derivation and verification step toward
continuous feed/storage coupling, not permission to bypass R13's seal.

## Why another inertia check is necessary

Mesh-point velocity and material velocity differ when rope moves through a
guide. The consistent kinetic integral must include that difference; changing
rope length or node masses alone is not sufficient. Coordinate-dependent
inertia and quadratic velocity terms are also used in established ALE reeving
formulations. Their assumptions do not automatically validate this project.
[Escalona and Mohammadi, 2022](https://link.springer.com/article/10.1007/s11071-022-07357-y).

The new preflight uses two material spans with one shared material cut and
five dynamic coordinates: the two material endpoints, translating guide/
carrier, material cut and traction-rotor angle. The entire rope inventory is
closed. The mass matrix comes from exact linear-element kinetic integrals;
complex-step derivatives are independently checked by real finite differences.
Elastic forces include the material-coordinate derivative of stored energy.
No residual is reassigned to damping.

A quasistatic tangential capstan port exchanges work with the rotor and
material flow. Static contact includes the changing velocity constraint.
Friction heat is integrated independently. This point-port approximation is
restricted to a small centrifugal-inertia envelope; detailed finite-arc
contact and 3D carrier rotation are not supplied by this 1D preflight.

## Evidence

Five unit tests cover 200 randomized instantaneous power/positive-inertia
cases, uniform translation through a stationary guide, derivative checks,
closed energy/momentum refinement and passive friction-driven material flow.
An initial finite-difference fixture landed exactly on a slack transition;
the smooth-branch derivative fixture was moved off that transition instead
of weakening its tolerance. The random tests still include slack states.

The campaign uses EA 2.5 MN, 25 m of rope at 0.015 kg/m, a 160 kg translating
carrier surrogate and a 30 mm tangential radius. It preserves exactly 0.375 kg
of modeled rope while material moves between spans. Peak energy errors are
below 2.3e-11 J; momentum errors below 6e-17 kg m/s. Final velocity changes
refine from 2.37e-4 to 5.29e-7 in the tested step sequence. The carrier mass
is an integration test value, not a new hardware-mass decision.

Evidence: `simulation/results/r13d-preflight/summary.json` and `verification/`.
The focused dependency suite passes 26 tests with unchanged sources.

## Remaining R13.d work

A [closed spatial finite-arc reference](r13-spatial-material-reference.md)
now passes initial conservation, material-continuity, free-fall and normal
reaction checks. This is a low-order reference, not the distributed/storage
runtime join. Its first near-straight campaign is too mild to establish a
convergence order; stronger cases and performance work remain.

A [finite helical storage-chain reference](r13-wound-storage-reference.md)
now joins storage/feed/arc/active material in a closed 3D inertia model.
Its short smooth campaign and 28 focused dependency tests pass. This does not
yet replace the distributed cable or join the supported drive/body runtime.

- Extend the closed material/inertia treatment to spatial motion and finite
  guide arcs, retaining the already verified body/rotor reactions.
- Join finite storage and feed to the active rope. Stored material contributes
  translated and rotated mass properties as well as spool spin; scalar reel
  energy alone does not settle that moving-carrier problem.
- Preserve material mass, force/moment and energy ports across that join,
  including payout reversal and capacity limits.
- Retain R10's earlier abrupt-boundary discrepancy as unresolved evidence
  until the corresponding integrated reference comparison settles it.

This remains computer-completable numerical work. No empirical calibration,
hardware specification confirmation or human-use authorization is claimed.
