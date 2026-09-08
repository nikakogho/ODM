# R13.d — finite-inventory impulse prerequisite

An ideal end-stop impulse now uses the full assembled inertia and existing
bilateral constraints, not an isolated guessed spool inertia. Incoming empty-
or full-inventory motion can be arrested or reflected with an explicit
restitution parameter. Motion away from the boundary is not stopped.

The loss is labeled **unresolved impact loss**, not heat or a predicted peak
force. Work associated with any preexisting numerical constraint-velocity
defect is separate. Two hundred randomized coupled-inertia cases verify impulse
balance and energy accounting. An empty-spool closed-chain example verifies
linear/angular momentum conservation and the storage kinematic constraint.

All nine focused dependency tests pass with unchanged sources (0.91 seconds).
Evidence: `simulation/results/r13d-inventory-impact/verification/`.

This is an instantaneous impulse primitive. Boundary-time localization, sustained
unilateral holding, release and integration into the evolving shared state are
still required. The current main chain validator still treats empty inventory
as outside its evolution domain; this primitive does not silently bypass that
guard during normal stepping.
