# R12: cost of the explicit-input reference trace

The 16-cell 50 ms campaign in `work/r30-explicit-tilted-50ms-v1` costs
456.127 s for three schedules, including setup and validation. That is too
expensive to extrapolate blindly to many long mission/fault cases.

The retained fixed-phase diagnostics separate these costs:

| Schedule | Summed phase wall time | Accepted steps | Counted RHS calls | Jacobian evaluations |
|---|---:|---:|---:|---:|
| 1e-7, 100 us maximum step | 73.671 s | 695 | 17,039 | 18 |
| 1e-8, 50 us maximum step | 152.671 s | 1,185 | 24,662 | 18 |
| Same tighter setting, split observations | 189.968 s | 1,196 | 29,754 | 34 |

Phase times exclude some setup/reporting and are not a separately controlled
machine benchmark. No competing project physics job was launched by this
task; other host activity was not controlled. RHS counts include quadrature
and Jacobian-related evaluations, not just the integrator's `nfev` counter.

The split schedule adds nearly no accepted steps but many evaluations and
Jacobian rebuilds. This points to interval restart overhead as one candidate
bottleneck; it does not prove that a cached Jacobian would remain valid.
The existing rejected/qualified cache experiments must be respected.

## Next numerical work

1. Profile one representative fixed-mode interval with the unchanged physical
   equations; distinguish compile/setup, derivative, linear algebra and passive
   quadrature cost.
2. Compare a cheaper explicit numerical policy against the retained tighter
   reference, without changing physical damping or acceptance thresholds.
3. Retain peak/cable/event checks as well as saved-observation agreement.
   Large slack in sampled errors is not proof that short transients are resolved.
4. Investigate saving dense-output observations without restarting the solver
   at each observation, while correctly reconstructing heat and numerical
   ledgers. Do not reset clock/history or silently omit event projections.

No faster policy or solver change is qualified by this cost report alone.
