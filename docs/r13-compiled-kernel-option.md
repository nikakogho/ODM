# R13 practical-runtime option: initial dependency check

The explicit common-state reference remains too slow for useful-duration
realistic-stiffness campaigns. Preserving the reference while compiling its
numerical hot loops is a candidate implementation step, not a measured speedup.

On 2026-09-08 the local environment had no Numba, llvmlite, JAX, Torch or Cython,
and no C/C++ compiler was found on the current command search path. The
[Numba 0.67.0 release](https://pypi.org/project/numba/0.67.0/) provides a CPython
3.14 Windows x86-64 wheel; its [installation documentation](https://numba.readthedocs.io/en/stable/user/installing.html)
describes the supported numerical compiler environment.

A local pip **dry run**, restricted to binary wheels, resolved exactly
`numba==0.67.0` and `llvmlite==0.49.0`, with the existing NumPy 2.5.2 satisfying
requirements. Nothing was installed or activated by that check.

Before adoption:

1. Preserve the current Python implementation as the independent reference.
2. Compile bounded numerical kernels, with no fast-math reassociation initially.
3. Compare geometry, inertia, potential, gradients, acceleration, pressure,
   power, event brackets and full restart trajectories over randomized states.
4. Benchmark cold compilation separately from repeated execution, using the
   same physical model, mesh, timestep and tolerances.
5. Include compiler/runtime versions in source-bound restart and run manifests.
6. Only then use the faster path for realistic-stiffness and duration campaigns.

A speedup does not justify coarsening a failed contact/mesh/peak-load gate or
replacing the changing-material system with the ineligible frozen linear block.

Subsequent work installed these pinned wheels and implemented an explicit
optional backend; see [compiled material integration](r13-compiled-hermite.md)
for its tests, measured speedup and remaining qualification gates. The account
above preserves what was and was not done during the initial dry run.
