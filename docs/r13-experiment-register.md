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
