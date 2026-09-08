# R13.d — exact within-stage integral optimization

Profiling identified repeated geometric work in elastic integration, rather
than the small matrix solve, as the main cost in the closed material reference.
The optimized path prepares each exact Hermite tangent once per force-evaluation
stage and reuses it at elastic quadrature points. It retains the original
quadratic tangent expression and arithmetic order, including complex-step
derivatives. Small temporary padding arrays were also removed.

There is no persistent cache, interpolation in time, relaxed stiffness, changed
quadrature order or new physical approximation. The original full-geometric
elastic evaluation remains selectable as a reference path.

The interleaved 40-pair benchmark passed all four gates: identical mass/potential
integrals, identical complete state after five evolving hybrid steps, median
speedup greater than 1.1, and unchanged sources. Measured integral speedup was
**1.74x**. This is a local integral microbenchmark, not a claim of that speedup
for the whole simulation or of real-time performance.

Two new tests compare real/complex tangents and full integrals/derivatives.
An initial complex tangent comparison exposed last-bit differences from
reversing scalar/vector multiplication order. Restoring the reference arithmetic
order made the exact comparisons pass; the tolerance was not widened.

Evidence: `simulation/results/r13d-integral-fast-path/summary.json`.
All **37 focused dependency tests** pass, with zero failures/errors/skips and
unchanged source manifests (59.1 seconds). This includes hybrid events/restart,
world coordinates and the new common articulated assembly.
