# R30.g3.d: longer sampled explicit-input motion

The next gate advances the same tilted equipment / 120 kg person input for
50 ms, preserving the coupled cable, receiver, drivetrain and body state.
It is deliberately a non-equilibrium, constant-command transient. No strap
lengths, pose, command or hardware assumptions are silently retuned.

`run_explicit_receiver_trace.py` has three schedules: tolerance 1e-7 with
100 us maximum steps, tolerance 1e-8 with 50 us steps, and the latter with
each 5 ms observation interval split into two 2.5 ms advances. It stores the
actual complete states every 5 ms, plus each fixed-mode solver interval's
accepted-state closure, energy, event, step and runtime diagnostics.

The observations are compared dimensionally over the complete sampled trace,
not just the last frame. Physical heat and mode agreement are checked too.
Each interval has an energy gate and accepted-state cable-closure gate;
completed observations are retained if a later interval refuses. Partial
files are not passing trajectories. The optional diagnostic recording flag
does not alter default output; the eventful arrest test checks exact state
and event-history equality with recording on/off.

This is temporal/split verification of one assumed input. It does not prove
equilibrium, robust control, complete continuous-time error bounds, spatial
convergence throughout the longer trace, or real-world suitability. The
earlier 5 ms spatial endpoint receipt remains separate. The later sampled
spatial check below extends that evidence, not to unsampled times.

## 32-cell and sampled spatial checkpoint

`work/r30-explicit-tilted-32-50ms-v1` passes all eight grouped temporal/split
checks in 524.923 s: 3,371 accepted steps, 90,456 counted RHS evaluations,
maximum accepted closure 6.67e-16 m and fixed-interval energy error 5.83e-10 J.
The unchanged 16/32-cell traces compare at all 11 saved observations in
`work/r30-explicit-tilted-50ms-spatial-v1`: all 15 checks pass.
Maximum differences are 6.49e-9 m position, 1.28e-5 m/s translation rate,
3.23e-5 m/s cable material velocity, and 0.02028 N cable tension.

The comparator requires the same physical model except cell count, the same
affine fresh cable field, identical non-cable inputs/command, passing parent
gates and unchanged common physics implementation (477 files here). It now
explicitly refuses eventful or missing event histories in sampled mode:
matching modes at frames alone cannot qualify event timing. Both traces have
empty event histories. Seven comparator tests are included in the 29-test
passing receipt `work/r30-r32-integrated-selected-v2`; the other tests cover
the separately integrated caliper and combined-capacity screens.

This is recorded-state mesh agreement for one 50 ms transient, not an
asymptotic convergence proof, eventful mission, equilibrium or hardware gate.

## Completed 50 ms gate

`work/r30-explicit-tilted-50ms-v1` passes all eight grouped checks in
456.127 s. Across three schedules it records 3,076 accepted integration
steps and 71,455 counted RHS calls. Each schedule has 11 saved observations.
Maximum accepted-state cable closure is 1.12e-15 m; maximum fixed-interval
energy error magnitude is 8.15e-10 J. Sources remained unchanged.

Across the sampled trace, temporal differences are at most 3.07e-9 m/s for
translation rate, 2.89e-9 m/s for cable material velocity and 3.77e-6 N for
cable tension. Split-continuation comparisons also pass. This is agreement
at saved observations plus accepted-state geometry checks, not a continuous
bound on every state component between observations.

Twelve focused tests pass in `work/r30-explicit-trace-tests-v1` (66.717 s),
including eventful recording-on/off equivalence. Two orientation-plot oracle
tests pass in `work/r30-explicit-trace-plot-tests-v1`; the subsequent renderer
reads horizon and mass labels from the actual data rather than hard-coding
the 50 ms / 160 kg witness labels.

## What the motion means

In the tighter run the equipment changes orientation by about 0.61 degrees,
and the person's root shifts approximately 0.213 mm sideways and 0.088 mm in
depth. Vertical root motion is only about 0.00115 mm downward. This is the
coupled response to an initially tilted, non-equilibrium configuration,
not a commanded lift. Physical modeled losses accumulate about 34 J in
50 ms; these are proxy-model outputs, not measured motor heating.
The negative current is the model's winding/rotation sign convention, not
automatically regeneration: the held duty is also negative, so their product
is positive. The heat curve is accumulated energy, not temperature; thermal
capacity, cooling and the motor-current convention still need qualification.

The static figure at `work/r30-explicit-tilted-50ms-plot-v2/trace.png` displays
actual saved observations, with orientation measured relative to the starting
rotation matrix, not mislabeled Euler angles. V1's figure was visually checked;
V2 updates only the data-derived title/mass labels, was also visually checked
with legible unclipped axes/captions, and is the delivery version.
