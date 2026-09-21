# Expanded support-layout regression

## Latest complete pass: explicit-input motion and diagnostics

`work/r13-explicit-input-full-regression-v1` passes **766 tests**, zero
failures, errors, skips, expected failures or unexpected successes. Source
content and set remained unchanged. Elapsed time: 1111.642 s, Python 3.14.6,
one-thread BLAS settings. This covers the source state at `172cda9`, including
the explicit initial inputs, checkpoint/restart, affine mesh preparation,
sampled trace and optional event-interval diagnostics. It does not include
the later isolated caliper/combined-feasibility modules, whose focused tests
are separate. This is a software regression result, not closure of full R13
or empirical validation. Earlier failed and passing receipts remain retained.

## Latest complete pass: delayed transfer and geometry checks

`work/r13-delayed-geometry-full-regression-v1` passes **717 tests**, zero
failures, errors, skips, expected failures or unexpected successes. Source
hashes and the source set stayed unchanged. Elapsed time: 780.965 s on Python
3.14.6 with one-thread BLAS settings. The earlier timeout and source-drift
receipts below remain unchanged; this is a new complete pass, not a relabel.

This run includes the delayed-brake chain support and initial mass-property/
replay checks at commit `48d0481`. The later component-layout parser and fresh
initial-state work were developed in an isolated checkout and are **not**
included in this 717-test receipt. Their focused regression is separate.
The full R13 integration seal remains open at the documented physical scope.

`work/r13-support-layout-regression-v1` ran 665 tests with unchanged sources:
zero assertion failures, **one error**, no skips. It is **not a passing suite**.
Elapsed time was 2041.34 s. The preceding 643-test suite remains a separate
passing artifact, not a substitute pass for this expanded run.

The error is in the historical
`test_flux_connected_interval.ConnectedIntervalTests.test_weak_clutch_slip_reverses_without_false_stick`.
Its implicit interval reached the fixed 90 s budget during passive quadrature
while locating a clutch-slip reversal. The exception recorded 610 integration
evaluations and 192 quadrature evaluations, below the 50,000-call ceiling.
The expected zero-slip transition preceded the timeout; the transition itself
is not the reported regression error.

Other substantial simulations were running concurrently. Resource contention
is a hypothesis, not yet a demonstrated cause. Next: replay the exact test
without competing campaigns, preserving physics, tolerances and both budgets.
If it passes, rerun the full source-frozen suite in isolation. If it does not,
profile and repair the actual problem. Do not increase budgets or skip this
test merely to obtain a green summary.

## Isolated replay

`work/r13-clutch-reversal-isolated-v1` replays precisely that test against
the original source hashes: **PASS**, one test, 43.265 s, no skips, unchanged
sources. No competing physics campaign was running. This supports contention
as an explanation but is not proof of causation or a full-suite pass.

The next isolated full run adds the four already passing receiver brake/route
tests, for 669 tests. Its result must be recorded separately; the failed
665-test artifact remains unchanged.

## Full isolated run: tests pass, source-set receipt does not

`work/r13-receiver-brake-isolated-regression-v1`: **669 tests**, zero failures,
errors or skips, 1104.487 s. The previously timing-out case passes within this
full run. No other physics campaign ran concurrently. This further supports,
but does not prove, the resource-contention explanation.

The run's overall `passed` field is nevertheless **false**: the broad source
discovery included a newly added postprocessing script,
`scripts/plot_finite_load_transfer.py`. It was created while the tests ran.
`work/r13-receiver-brake-source-delta-v1` reuses the unchanged discovery function
and confirms exactly one added file, **zero changed original files and zero
removed files**. This is not a physics regression, but neither is it a clean
frozen-source-set receipt. The original failed receipt remains untouched.
The next final regression must start after all supporting scripts are present.

## Expanded 687-test frozen run: host sleep and exact replay

`work/r13-finite-transfer-frozen-regression-v1` retains **687 tests, zero
assertion failures, one error, no skips, and unchanged sources**, 2170.029 s.
The error is `Sparse interval budget` in the directional axial-interval test,
during passive quadrature. Windows' power log records 697.746 s asleep during
the run; the timestamp receipt is saved beside the test log. This is strong
evidence of a host interruption affecting the 90 s elapsed-time guard, not
evidence of a changed physical equation. The full receipt remains **FAIL**.

`work/r13-axial-interval-isolated-v1` replays that exact test against every
original source hash: **PASS**, one test, 12.772 s, unchanged sources, no skips
and no competing physics job. Thus all 687 test cases have passed across the
full run and its exact replay, but this is explicitly **not** an uninterrupted
687-test full-suite pass. No budget or numerical tolerance was increased.
