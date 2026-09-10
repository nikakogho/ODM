# Explicit controller clock in the rotating experiment

The provisional digital supervisor now samples at an explicit 1 ms period,
independent of the numerical integration timestep. It holds its command between
ticks. Numerical steps end at tick boundaries; skipped ticks are errors.

The clock owns an integer tick index, held clutch/request/brake command, and the
existing feedback-controller state. Continuous-run reports and continuation
preserve these fields, the period and the feedback parameters. Old solver-clock
records are not silently converted into new fixed-clock trajectories.

Four focused tests verify sample-and-hold, refinement-independent sampling,
missed-tick/missing-command rejection, and state continuation. A separate file
round-trip test compares the exact restored physical state and next step.

This is a correction to the simulation's controller definition, not a claim
that the bought remote/ESC actually run this timing. Their measured latency,
packet loss, firmware behavior and independent fault supervision remain open.
Nor does this close the existing zero-damping cable convergence failure.

The first fixed-clock launch and half-step cases are recorded in
`work/r25-fixed-clock-v1` and `work/r25-fixed-clock-half-v1`. The same previous
trajectory/event/energy comparison limits apply.

The comparison **failed**, though it improved substantially: maximum coordinate
difference 0.001793 and rate difference 0.139039, versus limits 0.001 and 0.05;
capture-time difference 2.917 microseconds. The next investigation uses explicit
step-doubling error control with the same zero-damping physical model. The clock
correction was necessary but did not by itself close numerical convergence.
