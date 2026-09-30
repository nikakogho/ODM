# N09 near-unloaded rope: numerical and modelling review

The 1.5 m/s supported disturbance has not passed re-tension. Its failed
0.01 s interval starts at 0.0739127563 s. The already passing 1 m/s taut
disturbance is a different case and remains separately credited.

## What the solver profile actually says

`work/n09-slack-solver-profile-v1` records Radau's internal error/Newton
channels without changing its equations, gates or calculations. Internal
steps are diagnostics, not a qualified adapter-level restart history.

- At the 120 s review limit it reaches only about 0.002124 s inside the
  requested interval, with 37,324 mechanical evaluations.
- Dominant channels are velocities of short contact-window cable nodes,
  even after guide lift-off. Thousands of simplified Newton attempts fail,
  mostly after two iterations. The final accepted internal step sizes are
  around 2e-8–1e-7 s while embedded error norms are already very small.
- Environment heat is not a dominant failure channel. Another change to
  heat tolerances would not address the observed failure mechanism.
- A branch-consistent guide tangent is verified algebraically but fails at
  almost the same physical time. It is parked as a failed remedy.

A separately retained 2 ms interval completes to 0.0759127563 s. It is a
pre-stall diagnostic state, not completion of the original 0.4 s scenario.
Its short curved elements have strains around 4e-10–8e-10, corresponding to
only about 0.0001–0.0002 N elastic tension at EA=250 kN. Long-span cells are
geometrically slack. This regime is not equivalent to the loaded guide bend.

## Bounded next numerical question

The per-stage Radau Newton candidate solves the **same collocation equations**
with separate stage Jacobians and backtracking only after simplified Newton
fails. It retains the standard timestep/error controller and independent heat
audit. Six focused tests check coefficients, linear block equivalence,
nonlinear residuals, integration, rejected trial handling and hook restoration.
It is not the default solver or a new physical cable law.

V1 reaches internal time 0.003080 s but aborts when an unchecked Newton trial
violates the existing projected-reaction residual guard. It is not a pass.
V2 rejects that specific invalid trial and backtracks; unrelated exceptions
still propagate and the physical guard is unchanged. It reaches 0.004674 s
internally but fails on a wrapper bug: convergence on the last allowed Newton
iteration returned a missing rate to SciPy. A direct last-iteration regression
now catches that case; seven focused tests pass after the correction. Neither
V1 nor V2 is a completed interval or a physical trajectory pass.

The next cost reduction is a guarded algebraic response for held material and
fixed body attitudes. Its active mass is constant, so solving an unconstrained
free-body system and then cancelling constrained motion is unnecessary. The
candidate must independently reproduce both active acceleration and the full
variational brake reaction; line tension times radius is not an acceptable
replacement. No physical equation, tolerance, heat gate or brake capacity is
changed. This is a bounded equivalence/performance question, not an open-ended
stencil or integrator search.

The completed held-response probe reproduces full accelerations and brake
reaction in five saved-state comparisons (maximum acceleration difference
1.17e-10; brake difference below 7.5e-16 N m). Warm mechanical evaluations
are roughly 3–4 times faster in that small probe, not a full-mission benchmark.
Three focused helper tests pass. Eight per-stage-Newton tests now pass,
including a forced-fallback full integration and last-iteration regression.

The combined candidate **still fails** the unchanged 120 s interval budget:
`work/n09-full-newton-held-probe-v3` reaches only internal relative time
0.00811377 s of 0.01 s, with 530 fallback attempts and 151 successes. Total
wall time is 261.06 s including 125.29 s warmup. No complete adapter-level
suffix or re-tension trajectory is accepted. These improvements are parked
as opt-in candidates; they are not a reason to raise the budget or change
the rope law. The next work is the already observed brake-capacity release
join, with slack qualification explicitly remaining open. Any later slack
method change needs a new bounded engineering question and comparison.

## Missing bending: assess it, do not tune it to fix convergence

`work/n09-bending-regime-screen-v1` applies the existing conservative discrete
bending law to the **saved state**, without evolving or replacing it. EI is
probed at 0, 1e-8, 1e-6, 1e-4 and 1e-2 N m². These are arbitrary labelled
sensitivity coordinates, not measurements, catalogue bounds or a selected law.
At EI=1e-6, the maximum immediate nodal force correction is about 0.0347 N,
much larger than the tiny local axial tensions. Its immediate force on the
far hook is negligible, however. Therefore large local node sensitivity alone
does not establish a failed body/receiver engineering prediction; a complete
trajectory/output comparison is still needed.

Published axial EA is not a bending-rigidity measurement. The accessible
[HMPE cyclic axial-stiffness study](https://www.sciencedirect.com/science/article/pii/S0029801821005114)
reports dependence on construction and loading history; it does not supply
EI for our 5 mm candidate. The
[circular braided rope bending-over-sheave study](https://www.bibliothek.tu-chemnitz.de/ojs/index.php/innoTRAC/article/view/792)
varies load, fleet angle, sheave material, bend ratio and temperature for wear.
Its accessible abstract likewise does not give a transferable EI. Do not
convert either into an invented measured bending parameter or fatigue life.

The existing EI=0 failed trajectory remains a required numerical counterexample.
A later nonzero-EI study needs an explicitly different input law, fresh
equilibrium, conservative forces/energy, mesh/time comparisons and unchanged
engineering output gates. Adding arbitrary bending/damping until a solver
finishes would not establish real physics.

## Existing BDF cross-check: rejected at the same bottleneck

`work/n09-slack-bdf-probe-v1` asks whether a single-state multistep Newton
solve crosses the near-unloaded active-set transitions more effectively
than the three-stage collocation solve. It reuses the existing initialized
BDF, exact held response, force law, tolerance, error allocation and 120 s
interval/heat gates. No damping or rope property is changed.

The first 1e-6 case still times out: internal trial time is only
0.00187312 s of the requested 0.01 s, after 51,254 mechanics and 3,807 rate
evaluations. It produces no accepted interval or heat audit; the tighter
case is not attempted. This is a rejected alternative, not a new default.
The unused comparator's nested state access was corrected after inspection;
that reporting fix cannot change the retained failed integration.

## Individual short-cell events: genuine branch chatter remains

`work/n09-slack-cell-events-v1` explicitly locates every cell's zero-strain
crossing, including the short guide-window cells omitted by the free-span
event. It restarts the unchanged ODE without state projection, retaining the
same numerical allocation and independent heat gate. One shared 120 s
budget covers the entire requested 10 ms, not 120 s for every tiny event.

The run accepts an energy-valid prefix through 0.07606422953 s, then reaches
the declared 100-event chatter limit. Maximum accounted-energy error is
5.49e-7 J against the original 0.001934 J gate. Total cost is 245.59 s,
including 126.72 s warmup. This is not a completed 10 ms interval, re-tension
or temporal comparison. Two focused closure/direction/no-state-nudge tests
pass. The retained event history confirms many repeated short-cell switches,
some only nanoseconds apart; it does not establish those switches as measured
rope behaviour or prove they survive refinement.

## Tiny-extension analytic oracle: simple error-allocation explanation fails

`work/n09-weak-cell-oracle-v1` isolates one 5 mm element with the same
tension-only Kelvin-Voigt activation/clipping structure. A 75 mg effective
mass and 0.0001 N applied load give a 2e-12 m static extension. Exact
free-flight followed by the admissible overdamped recovery supplies an
independent solution, not another integration run used as ground truth.

Both the current-style error allocation and a much stricter allocation
complete in under 0.02 s. Their maximum extension errors are 2.23e-14 m and
7.43e-17 m; neither develops late negative-extension samples. Thus a tiny
extension and coarse nominal absolute tolerance alone do **not** reproduce
the routed chatter. This rules out using that simple story to justify
another full-route tolerance sweep. Coupled geometry, constitutive branch
interaction and spatial representation remain unresolved. Two analytic
initial/terminal/event-continuity tests pass as part of the focused regression.
