# Short-lived Jacobian reuse: unpromoted runtime experiment

The current coupled solver starts a new implicit solve at each digital control
tick. This repeats finite-difference Jacobian work even when geometry and the
active clutch/brake modes change only slightly. Longer physical trajectories
therefore need an efficiency investigation as well as correctness checks.

`flux_interval_cached_candidate.py` is an opt-in alternative, not a replacement
for the accepted interval/event solver. It keeps the same physical residual,
increment/gradient evaluation, algebraic static constraints, positive passive
quadrature, tolerances and interval limits. Only Newton's matrix is reused for
up to an explicitly bounded 5 ms by default. This is a numerical iteration hint,
not a change to force, inertia or damping.

Hints identify the model, active coordinates, modes and electrical topology;
incompatible, nonfinite or future hints are rejected. Old hints are refreshed.
Duty may change while the hint is reused, so its matrix is deliberately only
approximate; convergence of the original residual and comparison with the
reference solver still matter. Failure is reported, not silently accepted.

Two focused tests check a warm interval against the existing solver and reject
incompatible hints/invalid cache ages. The benchmark replays 100 recorded
control intervals from the body-retrieval reference with three methods:
the existing solver, a fresh frozen Jacobian each interval, and a warm hint.
It checks complete physical state, numerical defect, energy and evaluation count.
Elapsed times are recorded under concurrent work and are diagnostic, not clean
hardware benchmarks or a promised end-to-end speedup.

```powershell
.venv-r39-check/Scripts/python.exe scripts/run_cached_interval_benchmark.py --input work/r13-body-retrieval-campaign-v1/0.0002-1e-08.json --output work/new-cached-interval-check
.venv-r39-check/Scripts/python.exe -m unittest scripts.test_flux_interval_cached_candidate
```

No event localization, noisy closed-loop campaign or complete cached restart
contract is provided by this candidate. It is not yet adopted for the ongoing
retrieval campaign or the full machine. A serialized hint would need its own
source/state compatibility contract for reproducible warm continuation; dropping
the hint must remain a valid cold restart of the physical model.

## Retained failure

The constant-Jacobian version fails during interval 11, starting at 2.2 ms,
with `Required step size is less than spacing between numbers.` The complete
pre-interval physical state, model and command are retained in
`work/r12-cached-jacobian-witness-v1/failure.json`. Its short hold tests passed,
but that did not qualify moving-load integration. The 405-test regression is
retained separately and must not be used to erase this longer-case failure.

The next revision must allow the nonlinear solver to request a refreshed
Jacobian. Keeping the matrix constant throughout each interval is not accepted.

## Refreshable hint repair

The repaired candidate supplies a callable Jacobian: its initial evaluation can
reuse the compatible hint, but later solver requests rebuild the matrix from
the unchanged residual. The exact failing interval is now a regression test
and agrees with the existing solver. Changed capacities also invalidate a hint;
expiry, future timestamps and compatibility are explicitly tested.

`work/r12-cached-interval-benchmark-v2` passes the 100-interval replay. The fresh
case matches the original, and the warm case differs by at most 1.12e-12 across
the physical state. Equation evaluations fall from 19,240 to 11,313 (41.2%
fewer). Measured wall times remain approximately 13.02 s and 13.01 s under
concurrent work: **no material elapsed-time speedup is established**. Therefore
this remains an unpromoted numerical candidate, not a solved runtime gate.

The final source-frozen regression passes 406 tests with no failures, errors
or skips in `work/r12-refreshable-jacobian-regression-v1`. The test witness is
included in the source/input manifest, not treated as an untracked fixture.
