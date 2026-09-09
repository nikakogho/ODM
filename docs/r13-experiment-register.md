# R13 numerical investigation register

This register points to preserved unsuccessful strategies without presenting
them as accepted runtime features. Main checkpoint R13 remains open.

| Experiment | Preserved commit | Outcome |
|---|---|---|
| Constant stage predictor | `f921dfc` on `codex/r13-sparse-assembly` | Ten focused tests pass; full contact exceeds 180 s after three complete milliseconds. Not promoted. |
| Isolated Newton-floor probe | `136b4c4` on `codex/r13-roundoff-study` | Four roots converge; does not establish roundoff as the full-run bottleneck. No stopping rule relaxed. |
| Conservative smooth strain activation | `1920bc0` on `codex/r13-smooth-activation` | Four full cases exceed 300 s after only one complete millisecond. Not promoted. |
| Source-bound contact diagnostic | `1920bc0` on `codex/r13-smooth-activation` | Reads actual model parameters, verifies fixture hash, snapshots inputs, rejects unsupported laws; rendered images inspected and label bug corrected. |
| Balanced 40 N static initial state | `f70017b` on main | Both meshes satisfy loaded force balance with unchanged material lengths/mass; not a dynamic loading-history simulation. |
| Prepared-tail regression | `758b055` on main | 1,156 tests pass, exact coverage, 538.609 s; not contact convergence. |
| Campaign input/restart bounds | `59e5a93` on main | Seven focused tests pass; exact input snapshots and separate bounded replay phase. |

The fixed-end relaxed fixture initially carries about 13.2 N, not 40 N. Its
tail nearly unloads during the driven pulse. It remains a difficult fault/stress
case, but cannot be substituted for a controlled 40 N nominal tail condition.
The new constant-force boundary is itself idealized: the actual tail drive,
storage, finite inventory and control still need to be joined before R13 seals.

As of this register, the balanced-tail 32-mesh, 1e-3-relative-tolerance test has
completed the forward 10 ms interval in 689.218 s with accepted energy checks;
restart replay and finer/tighter comparisons are still running. This is not
yet a qualified trajectory or a practical whole-system runtime.

## Subsequent verified progress

The first balanced-tail trajectory later completed exact midpoint replay;
`d65b2b2` retains it and the failed shorter attempts. The epsilon=1e-4 candidate
also completed at 32, 64 and 128 subdivisions. At relative tolerance 1e-5 and
energy absolute scale 1e-11 J, the 64-to-128 differences in the six recorded
metrics are all below 0.5%. This is a local comparison across independently
prepared meshes, not a passing all-axis campaign audit: tighter tolerances and
the dry-friction limit remain open, and the 128 mesh uses its separately
hashed fixture rather than the older combined 32/64 fixture file.

The main-branch evidence/import/diagnostic integration regression in
`r13-evidence-tools-full` passes all **1,166 tests**, exact test-ID coverage,
zero failures/errors/skips and no changed source files, in 490.065 seconds.
Experimental solver branches have separate scoped tests and are not silently
included in this count. No R13 or later checkpoint completion is asserted.

## Unsplit dry contact added as an experiment

The endpoint-Coulomb reference now has a completed 32-mesh 10 ms pulse and
exact midpoint replay, with numerical kinetic loss kept separate from friction
work. Its 5 us attempt initially hit a 300 s budget. The fixed-coordinate
roundoff failure and duplicate test-discovery failure are both retained.
[Detailed method, results and boundaries](r13-monolithic-endpoint-reference.md).

After including the experimental solver and its tests on main, the full suite
passes **1,179 tests**, with exact test-ID coverage, zero failures/errors/skips
and no source changes, in 596.568 seconds. Evidence:
`simulation/results/r13-monolithic-main-full/regression.json`.
This regression includes experimental code without enabling it in the
supported-body runtime. R13 and R14–R33 remain open.

The analytical impulse-Jacobian and value-only geometry optimizations,
explicit numerical warm-start state and fail-closed audit subsequently pass
the full **1,188-test** regression in 561.543 seconds, with exact coverage,
no failures/errors/skips and unchanged sources. Evidence:
`r13-monolithic-optimized-main-full`. This run precedes the incremental-strain
roundoff fix and does not cover that later change.

The incremental-strain implementation, saved scientific plotting and
cross-configuration evidence importer then pass the full **1,199-test** suite
in 495.655 seconds, exact coverage and unchanged sources, with no failures,
errors or skips. Evidence: `r13-incremental-and-import-main-full`. The later
carrier-translation precursor and consistent stick/slip Jacobian have their
own focused evidence and are not included in this historical count.
