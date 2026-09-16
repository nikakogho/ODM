# Faster rotating inventory equations, without changing the model

The source-frozen `work/r12-inventory-kernel-v1` checkpoint passes all six
prospective gates. One parameterized test covers 40 arbitrary rotating states,
changing inventory and unconstrained/constrained coordinates. Forty complete
current/Coulomb RHS probes agree within 1.74e-18; mode choices match. Three
1 ms clutch/brake/both locked trajectories agree to better than 1.1e-28 in
their complete states, with unchanged energy errors and source hashes.

The measured full-RHS throughput improves by **2.10x** in this local batch;
complete locked intervals improve by **1.75–1.82x**. Compilation plus initial
tests took 23.72 seconds and is excluded from warm timings. This is not a
universal speed claim and not yet enough to qualify full-stiffness long travel.

The same nine-coordinate mass matrix, complex-step derivatives and linear
solve are compiled without fastmath. The independent Python reference remains
unchanged. Initial compilation failed because Numba requires matching real/
complex dtypes in matrix multiplication; explicit dtype conversion repaired
compilation, without changing the equations or lowering numerical tolerances.

Dependency injection constructs isolated function copies. No module globals or
saved checkpoint backends are replaced. Runtime/backend/source identity must be
bound explicitly before this candidate can own persistent integrated states.
