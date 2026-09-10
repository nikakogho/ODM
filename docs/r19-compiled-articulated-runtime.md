# R19/R12 compiled articulated evaluation

The articulated model has an explicit `reference` or `compiled` backend;
reference remains the default. Both evaluate the same mass, potential,
joint-damping and force equations. The compiled path uses a directional
mass derivative rather than retaining the full derivative tensor. No DOF,
physical damping or integration accuracy limit is removed.

The reference expressions now explicitly give inertia/joint/gravity arrays
the coordinate dtype. This makes complex differentiation compile correctly
without changing the real or complex mathematical expressions. An initial
Numba tuple-diagonal typing error was fixed this way, not by dropping terms.

Four tests compare 1/2/4-segment trees with nonzero gravity and forces,
invalid-state rejection, joined acceleration/energy/momenta and complete
actual-current trajectories in all four free/static drive modes. The complete
source-frozen experimental suite passes **180 tests**, no failures/errors/skips,
in 104.46 s (`work/r19-compiled-articulated-regression-v1`).

The backend and compiled source are retained in restart provenance. Independent
reference evaluation remains available. Short launch runs on both backends are
the next whole-path parity check; kernel parity alone is not a lifecycle claim.
Cold compilation and warm execution must be distinguished in runtime reports.

Separately, profiling a warm free-port eight-cell rigid hybrid fixture shows
100 steps plus energy evaluation in about 0.254 s under instrumentation
(`work/r12-hybrid-profile-v1`). Force integration and hybrid mode checks dominate;
dense energy mass assembly costs about 0.032 s. This simple profile excludes the
springs, adaptive subdivisions and event structure of the longer lifecycle and
does not explain all its cost. It is not a full-duty performance benchmark.
