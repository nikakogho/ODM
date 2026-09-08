# R13.d — separate sliding and static-traction references

These are two verified model routes, **not yet a combined holding/sliding
transition integrator** and not the supported-body seal. The distinction is
intentional: a kinetic regularization cannot establish static holding.

## Sliding evolution

Each guide integration point applies a tangential force opposing its actual
material-to-rotor slip velocity. Its magnitude uses `mu * normal * tanh(slip/v0)`.
The normal reaction includes tension curvature, gravity, carrier motion and
material acceleration. Since friction changes that acceleration, the coupled
linear acceleration relation is solved together. Ill-conditioning or required
negative normal contact is an explicit failure, not an opportunity to assume
more grip.

The generalized friction forces act on material coordinates and the owned
traction rotor. Carrier reactions arise through the same coupled mass matrix.
Friction heat is independently integrated from force times slip, while the
constraint-work ledger remains separate. Unit checks exercise signed sliding,
instantaneous power, momentum, evolving heat and exact disabled replay.

The guarded fixed-RK4 reference limits both elastic-wave and regularization
rates. A separate stateless DOP853 reference is cross-checked against it and
against tolerance refinement. It does not silently replace the supported
runtime or provide switching/event qualification.

## Static-force feasibility

The static solve asks whether there exists a contact-force distribution that:

- maintains zero slip acceleration at the resolved contact points;
- respects each point's finite static-friction capacity and nonnegative normal
  reaction, including the force's effect on carrier acceleration;
- keeps the traction rotor held within an explicit finite brake torque;
- preserves the storage-exit constraint.

This is a constrained linear feasibility problem. SciPy's HiGHS dual-simplex
and interior-point routes are both exercised; returned solutions undergo an
independent force-capacity and acceleration-residual check. Numerical solver
failure is not classified as physical infeasibility. [SciPy linprog documentation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.linprog.html).

The distribution can be nonunique. Minimum total absolute contact force selects
one certificate; it is **not** a unique local stress or wear prediction. Inputs
already sliding, or with insufficient contact resolution, are rejected as
outside this instantaneous sticking calculation.

Tests include both signs of brake torque, inadequate brake capacity, inadequate
friction, balanced rest and twenty randomized load/cross-solver comparisons.
The manufactured generalized loads are solver-verification inputs, not a
claim about lifting a person or a tested hardware rating.

## Environment and remaining work

The 20 ms sliding campaign passes all nine declared gates. With a provisional
1e-4 kg m2 traction-rotor inertia, speed decreases from 5 to 0.553 rad/s: this
is **not a completed stop**. Friction heat is 0.904 mJ. Energy errors stay below
2.1e-14 J over the three tolerance settings. A separate 1 ms fixed-RK4 versus
DOP853 comparison differs by 1.2e-13 in generalized velocity and 4.6e-17 J in
heat. These smooth-case results do not qualify nonsmooth stick/slip events.

Both static solver methods agree across all 15 load/brake combinations,
including feasible and infeasible cases. For the 0.1 N manufactured load on
each end material coordinate, required brake torque is about 0.009804 N m;
0.01 N m succeeds in that mathematical case while a zero-capacity brake does
not. Higher loads also expose the friction limit rather than being forced to
hold. These values are not hardware-sizing conclusions.

Full repository regression: **931 tests, zero failures/errors/skips**, exact
discovered/executed test IDs, unchanged source manifest, 310.2 seconds.
Evidence: `simulation/results/r13d-traction/summary.json` and `full-verification/`.

![Saved traction checks](../simulation/results/r13d-traction/traction-checks.png)

SciPy 1.18.0 is installed in the existing repository-local `.venv-reports`;
global Python packages were not modified. NumPy remains 2.5.2 and Matplotlib
3.11.1 on Python 3.14.6. `simulation/requirements-r-checkpoints.txt` pins the
dependencies. Use `.venv-reports/Scripts/python.exe` for the new SciPy-dependent
tests and campaigns, or install that requirements file into another environment.

Still open: partial stick/slip and transition events, finite storage exhaustion
events, source-bound restart of the entire joined chain, distributed spatial
refinement, connection to the articulated supported body and electrical drive,
then R13's full integration seal. No later checkpoint is complete by implication.

Follow-up: the [hybrid traction reference](r13-hybrid-traction-reference.md)
now demonstrates a localized rotor-stop/slip-reversal case and exact restart;
it does not retroactively turn this separate-reference report into a full
supported-runtime qualification.
