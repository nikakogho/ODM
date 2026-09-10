# R14 rotating clutch/brake lifecycle component

This is an experimental component, not closure of R14 or a full launch/hold
simulation. `experiments/variational_hybrid.py` couples Coulomb mode selection
to the actual-current variational model. Both ports use the full moving-body
mobility, including the changing drum radius. Static ports use exact reduced
coordinates; sliding ports produce separate nonnegative heat integrals.

Zero-slip and capacity events are bracketed within a requested step. Numerical
velocity projection is recorded separately as projection work, never disguised
as friction heat. Tests bound that correction independently of energy error.
The event budget is 32 per interval and unresolved transitions fail explicitly.

## Retained development failures

- The first synchronization test stopped at 100 microseconds, before its roughly
  117 microsecond stop event. Its horizon was extended, not its tolerances.
- Timestamp subtraction rounded a nominal step above its electrical cap. The
  remaining interval is now capped at the original requested duration.
- At a capacity event, the left bracket still admitted static friction. Excluding
  that mode there left no admissible mode. Selection now uses the right bracket,
  after a bounded continuation of the static solution across the event bracket.
  Both bracket endpoints are recorded. This is an event-location approximation,
  not permission to exceed static capacity for an entire timestep.

## Verification and limits

Six focused tests cover synchronization energy/momenta, explicit capacity drop,
event-time/state timestep refinement, in-memory state continuation, simultaneous
port heating, and within-interval capacity breakaway. Combined regression is
recorded in `work/r13-variational-tests-v7` (35 tests).

Still missing: complete serialized lifecycle restart, environmental contact and
capture integration, separate equipment chassis and dynamic harness, complete
full-load/stiff-cable duty campaigns, and measured parameters. Copying a Python
state is not a source-bound restart. The two-body ideal joint is not a harness.
