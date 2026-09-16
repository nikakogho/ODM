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

## Subsequent gates

`work/r12-sparse-events-v1` passes arrest, capacity release and clutch reversal
against fresh resolved explicit trajectories. Maximum complete-state discrepancy
is 4.07e-9, event-time discrepancy below 5.31e-13 s; event kinds and modes agree.

The six 5 ms powered runs at 8/16/32/64 cells, half timestep and independent BDF
all finished. Their first report writer failed on NumPy boolean serialization;
that failure remains in `work/r12-sparse-powered-v1`. The separate assessment
in `work/r12-sparse-powered-assessment-v1` applies the original recorded gates
without rerunning or changing thresholds. It passes: finest height difference
3.54e-12 m, speed difference 1.36e-9 m/s, port-torque difference 5.94e-5 Nm,
complete-state time/solver difference 2.67e-9. This very short nearly-static
case is not sufficient motion qualification. A fresh full 0.7 s rise/stop mesh
campaign is now running.

`sparse_continuation.py` uses a distinct mandatory backend/source identity.
Three focused tests pass: JSON and fresh-process exact continuation at 16 cells,
cross-backend/corrupt policy rejection, and scheduled-command boundaries.
No original saved supervisor is silently converted to the sparse solver.

An additional independent every-column audit (`work/r12-coloring-stress-v1`)
passes 24 seeded nonvertical slack/mixed/taut states at 4 and 16 cells and four
capacity combinations. Colored and ungrouped finite differences agree exactly
in these cases. These deliberately general algebraic probes are not physically
equilibrated scenarios and do not qualify dynamic slack pickup.

The expanded source-frozen experimental regression passes **510 tests**, zero
failures/errors/skips, in 635.46 seconds (`work/r12-sparse-regression-v1`).
This includes the new parameter-input and sparse interval/continuation tests;
the later directional-drive adapter is not included in that count.

After that regression checkpoint, the short powered runner's final summary
writer was switched to the existing strict NumPy-normalizing artifact serializer.
Its two focused serialization tests pass. This is a reporting-only repair;
the failed V1 writer and its separately assessed numerical outputs remain
retained at their recorded source revision, not relabeled as a fresh rerun.

## Complete rise and powered stop

`work/r12-sparse-motion-mesh-v1` now passes the full 0.7 s 160 kg vertical
rise/stop profile with fresh 8- and 16-cell runs, compared with the original
4-cell baseline. All 3,500 sample clocks and modes agree; energy and source/input
identity gates pass. Maximum 8/16-cell differences are 0.332 micrometres body
height, 1.32e-6 m/s body speed and 0.000681 A current. The corresponding 4/8
differences are almost exactly twice as large, consistent with first-order
spatial convergence for this smooth axial reference.

The curve rises about 30 mm; deceleration starts at the dashed 0.3 s line.
The difference panel uses micrometres, not millimetres. Current demand is still
the provisional 16:1/120 A-command reference, not a feasible hardware selection.
This result does not settle transverse/slack/rotating-guide mesh errors.

![Full motion mesh comparison](../work/r12-motion-resolution-visual-v1/motion-resolution.png)
