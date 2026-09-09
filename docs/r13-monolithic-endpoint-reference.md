# R13 unsplit endpoint-Coulomb reference

This is an experimental fixed-carrier solver, not an accepted supported-body
runtime. R13 remains open; no later checkpoint is passed by this investigation.

The implementation solves end velocities, rotor speed and tangential impulses
together. Positions use backward-Euler kinematics. Conservative spring/contact
forces use the invariant discrete gradient. Coulomb contact uses the endpoint
disk equation and does not use the Model's velocity regularization epsilon.
The positive effective-mass scale changes root conditioning, not the contact law.

Friction work and kinetic algorithmic loss are separate. The latter is
`0.5 sum(m |delta v|^2) + 0.5 J delta omega^2`. An isolated coarse stopping step
can lose essentially all its energy numerically despite reaching the right
final speed. Such a step is not a valid heating prediction. Tests explicitly
retain that counterexample and verify first-order loss reduction in sliding.

## Numerical implementation and tests

The dense reference and bordered-banded Newton method solve the same residual.
The band uses colored local differences; the global shaft-reaction row is
assembled separately and checked against individual column perturbations.
Rank-redundant reactions use a minimum-norm linear correction if the band is
singular, but the original nonlinear residual must still pass its certificate.
No reaction regularization or post-step physical projection is introduced.

An initial six-turn attempt exposed tiny nonzero pinned velocities that caused
the next step's strict input check to fail. Fixed coordinates are now removed
from physical trial geometry; dummy root slots have identity equations. A
two-step test checks that fixed positions/velocities remain exactly fixed.
The original failed campaign is retained in `r13-monolithic-six-turn`.

The first sparse test run discovered imported test classes twice: 22 numerical
passes were therefore an invalid coverage result. Module imports fixed the
duplicate discovery; the failed evidence is retained, not overwritten.

The latest focused suite has **13 passing tests**, exact unique test coverage,
no changed sources, in 34.395 seconds. It includes analytic stopping/sliding,
energy, independent short sliding reference, rotational covariance, dense/band
agreement, derivative checks, fixed coordinates, replay, invalid inputs and
source-bound CLI output. This is focused coverage, not a full repository run.

## First six-turn result and current limits

The balanced 40 N, 32-subdivision, 10 ms pulse completes at 10 us steps with
exact midpoint replay. Final angle is 0.000145910914 rad and shaft speed is
-0.163036394 rad/s. Friction work is 0.00164090891 J and algorithmic loss is
0.00000280162 J. The cumulative axial angular residual is 2.2029e-9 N m s.
Forward runtime is 178.875 s; including replay, 274.014 s.

At 5 us steps the original implementation exceeds its 300 s forward budget
near 9 ms. It is not a completed comparison. The 10 us result alone does not
establish timestep convergence, mesh convergence or acceptable runtime.

Compilation now removes Python loops in the contact scaling and global
Jacobian row, with the original equations retained. The new driver records
explicit provisional physical parameters, tension and element contact-force
peaks, angular residuals and replay progress. A new 32/64-mesh, 10/5/2.5-us
campaign is running under a 900 s budget for each forward/replay phase.
Peak force/heat, root tolerance and numerical-loss sensitivity remain required.

The cylinder is still fixed and infinite. The tail is a constant world force,
not a tail controller/storage drive. This reference does not include body
rotation, inventory transport, a real gearbox/brake/clutch chain, electrical
feedback or support motion. These missing joins cannot be certified by this
small pulse or by agreement between two numerical contact methods.
