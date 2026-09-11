# Retained implicit hybrid failure

The first `scripts.test_implicit_hybrid_candidate` run passed free/static
topology parity but failed the slipping-clutch synchronization case. During
event bracketing, `implicit_drive_trial.step` returned a negative circuit heat
entry and the existing strict validator raised `EnergyError: invalid circuit
state`. The callback's physical heat rates are nonnegative. The implicit
solver's approximate heat-state update therefore cannot be accepted merely
because smooth trajectory tests passed.

No nonnegative-heat validation is relaxed. The proposed repair is positive-weight
quadrature of physical heat rates along accepted dense-output intervals, with
an independent quadrature-order error check and explicit reporting of the
difference from the solver's provisional heat states. Its energy and friction
event behavior must pass tests before promotion. This failure is not a failure
of the still-running original explicit sixteen-cell lifecycle.

The expanded test then found a second failure: a capacity violation at a
Newton trial point bracketed an event before the accepted physical trajectory
actually exceeded capacity, leaving no admissible replacement mode. The repair
separates internal Newton trial evaluations from accepted-path checks. A smooth
fixed-friction extension is permitted only for Newton iteration; accepted
nodes and positive-quadrature points retain capacity, slip-direction and
nonnegative-heat checks. This remains sampled event detection with refinement
tests, not a guarantee against every between-sample extremum.
