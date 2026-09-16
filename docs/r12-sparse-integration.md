# Sparse Jacobian candidate

The mechanical equations, central finite-difference increments, integrator
tolerances and energy quadrature remain unchanged. Structural graph coloring
groups independent perturbations, and sparse factorization replaces dense
factorization. No heat or force correction is introduced.

`work/r12-sparse-interval-v1` passes full-state parity below 1e-6, identical modes,
energy discrepancy below 1e-6 J, unchanged-source checks and three tests.
The tests independently compare every Jacobian column at perturbed 4/8-cell
states and four clutch/brake capacity combinations, compare an 8-cell complete
interval, and check coloring coverage/non-overlap through 128 cells.

| Cells | Dense seconds | Sparse seconds | Ratio |
|---|---:|---:|---:|
| 8 | 0.715 | 0.637 | 1.12 |
| 16 | 6.715 | 0.750 | 8.96 |
| 32 | 14.658 | 0.882 | 16.62 |
| 64 | 39.289 | 1.342 | 29.29 |

These are single 0.2 ms brake-held intervals on a loaded machine, with compilation
cost 7.50 seconds reported separately. They are not a whole-duty speed claim,
spatial-convergence result or backend adoption. Event and moving-load checks
must pass separately; original lifecycle replay continues with its original
source-bound backend.
