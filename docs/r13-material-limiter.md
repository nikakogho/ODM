# R13 disconnecting material-chain limiter: work in progress

The powered material state now owns a mechanical limiter latch and trip bracket.
The selected dry link opens when its mechanical capacity is exceeded and does
not reset when electrical commands return. Initial slipping disconnection
matches an already-open reference with no artificial impulse. Twenty-four
focused dependency tests pass, including exact restart and a rising-load case.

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
