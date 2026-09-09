# R13 evolving rotor/contact reference

Experimental fixed-carrier, fixed-axis, axisymmetric cylinder only. None of
these scripts is enabled in the supported-body runtime. The rotor inertia is
owned once, and rope contact changes rotor speed rather than reading a prescribed
surface speed. The virtual centerline radius approximation remains explicit.

## Independent explicit reference

`r13_rotating_contact_reference.py` splits a passive coupled friction impulse
around conservative velocity-Verlet. Contact updates both adjacent rope-node
velocities and rotor angular velocity. The final shared state gets a fresh
projected-gradient convergence certificate. Heat is the total rope-plus-rotor
kinetic loss, not rope loss alone.

Nine one-contact cases recover the analytical coupled-inertia impulse, including
zero load and reversal. Three evolving two-node cases restart exactly and
conserve axial angular momentum to about 4e-18 SI. Their energy error decreases
by about four on each timestep halving, from 2.0e-10 to 1.3e-11 J.
Evidence: `r13-rotating-contact-reference`. The trajectory lasts only 0.2 us;
this is a local reference, not useful-duration qualification.

## Bordered implicit candidate

`r13_rotating_implicit_forces.py` evaluates relative surface slip, the opposing
rotor torque, friction loss and all rope/rotor derivatives. Sixteen randomized
finite-difference cases pass; the largest relative derivative errors are of
order 1e-8. The discrete friction-work identity closes below 1e-12 J.
Evidence: `r13-rotating-implicit-derivatives`.

`r13_rotating_implicit_step.py` solves the rope's banded matrix plus one rotor
border by a Schur complement. It uses the checked midpoint work convention and
retains conservative quadrature error separately. Six two-node cases compare
against the independent explicit reference, with zero/nonzero friction and
applied torque. Position differences are below 2.3e-14 m, spin differences
below 1.3e-14 rad/s, exact restarts pass, and the uncoupled rotor recovers its
analytical torque response. Evidence: `r13-rotating-implicit-step`.

## Still required

- Six-turn, fully refined free-span, evolving-rotor campaigns and useful runtime.
- A moving carrier and arbitrary axis with the already checked shared inertia
  and reaction ports; these scripts fix the carrier in world space.
- Actual storage, drive/clutch/brake/electrical and supported-body joins.
- Normal-contact, friction regularization, material and spatial uncertainty,
  finite contact surface and bending/self-contact model boundaries.

Passing these local identities must not be substituted for those integration
gates, physical parameter validation or human-use authorization.

## Six-turn runs and exact fixed coordinates

The first six-turn campaign stopped after its first step: a constrained linear
solve left a fixed node with about 3e-19 m/s velocity. The subsequent exact
fixed-node check rejected it. The constrained update now eliminates prescribed
increments exactly in both implicit candidates; no nonzero-velocity tolerance
was introduced. The failed run is retained in `r13-six-turn-rotor-probe`.
Two new rotating tests and six existing implicit tests pass. Full regression:
**1,083 passing tests**, exact IDs and unchanged inputs, 336.8 s in
`r13-rotating-pins-full`.

Eight six-turn cases (32/64 elements per turn, refined leads, +/-5 Nm pulse,
0.5/0.25 ms steps, 10 ms duration) now complete and restart exactly. Reversal
recovers opposite angle/speed and matching work/heat to roundoff-level
differences. Further positive-torque cases at 0.125/0.0625 ms also complete.
However, the 32-element final spin shifts from roughly 1.00 to 0.885 rad/s
under refinement, while the 64-element result approaches 1.038 rad/s. This is
an unresolved spatial/time-resolution gate, not a qualified final-speed claim.
Evidence: `r13-six-turn-rotor-fixed-pins`, `r13-six-turn-rotor-refinement`.

A 128-element-per-turn fixture is generated with explicit geometry inputs and
common fixed endpoints, with both leads refined. Its equilibrium free-force
residual is below 2.3e-8 N (`r13-capstan-refined-128`). This supplies the next
spatial check; merely creating that fixture does not pass the dynamic gate.

## Translating carrier prerequisite

`r13_translating_carrier_step.py` adds three carrier translations to the bordered
solve, with one carrier mass and one relative shaft inertia. Contact force on
the carrier is the opposite of the total rope contact force, on the same step.
The carrier orientation remains externally constrained; this is not a free
rigid body or the articulated supported configuration.

Six 0.2 us two-node cases cover 0.2/160 kg carriers, stationary/moving frames and
gravity. Linear momentum, total-energy identity, passive friction and exact
restarts pass; Galilean position error is below 1.1e-17 m.
Evidence: `r13-translating-carrier`. Arbitrary orientation, body articulation,
real support geometry and useful-duration integration remain required.

## Declared numerical gate and exact force-only optimization

The fixed-carrier experiment now has explicit one-percent targets for angle,
final/peak spin, displacement, friction loss and shaft work. The 64/128 mesh
comparison and 128-mesh timestep comparison pass all but final spin. That metric
differs by about 1.74% spatially and 1.48% temporally in the initial comparison;
both gates are recorded as failed (`r13-six-turn-qualification`). At a further
31.25 us step the 128-mesh final spin changes again to about 1.092 rad/s, so
the failure is not closed (`r13-six-turn-rotor-time-fine`). A 256-element fixture
has been prepared with a free-force residual below 4.5e-8 N. Its evolving
campaign must be evaluated before drawing further conclusions.

Line searches previously computed full derivative matrices when only forces
were needed. A force-only path matches force, torque and heat exactly in all
36 randomized cases across 32/64/128 meshes. The retained 128-mesh 0.125 ms
trajectory replays exactly, including its entire saved trace, angle, speed,
positions and velocities. All six translating-carrier cases also replay exactly.
Evidence: `r13-rotating-force-only`, `r13-six-turn-force-only-exact`,
`r13-translating-carrier-exact-replay`. Microtimings favor the force-only call,
but overlapping campaigns make total-run comparisons an uncontrolled benchmark.

The source guard now also hashes **all Python scripts**, because experimental
kernels are imported from that directory. The older guard explicitly covered
only src/tests/scenarios; its reports must not be relabeled as covering scripts.
The expanded full regression passes **1,084 tests**, exact IDs, zero changed
inputs and 179 script hashes, 379.5 s (`r13-force-only-full`). Eleven focused
tests also pass (`r13-force-only-focused`). The source freeze now includes
scripts during all guarded runs.

The still-unimplemented positive clutch has its own
[explicit integration contract](r13-positive-clutch-contract.md). Neither a
friction contact nor a converged rotor case substitutes for that mechanism.

## Finer spatial comparison and remaining temporal gate

The 256-mesh 62.5 us run completes and restarts exactly
(`r13-six-turn-rotor-256`). At the same timestep, 128 versus 256 elements per
turn now meets all declared one-percent observable targets; final spin differs
by about 0.234%. This is a fixed-timestep spatial comparison, not proof of
joint spatial/temporal convergence.

The 128-mesh 62.5 versus 31.25 us comparison still fails: final spin differs
by 3.35% and peak cable displacement by 1.81%. The unchanged gates and both
outcomes are retained in `r13-six-turn-qualification-256`. Finer temporal
cases are required; do not relabel this as an integrated acceptance seal.

The force-only path now avoids constructing unused geometry derivatives.
Its values remain exact in all 36 randomized cases, 11 focused tests pass,
and the retained 32/64-mesh trajectories replay exactly, including every
saved trace field. Evidence: `r13-rotating-force-minimal-geometry`,
`r13-minimal-geometry-focused`, `r13-six-turn-minimal-exact`.
The last full 1,084-test regression predates this final pure-evaluation change;
the new change has the focused and exact-replay evidence just listed.
Long campaigns now write a separate progress record for forward and restart
phases without changing the physics trace or accepted state.
