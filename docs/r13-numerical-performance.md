# R13 numerical performance: measured progress, open qualification

The original common material solver remains the reference. A process-local
basis-cache candidate gave identical complex-step elastic integrals in 100
random cases and identical common-chain accelerations for 1/2/4/8 free-span
cells. Measured median speedups were 1.15–1.20x under concurrent regression
load, not a claim of real-time performance.

The pure basis cache is now enabled. It has bounded capacity, returns copies
of arrays, and stores no evolving physical state. Polynomial factors are
cached separately to preserve floating-point multiplication order. The
focused validation passed 25 tests with exact test IDs and unchanged sources,
including cold/warm/evicted caches, complex perturbations, frozen old traces,
and an exact source-bound restart across an inventory impact after cache clear.

Evidence: `simulation/results/r13d-arc-cache-candidate/summary.json` and
`simulation/results/r13d-arc-cache-validation/summary.json`.

## Stiff integrator experiment, not an integrated design result

The first experiment uses EA=2.5 MN and density=0.015 kg/m, but only a
manufactured equilibrium, 20 microseconds, and one free-span cell. Constant
generalized balancing forces are numerical actuators, not actual supports.

DOP853 completed at relative tolerances 1e-8 and 1e-10; Radau completed at
1e-8. Tight Radau was stopped after more than 150 CPU seconds without a result.
The inputs, three completed rows and termination record are retained in
`simulation/results/r13d-stiff-integrator-probe/`. This is incomplete evidence,
not a successful four-case campaign. The rerun adds per-case evaluation and
wall-time budgets and writes to a new directory. Reported solver nfev does not
include all numerical Jacobian probes, so actual force calls are counted too.

Useful-duration performance, physical supported geometry, switched events,
distributed refinement and complete restart behavior remain required before
any alternative integration method can close R13.
