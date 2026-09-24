# Increment-state re-tension correction and spatial diagnosis

Scope: fixed-material cable reference only. No payout, person/winch join,
production promotion, or physical safety qualification.

## Re-tension

Absolute-position integration subtracts nearly equal coordinates to obtain
very small changes of segment extension. A new opt-in compiled kernel evolves
increments from an immutable initial state. Segment extension uses a stable
norm-difference identity. Forces still derive from the same tension-only
potential; no damping, projection, or energy correction was added.

This representation change alone did **not** pass trajectory qualification.
`work/r30-increment-retension-v1` at rtol=1e-12 retained a failing velocity
discrepancy of 1.5431e-4 m/s. The first crossing agreed, but later crossings
did not. Historical failures remain intact.

`work/r30-increment-retension-v3` uses rtol=3e-14, atol=3e-17, and three
maximum steps of 0.1, 0.05, and 0.025 times h/sqrt(EA/rho). All three 100 ms
16-segment runs pass the existing conservation and transition gates. Maximum
energy errors are 3.30e-13, 1.31e-13, and 2.58e-13 J respectively.

Both successive comparisons pass the **unchanged** trajectory limits:

| Step fractions | Position difference | Velocity difference | First-crossing difference |
|---|---:|---:|---:|
| 0.1 / 0.05 | 4.627e-9 m | 7.285e-6 m/s | 1.546e-15 s |
| 0.05 / 0.025 | 3.789e-9 m | 6.283e-6 m/s | 8.964e-15 s |

Limits are 1e-7 m, 1e-5 m/s and 1e-6 s. These results qualify this sampled
trajectory and first-event comparison, not every possible slack event,
longer duration, mesh, or coupled configuration. Representation and solver
tolerance changed together; do not assign the improvement solely to either.

## Independent curved-motion diagnosis

`scripts/resolved_cable_modes.py` assembles the analytical tangent stiffness
of the same segment potential, including transverse geometric stiffness, and
solves the small-motion equations by normal modes. It has no timestepping
error. Tests compare its stiffness against independently differenced forces,
check translational nullspaces, initial velocity and linear energy.

`work/r30-resolved-mode-diagnostic-v1` reproduces the nonlinear mesh issue:
64/128 velocity discrepancy is 5.319e-4 m/s, compared with 5.319e-4 for the
nonlinear trajectories. Same-mesh linear/nonlinear differences are only
about 0.7e-5 to 1.1e-5 m/s. Thus spatial discretization is the dominant
source in this small-disturbance case; tighter time integration cannot cure it.

The diagnostic is not a replacement nonlinear cable model. Its analytical
equilibrium permits higher diagnostic meshes without changing the existing
nonlinear nodal model's 512-cell limit. The attempted v2 diagnostic requested
1024 cells through that original model and stopped on its explicit limit;
no completed v2 report exists. The corrected v3 diagnostic constructs its
own analytical geometry. No production domain restriction was relaxed.

The completed v3 linear diagnostic gives the following consecutive mesh
velocity differences: 256/512 = 8.760e-4, 512/1024 = 4.156e-4,
1024/2048 = 2.140e-4 m/s. All still exceed 1e-4 m/s. Refinement improves
the finest comparisons, but a converged nonlinear solution has not been
established. The expensive dense eigensolve is not a runtime recommendation.

`work/r30-increment-comparison-v1` records both passing refined re-tension
comparisons and the retained coarse failure, with input hashes.
`work/r30-increment-mode-tests-v2` records 60 passing focused tests, no skips
or expected failures, and unchanged sources. These include a test that an
extension smaller than absolute-coordinate precision still produces the
correct incremental force. This is not the complete repository regression.

## Remaining gates

1. Resolve nonlinear spatial velocity convergence at tractable runtime.
2. Repeat larger-amplitude, longer-duration and mesh-refined slack tests.
3. Join resolved cable geometry to moving-material payout and the existing
   variational equipment/person system, preserving work, mass and momentum.
4. Re-run the complete coupled qualification; do not swap incompatible states
   into the old cell-average backend.

R40 remains open. There is no human-only blocker at this checkpoint.

## Reproduction

Run with the repository's `.venv-r39-check/Scripts/python.exe` and set
`OPENBLAS_NUM_THREADS=1`, `OMP_NUM_THREADS=1`. Each output must be a fresh path.

```text
python -m scripts.run_resolved_cable_campaign --increment-retension --output NEW_COARSE_PATH
python -m scripts.run_resolved_cable_campaign --increment-refined --output NEW_REFINED_PATH
python -m scripts.resolved_cable_modes --meshes 256 512 1024 2048 --output NEW_MODAL_PATH
```

The modal solver is a dense offline diagnostic, not a proposed real-time
runtime. The existing variational winding implementation already integrates
kinetic energy with two-point element quadrature, whereas this fixed-material
reference uses lumped nodal mass. A future join must explicitly reconcile
those discretizations and compare their trajectories; sharing the same
potential does not make the two mass matrices interchangeable.
