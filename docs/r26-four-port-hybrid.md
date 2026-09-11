# R26 four-port friction join

The twin actual-current model now owns four separate friction heat ledgers in
line order: first clutch, first brake, second clutch, second brake. Full shared
mechanical mobility determines their coupled reactions; two independent
single-line solves are not substituted for the shared body.

`scripts/twin_hybrid.py` uses the existing Coulomb mode solver on the exact
four-port reduction, exact static coordinate maps, bounded event brackets,
zero-slip projection with a separate numerical-work ledger, and independent
capacity changes. Environmental forces remain inside the common RK stages.
The initial implementation failed because a tuple velocity was passed directly
to `abs`; that type error is repaired before qualification.

Five focused tests pass: legacy free/static parity, asymmetric slip energy and
spatial momenta, separate heat ownership, capacity-drop release, timestep
refinement, invalid friction power rejection, and an actual within-interval
synchronization event with refined timing. The example synchronization bracket
is below 1e-10 s; a mode is not simply changed at the end of the outer interval.
The source-frozen experimental regression passes **227 tests** with no failures,
errors, skips or expected failures in 107.54 s
(`work/r26-four-port-regression-v1`).

Still open: strict twin lifecycle restart, both receiver joins and asynchronous
capture, full articulated twin coupling, longer fault campaigns and stiff
performance. Event orchestration currently parallels the single-line reference;
common-code consolidation must preserve its independent comparison tests.
