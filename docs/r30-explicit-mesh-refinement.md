# Explicit-input cable mesh refinement

`receiver_affine_mesh.py` constructs a new **fresh input**, not a checkpoint
conversion. It accepts only assumed cable gradient/velocity arrays that agree
with an affine field within 1e-12, and samples the same field at finer cell
midpoints. It preserves every non-cable physical input, command, endpoint and
physical model parameter. Only the mechanical ALE cell count changes.

This preserves the mean gradient and cable closure. Affine midpoint fields
have the same continuum interpretation; their discrete energy quadrature
need not be identical. Each trajectory must use its own initial energy
reference. This tool is not conservative remeshing of evolved states, does not
smooth non-affine data, and refuses to reinterpret measured/published arrays.

The first 23-test focused receipt, `work/r30-affine-mesh-tests-v1`, has one
failure: the returned in-memory design included dataclass tuples rather than
JSON-native lists. The emitted JSON was already normalized, but the API
contract was inconsistent. The implementation now normalizes the returned
model document too. This was not a physics or tolerance change. The failed
receipt and first generated input remain retained.

The test set includes affine midpoint and conserved-mean analytic oracles,
non-affine/nonfinite and invalid-count refusals, strict preservation of
non-cable fields, actual-model closure, source-input immutability, refusal to
coarsen and refusal to overwrite measured data. The related existing input
and dimensional-comparison tests run in the same focused receipt.
The corrected `work/r30-affine-mesh-tests-v2` passes all **23 tests** in
17.279 s with zero failures/errors/skips and unchanged sources.
`work/r30-explicit-tilted-32-input-v2` passes its strict input generation and
closure checks; it is the designated finer input for the next motion gate.

## Qualification boundary

Input equivalence is preparation, not a passing spatial motion comparison.
The next witness compares explicit tilted-input 16/32-cell trajectories at
5 ms, with temporal and split checks on each mesh. Endpoint agreement alone
will not establish full-trajectory convergence or asymptotic order.

## Completed 5 ms endpoint witness

`work/r30-explicit-tilted-32-5ms-v1` passes all 21 temporal/split checks in
90.575 s. Maximum temporal tension difference is 2.45e-7 N and maximum
per-chunk energy residual magnitude is 4.66e-10 J. Its wall time is a receipt,
not a controlled speed comparison against the 16-cell run.

`work/r30-explicit-tilted-spatial-v1` passes all **15 endpoint checks**.
The comparison verifies identical non-cable initial values, the same affine
cable field, model equality except mesh count, identical held commands and
horizon, and 475 unchanged shared implementation files. The distinct meshes
also have independently passing temporal/split receipts.

At 5 ms, maximum differences are position 5.33e-10 m, translational rate
1.20e-6 m/s, cable material velocity 1.19e-5 m/s and cable tension 0.00551 N.
These are within the pre-existing dimensional limits, not tuned thresholds.
`work/r30-explicit-mesh-comparison-tests-v1` passes 15 focused tests in
7.637 s, including changed receiver, person and cable-field refusal tests.

Next is longer, sampled explicit-input motion: the endpoint witness does not
check every intermediate state. General equilibrium/control adaptation and
the real component/harness constraints remain open.
