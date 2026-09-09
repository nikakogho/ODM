# R13.04 independent reference and runtime evidence (gate still open)

This is enabling evidence. R13.04 cannot close before R13.02 and R13.03 pass.

## Independently solvable contact limit

With the cable fixed and its normal load constant, the rotor satisfies
`J * angular_acceleration = applied_torque - friction_torque`.
During sliding, friction torque has magnitude `C` and opposes spin. At rest,
it balances applied torque up to `C`. Each constant-torque interval therefore
has an exact quadratic angle trajectory, a linear speed trajectory and an
analytically calculated stop time. After stopping, the rotor either stays put
or accelerates in the opposite direction according to the applied torque.

The independent implementation imports no cable solver, projection equation,
Jacobian or numerical time integrator. It explicitly splits at stop events.
Two hundred randomized cases check energy and subdivision equivalence. Further
tests cover holding, stopping, reversal, invalid parameters and convergence of
the actual coupled solver toward this independent answer.

The intentionally simple comparison geometry has a 1 m cylinder, a fixed
segment at radius 0.9 m, reference length 0.02 m and line-normal stiffness
5000 N/m2. Thus its normal force is 10 N and, with friction coefficient 0.2,
the resisting torque capacity is 1.8 Nm. Rotor inertia is 0.002 kg m2.
These are authored limiting-case parameters, not the proposed hardware geometry.

The 0.24 s sequence starts at 10 rad/s, applies 1 Nm for 0.04 s, -3 Nm for
0.08 s and zero torque for 0.12 s. It exercises stop, hold, reversal and stop.

| Step | Maximum angle error | Friction heat error | Numerical kinetic loss |
|---|---:|---:|---:|
| 1 ms | 0.029 rad | 0.00882 J | 0.07582 J |
| 0.5 ms | 0.0145 rad | 0.004455 J | 0.037955 J |
| 0.25 ms | 0.00725 rad | 0.00223875 J | 0.01898875 J |

All declared reference gates pass: successive errors/losses reduce by more
than 40 percent, finest angle error is below 0.01 rad, energy defects are below
1e-9 J and sources remain unchanged. This is first-order numerical convergence,
not disappearance of physical friction. Four focused tests pass.

## Runtime boundary

The first simple-reference step, including compilation, took 14.96 s. Warm
0.24 s trajectories took 0.164, 0.327 and 0.644 s for the three resolutions.
Those numbers do not describe the deforming six-turn cable. The multi-turn
campaign's own forward/replay costs and mesh scaling must be reported separately
after its accepted accuracy window is established. All timings are observations
on this host under concurrent work, not a controlled hardware benchmark.

## Independent deforming-cable limit

A second reference evolves three taut axial elements with the first node fixed,
constant 10 N preload, 1 m reference lengths, EA = 1000 N and free-node masses
1.5, 2 and 1 kg. Small initial perturbations keep every element taut, which the
campaign explicitly checks. The cable stays clear of the cylinder, so there is
no contact or physical friction heat.

An independently assembled incidence/stiffness matrix and matrix exponential
give the exact linear motion. They do not use the cable force evaluator or its
time integrator. Tests check the exact propagator's energy identity and
composition, then compare actual solver displacement and velocity trajectories.

The finest 0.125 ms step gives maximum errors of 0.8385 percent in displacement
and 0.9493 percent in velocity, passing the one-percent trajectory gate.
The error decreases on each of five successive timesteps. Energy defects are
below 3e-14 J. Numerical energy loss is retained separately, not described as
physical damping. Both focused tests pass, and saved plots show the coarse
method's numerical damping and its reduction under refinement.

Evidence: `r1304-elastic-reference-v2`, `r1304-elastic-focused-v2` and the
visually checked, readable `r1304-elastic-plot-v2`.

## What this reference does not establish

The closed-form rotor and matrix-exponential cable solutions qualify separate
dry-friction and elastic-deformation limits. Neither is an independent solution
of the complete deforming six-turn cable, body or
drive assembly. Those models retain their own conservation, refinement and
later integrated cross-solver obligations. Do not describe this plot as
independent physical validation of the full system.

The bounded reference implementation and evidence are now present on main in
`simulation/results/r1304-independent-reference` and
`simulation/results/r1304-independent-focused`, along with the elastic reference.
This does not close the parent gate. The plots have been visually inspected.

The main baseline full regression passed 1223 tests with unchanged sources,
zero failures/errors/skips, in 1445.036 seconds (`4a16df0`). Subsequent numerical
candidates and acceptance-tool additions require their own final assembled
validation. Their provisional runtime experiments are documented in the
[refinement contract](r13-03-refinement-contract.md); no accepted multi-turn
resolution or production-performance claim is available yet.

## Higher-order candidate reference and cost checks

The separate Radau candidate has additional bounded analytical checks:
two- and three-stage smooth spring propagation, fifth-order refinement in the
three-stage smooth limit, exact restart, and dry sliding/holding limits.
The three-stage coefficients satisfy all 17 rooted-tree conditions through
order five. These tests establish properties of the integrator, not measured
cable accuracy or fifth-order convergence through stick/slip events.

The compact matrix factorization has three independent tests against dense
solutions and the full bordered factorization, including complex matrices,
multiple right-hand sides, and rejection of nonidentity or coupled variables.
The assembled candidate passes 19 focused tests (`77e5258`). A retained warm
512-resolution step has identical final state and stage guess in all six
alternating factor comparisons. Median full/compact times are 0.5948/0.5221 s.
That approximately 1.14x improvement is a local benchmark on a shared host,
not a full-trajectory speedup claim. Cold compilation is excluded from these
warm medians and retained separately in the benchmark evidence.

Whole-prefix comparisons are being performed before adoption. Their report
tool requires completed unchanged campaigns, fixture hashes, successful exact
restart, matched physical parameters and pulse duration. It reports local
fields and observable histories, but always sets `qualified_window=false`:
one agreeing pair cannot substitute for temporal, spatial and root refinement.
Four focused tests check this separation (`r1304-radau-pair-focused-v2`).

R13.04c/d remain open. The 1233-test full candidate regression predates these
Radau changes; it is not the final regression for the selected solver.

The completed two-stage 0.625 us, 2 ms prefix comparison now bounds the
combined matrix implementation changes over a trajectory. Final displacement
differs by 9.0081e-15 m and velocity by 2.3873e-9 m/s (relative 3.4436e-7).
Observable-history relative differences are below 6e-10. Both runs replay
exactly internally, but cross-implementation states are not bitwise identical.
Evidence: `r1304-radau2-compact-prefix-equivalence`, commit `13daa14`.

Timing terminology matters: the probe's `first_step_elapsed_s` includes the
first integration step and its remaining compilation, but excludes imports
and earlier fixture/model initialization. It is not complete cold-process
latency. Final R13.04 runtime reporting must measure whole-process wall time
separately, and retain concurrent-host-load limitations.
