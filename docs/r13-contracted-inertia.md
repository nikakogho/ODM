# R13.d — contracted inertia derivatives and distributed performance

The equations require the gradient of kinetic energy at fixed generalized
velocity and the directional derivative of the mass matrix along that velocity.
They do not require retaining the full three-index derivative tensor. The
contracted implementation evaluates scalar kinetic energy for coordinate
derivatives and one directional mass derivative. The previous full-tensor
implementation remains available as an independent computational reference.

Within each piecewise span, geometry inputs are validated once per integration,
not repeatedly at every quadrature sample. Scalar kinetic evaluation contracts
the nodal Jacobians with velocity before quadrature. Taut energy quadrature
evaluates the tangent only, rather than building unused geometric Jacobians.
No material law, stiffness, quadrature resolution or physical damping changed.

## Saved benchmark

The interleaved reference comparison spans 17, 29, 53 and 101 coordinates
(one, two, four and eight cells per free span). Maximum acceleration discrepancy
is 7.11e-15 and power error 2.09e-17 W. All three declared gates pass.

| Cells per span | Coordinates | Full/contracted median force-evaluation speed ratio |
|---|---|---|
| 1 | 17 | 1.01 |
| 2 | 29 | 1.14 |
| 4 | 53 | 1.33 |
| 8 | 101 | 1.62 |

Both columns use the current optimized geometric integration. These interleaved
timings were obtained under concurrent verification load. Separately observed
eight-cell complete-step time improved from about 10.3 to 3.8 seconds across
the combined derivative/geometric changes; that comparison is indicative, not
an isolated reproducible speedup gate.

Evidence: `simulation/results/r13d-contracted-inertia/summary.json`.
The full regression passes **979 tests**, zero failures/errors/skips, exact
discovered/executed IDs and unchanged source manifests (337.3 seconds).
The [evolving mesh campaign](r13-distributed-evolution.md) also passes all seven
declared gates; it does not yet qualify realistic stiffness or peak loads.
Even the improved runtime is not real-time, and realistic-duration/stiffness
performance remains an explicit integration requirement.
