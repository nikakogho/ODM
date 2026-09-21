# R30.g3.b bounded gate: actual motion from explicit inputs

`run_explicit_receiver_interval.py` reads a model and fresh-state document,
then runs the existing coupled event/energy-aware plant with the supplied
constant duty, capacities and electrical topology. It does not rebuild the
supported fixture, fit strap lengths or construct its old tracking policy.
This runner currently compares two-segment cases over 0.1-5 ms only.

`work/r30-initial-parameter-checks-v4` preserves the seven instantaneous cases
and ten checks from V3 and exports independently parseable `*-design.json`
and `*-initial.json` pairs. Every exported pair must reconstruct the exact
case model/state. These are explicit fresh assumptions, not altered old runs.

## Tilted lower-inertia trajectory

`work/r30-explicit-tilted-interval-v2` advances the 120 kg person plus 40 kg
equipment case with initial equipment rotation vector (0.04,0,0.05) rad and
assumed dry inertia (1.5,1.5,2.4) kg m2. The controller is deliberately not
retuned: its constant command comes from the explicit initial document.

Three actual solves reach 2 ms: tolerance 1e-7 with 100 us maximum steps,
tolerance 1e-8 with 50 us steps, and the latter split into two 1 ms advances.
All **21 checks pass**, with unchanged sources, in 54.619 s including startup.
The clutch remains locked and brake free. Maximum reported whole-run energy
error is 2.33e-10 J; each subinterval is separately checked to avoid cancellation.

Temporal differences: position 4.45e-15 m, translation rate 2.84e-11 m/s,
corresponding-cell cable material velocity 2.21e-9 m/s, and cable tension
2.16e-7 N. The split continuation also passes dimensional, physical-heat and
numerical-ledger checks. This is numerical agreement, not bitwise equivalence
between different timestep partitions or a fresh-process restart certificate.

## Comparison correction and tests

V1 also passed its gates, but its temporal cable comparison sampled
piecewise-constant averages at fixed material labels. A roundoff-size payout
difference could select the neighbouring cell at a boundary, inflating the
reported velocity/tension differences (1.28e-5 m/s and 0.00952 N).

The new `compare_temporal_states` compares corresponding same-mesh ALE cell
averages for velocity/tension and keeps common-label reconstruction for
continuous positions. The cross-mesh comparator is unchanged. Two new tests
cover spurious boundary jumps and genuine changed cell values. Nine focused
tests pass in `work/r30-explicit-interval-tests-v1`, including invalid-duration
and existing-output preflight refusals. The physics solves are separate
evidence, not substitutes for these input/comparison tests.

All three complete per-solve JSON files are byte-identical between V1 and V2;
the change is in the comparison report, not the physical results. SHA256:
`1e-07.json`: `44af6e85e603e55e5688157c59a2fb33db3de6dcc52a4e3e6115a2f185666eb0`;
`1e-08.json`: `f4ffcb227892a7fc1e3d3627bcdb40f7a50f99256bb26dbf2734ae94cff56e64`;
`1e-08-split.json`: `5ce3ba034eb37de531f0b7cbb1d4f72f828fefc6d41eddedb535f84b26b63157`.

## Remaining boundary

The same input also passes all 21 checks at **5 ms** in
`work/r30-explicit-tilted-5ms-v1` (113.165 s, unchanged sources).
Maximum temporal cable-tension difference is 3.43e-7 N, cable-velocity
difference 1.05e-10 m/s, and reported whole-run energy residual magnitude
1.17e-10 J. This extends the horizon, not the physical assumptions or mesh
coverage. The clutch remains locked and brake free.

This demonstrates parameter/pose input reaching actual short coupled motion.
It does not establish a new stable equilibrium, general controller adaptation,
long-duration motion, spatial refinement, launch/capture, layout suitability,
real component inertias or human safety. The original supported stop and its
old fixture-dependent continuation paths are not silently replaced.

The [source-bound serialized restart](r30-explicit-restart.md) now passes its
separate-process witness. Next: longer and mesh-refined motion, then
initialization/control for changed designs. R30.g4,
R30.g5 and the full R13/R30 gates remain open.
