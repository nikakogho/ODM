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
