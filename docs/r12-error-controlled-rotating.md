# Error-controlled stepping investigation

The rotating zero-damping lifecycle failed its trajectory-refinement gates,
including after separating the digital controller clock. The next numerical
investigation keeps that physical model unchanged and uses bounded step doubling.

For each proposed interval the solver compares one full step with two half
steps. It accepts the two-half-step state only when every included physical
coordinate, rate, circuit state and heat/projection/fracture ledger agrees
within an explicit absolute-plus-relative error scale. Mode/capture topology
must also match. Otherwise the interval is subdivided. No Richardson state
extrapolation, artificial damping or energy reset is applied.

Defaults: absolute and relative scales 1e-8, minimum interval 1e-10 s, depth
limit 16 and 512 advance calls per proposed interval. The tight comparison uses
1e-9 at the same macro-step limits. This is a **tolerance** comparison, not a
claim of halving the controller period or nominal CFL step. The old trajectory
acceptance limits remain unchanged. Exhausted budgets fail explicitly.

Five focused tests cover an analytic exponential solution, exact constant
velocity, budget rejection, invalid/nonfinite inputs, and an actual capture
without mutating the starting state or duplicating its events.

Attachment evaluation now avoids building the complete cable geometry when
only one rigid-body or projectile point is needed. Existing attachment Jacobian
and energy/momentum tests cover that mapping; this optimization does not alter
spring/damper formulas.

Additional algebraic stress checks span 1/2/8/32/64 elements and material
lengths 0.001/0.1/1/16/24.999 m. Cholesky, independent kinetic energy and rigid
translation mass checks pass. The very short lengths are numerical boundary
tests, not a physically usable cable discretization. Rotation-chart rejection
remains explicit; unrestricted attitude charts are still a separate open task.

## Retained clock-boundary failures

`work/r25-adaptive-v1` and `work/r25-adaptive-tight-v1` failed after capture:
the sum of floating substep timestamps left a roughly 1e-14 s remainder before
a controller tick. The adaptive minimum-step guard correctly rejected that
requested interval. The repair aligns only the final timestamp to the original
requested outer-step endpoint, with a bounded roundoff check; no coordinate,
velocity, event or energy ledger is reset. A focused test checks this separation.
The two v2 runs retain the original 1e-8 and 1e-9 accuracy scales.

The v2 repair was incomplete: tiny outer-step remainders can also arise from
the controller's roundoff allowance. Both v2 failures are retained. The final
repair distinguishes a caller-supplied calendar remainder from further adaptive
refinement: a tiny requested interval must still pass the same full-versus-half
error check, but a failed interval cannot be subdivided below the refinement
floor. A 10,000-step clock test and an intentionally erroneous tiny-step test
exercise both outcomes.

The v3 1 s zero-damping runs complete and **pass the tolerance comparison**:
coordinate difference 1.7088e-6, rate difference 1.3781e-4, capture-time difference
1.2494e-8 s. Maximum energy discrepancy is 1.0885e-7 J (1e-8 solver scales) and
1.2224e-8 J (1e-9 scales). See `work/r25-adaptive-comparison-v1/tolerance.json`.
This does not close mesh convergence, quiet hold or full-duty qualification.
Both exact saved states are being continued into loaded retrieval.

`work/r12-adaptive-regression-v4` records 82 source-frozen tests with zero
failures/errors/skips/expected failures. The `.gitattributes` exact-byte policy
now includes experiments, scripts and work artifacts, preventing checkout
line-ending conversion from invalidating their source-bound manifests.

An additional unjoined two-port Schur-reduction prototype is tested against the
full mobility-based Coulomb selector for multiple meshes, static/sliding states
and disabled/asymmetric capacities. It is an algebraic acceleration opportunity,
not a change to the currently running physical model.
