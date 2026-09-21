# Expanded support-layout regression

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
