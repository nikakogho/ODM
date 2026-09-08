# R13 disconnecting material-chain limiter

The powered material state now owns a mechanical limiter latch and trip bracket.
The selected dry link opens when its mechanical capacity is exceeded and does
not reset when electrical commands return. Initial slipping disconnection
matches an already-open reference with no artificial impulse. Twenty-four
focused dependency tests pass, including exact restart and a rising-load case.

## Clock distinction fixed; campaign rerun passes

Internal RK stages now retain geometry, mode, parameter and ledger validation
without applying a completed-history clock check to unfinished contact brackets.
Entry, returned-state, direct evaluation and snapshot checks remain strict.
The regression test explicitly rejects a future bracket in a completed state.

The rerun in `campaign-resolved` passed all seven gates. Both trajectories trip
at a nonzero time near `0.50703` microseconds, retain exact restart, and have zero
limiter torque after opening. The finer bracket is approximately
`[0.507029533386, 0.507030487061]` microseconds. Final packed-state difference is
`2.69e-11`; combined energy error stays below `1e-8 J`. Inputs were frozen before
the run and verified unchanged. The inspected `limiter.png` separates output
samples from the actual event brackets. Full regression passed **1013 tests**,
zero failures/errors/skips, exact discovery/execution IDs and unchanged inputs
in 322.5 seconds. Evidence is in `full-verification-resolved`.

## Retained campaign failure

The first frozen-input campaign under
`simulation/results/r13d-material-limiter/campaign` **failed**. The 1 microsecond
step / `1e-11 s` event-tolerance run raised `inconsistent hybrid event clock`.
The 0.5 microsecond step / `1e-12 s` event-tolerance run completed with exact
restart and a nonzero mechanical trip bracket. R13 is not complete, and this
limiter campaign is not accepted.

Diagnosis: the common-stage powered evaluator validates completed event history
on every intermediate RK state. The mechanical solver records a localized event
at its lower time bound, with an upper uncertainty bound temporarily ahead of
that internal state. A looser event tolerance exposed this distinction; widening
the completed-snapshot clock tolerance would hide it. The fix must keep strict
entry/returned-state/snapshot checks and distinguish unfinished internal stages.

An earlier rising-load test run was also interrupted because the outer limiter
search repeatedly invoked a nested contact-event search. A simultaneous force
certificate now identifies limiter overload before that redundant inner search;
the three limiter tests subsequently completed in approximately 32 seconds.
The interrupted run was not counted as a pass. An initial test-fixture error
(NumPy scalar supplied to a native-number-only parameter contract) was corrected
by explicitly converting the selected test capacity to a Python float.

The test capacity is deliberately selected between two reference torques to
exercise a threshold-adjacent event. It is not a proposed real component rating.
Unresolved simultaneous boundary crossings have an explicit guard; compound
event resolution remains necessary, not an assumed success.
