# Fully coupled stiff contact reference (experimental)

This alternative evolves rope positions/velocities, a fixed-axis shaft angle
and spin, and separate friction-heat/external-work states in one continuous
system. It uses the same tension-only axial and cylinder-normal potentials,
plus the declared smooth Coulomb approximation. It does not use split impulses
or an energy correction. Numerical energy error must remain within the audit
gate; numerical damping must not be counted as physical heat.

The analytic sparse Jacobian includes geometry-dependent contact weight,
normal, shaft arm, pressure, tangential relative velocity and heat derivatives.
Four focused tests pass in `r13-radau-focused-v2`: instantaneous power balance,
all state-Jacobian columns against independent perturbations, exact free-rotor
macro-boundary restart/energy, and invalid input/fixed-velocity rejection.

Each declared macro interval starts a fresh Radau solve from owned physical
state. This supports deterministic restart at those boundaries. It does not
claim restart within an unfinished internal adaptive step or equivalence across
changed macro schedules; those require additional gates. No internal solver
history is silently treated as physical state.

The carrier is fixed and the surface remains an infinite cylinder. Finite
inventory, bending/self-contact, moving articulated support, drivetrain and
electrical joins are not present. Regularization, tolerance, macro-step and
spatial refinement must all be checked before considering adoption. The
accepted supported-body runtime is unchanged.

## Full-pulse failures and bordered-factorization investigation

The original sparse-LU campaign, `r13-radau-six-turn` in the isolated Radau
worktree, exhausted its 180 s forward budget in all four cases (32/64 elements
per turn, relative tolerances 1e-6/1e-8). Only the first 1 ms macro interval of
the requested 10 ms pulse completed. These are failed full-duration cases,
not successful restart or performance evidence. The source files stayed frozen.

At 32 elements per turn the accepted 1 ms prefixes have shaft speeds
0.0374495286 and 0.0374506814 rad/s respectively. This close local agreement
motivates further investigation, but cannot qualify later contact transitions.

An experimental band-plus-four-border factorization reorders the rope's
position/velocity states by node and solves the four shaft/ledger states via
a Schur complement. It preserves the specified force law and checks each
linear solve's backward error. Four additional tests cover real/complex
physical Jacobians, rejection of nonlocal couplings, exact force-only values,
and a short comparison against sparse Radau with macro-boundary restart.
Together with the four continuous-contact tests, all eight focused tests pass
in `r13-bordered-radau-focused-v2`, with exact test-ID coverage and frozen
sources. The first focused attempt correctly rejected duplicate test discovery;
its failed report is retained rather than overwritten.

The separate `r13-bordered-radau-prefix` campaign uses a 0.5 ms macro interval
and explicitly preserves the original 10 ms torque-pulse duration while running
only its first 1 ms. It must not be mistaken for a compressed 1 ms pulse.
Different adaptive iteration counts mean an algebraically equivalent linear
solver is not automatically a trajectory or performance qualification. In
particular, the loose-tolerance run takes substantially more internal steps;
no speedup claim is made from these uncontrolled comparisons.

## Dimensioned error scales and separate audit axes

`AbsoluteTolerances` now records position (m), velocity (m/s), shaft angle
(rad), shaft speed (rad/s) and energy (J) separately. The default expands to
exactly the old vector; an explicit legacy-vector replay is bitwise identical
in its test. These are local error scales, not guaranteed global error bounds.
The underlying Radau method still uses an RMS error norm and relative scaling
of absolute coordinate values. Mesh size and coordinate-origin sensitivity
therefore remain explicit considerations before moving-body adoption.

The new Radau audit separates tolerance, macro-clock, mesh and friction-
regularization comparisons. It checks signed final speed/angle (so reversal
cannot disappear under absolute values), completion, monotonic trace time,
energy, passive heat, exact restart, endpoint consistency, source guards and
physical-fixture provenance. Missing comparison axes fail closed. A passing
synthetic audit fixture tests the audit logic; it is not a simulation result.

Fifteen focused tests pass in `r13-radau-audit-focused`. The full source-bound
regression now passes **1,137 tests**, exact test-ID coverage and no changed
source files, in 493.1 seconds (`r13-radau-contract-full`). Full-duration contact
qualification is separate and still pending. No R13 completion is implied.

## Campaign input and restart bounds

The runner now reads fixture bytes once, hashes those exact bytes and retains
`input-fixture.json` beside its output. It separately reports whether the
original fixture changed during execution; the audit rejects an explicit
changed-fixture result. Older results without that field retain their older
provenance boundary rather than acquiring a retroactive input snapshot.
The restart replay now has its own wall-time budget, equal to the forward
budget. This bounds both phases without changing the numerical method or
acceptance tolerances. Runs already active on an older source revision retain
the old behavior and are not modified in flight.
