# R13 optional compiled material integration

The material model has an explicit `numerical_backend` input: `reference`
(default) or `compiled`. Both implement the same Hermite/ALE material velocity,
tension-only elastic integral and kinetic/gravitational energy. The compiled
path uses Numba 0.67.0 / llvmlite 0.49.0 without fast-math reassociation. It
requires resolved elastic quadrature and rejects unsupported settings rather
than changing the quadrature policy.

The reference remains available independently. Backend and compiler versions
are included in configuration/runtime-bound restarts. NumPy, SciPy and
Matplotlib versions were not changed when installing the pinned compiler wheels.

## Numerical checks

The initial tests compare mass, potential, scalar kinetic energy and
complex-step derivatives over 1, 2, 4 and 8 cells. One hundred randomized
taut/slack geometries also compare derivatives; complex velocity inputs are
checked explicitly to prevent accidental removal of their imaginary derivative.
The joined chain checks acceleration, pressure, momentum and power with applied
loads, plus short powered evolution and exact same-backend restart. Cross-backend
snapshot loading is rejected; equivalence is a comparison, not a silent restart
conversion.

## Measured whole-material step cost

These are interleaved repeated measurements with identical states and a
1 microsecond physical step. Cold dispatch/cache loading is recorded separately
in the microbenchmark; it is not included as a repeated execution speedup.

| Cells per free span | Coordinates | Reference step | Compiled step | Speedup |
|---|---:|---:|---:|---:|
| 1 | 17 | 0.282 s | 0.104 s | 2.71x |
| 2 | 29 | 0.354 s | 0.172 s | 2.06x |
| 4 | 53 | 0.945 s | 0.317 s | 2.98x |
| 8 | 101 | 3.757 s | 1.434 s | 2.62x |

The largest step-state difference was `5.12e-16`; force-evaluation acceleration
differences stayed below `6.22e-10`. The isolated scalar-span kernel is faster
by up to about 17x, but **that is not the whole-solver speedup**. These results
do not establish useful-duration or realistic-stiffness feasibility; the
remaining cost is still substantial.

Evidence: `simulation/results/r13d-compiled-hermite/benchmark` and
`chain-benchmark`. Full regression passed **1019 tests**, zero failures/errors/
skips, exact IDs and unchanged inputs (`full-verification`). The 0.3 ms
reference/compiled articulated brake-stop campaign passed all nine gates:
identical contact-mode sequence and event times, exact same-backend restarts,
and maximum final-state difference `2.66e-15` (`event-campaign`). Its elapsed
times include concurrent verification load and are not used as speedup evidence.
R13 remains open, and the optional path is not a new physics model or a seal.
