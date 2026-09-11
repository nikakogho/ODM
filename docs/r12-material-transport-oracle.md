# Independent slack-transport counterexample

This is a diagnostic of a numerical formulation, not a replacement of the full
cable solver or closure of R12. It helps distinguish a problem in how we solve
transport from a need for more compute or arbitrary damping.

For a periodic, force-free transverse field at constant prescribed axial speed
u, material acceleration is zero: `(partial_t + u partial_x)^2 y = 0`.
A profile with zero material velocity translates exactly.

Piecewise-linear consistent-mass Galerkin discretization in second-order form
gives `M yddot + 2 u C ydot - u^2 K y = 0`. For the alternating-node mode,
the discrete first derivative vanishes, while the stiffness does not. The
result has a real growth rate `sqrt(12) abs(u) / h`. Refining this discretization
therefore increases the spurious growth rate. This statement is checked directly
against the assembled matrix, not inferred from a plot or fitted simulation.

Instead define material velocity `w = partial_t y + u partial_x y`, then
transport y and w with the same discrete first-derivative operator. The resulting
block operator has no positive real eigenvalues beyond roundoff in this test.
Smooth sinusoidal translation errors at 0.1 s fall from 1.411e-3 at 8 cells to
8.351e-5, 5.208e-6 and 3.244e-7 at 16, 32 and 64 cells. Constant fields and the
material-velocity kinetic-energy identity are also tested.

Three focused tests pass. The report is
`work/r12-material-transport-oracle-v1/summary.json`. These tests were added after
the 261-test full regression, so are not yet part of that count.

## What this does and does not resolve

It proves a concrete discretization failure in an independently specified toy
transport problem. The full deployed rope has changing length, a moving outlet,
body/spool reaction, tension-only constitutive forces and events. The toy result
does not prove those equations have exactly this defect. It motivates a
material-velocity transport candidate with explicit boundary/energy accounting,
followed by matched refinement and full-model comparisons. No current failed
gate is relabeled as passing.
