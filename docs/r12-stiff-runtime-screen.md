# R12 stiffness/runtime screen and exact mass-solve candidate

An independently differentiated analytical tangent-stiffness screen confirms
the computational problem: at the provisional EA=2.5 MN, 32 elements and
0.3 m deployed line, the present mechanical step rule gives 2.90e-8 s, or
34.4 million steps per simulated second at that fixed length. This is not a
measured cable specification or a total launch runtime estimate. The held-
chassis taut linearization has an RK4 stability bound about 20 times larger,
but stability does not establish nonlinear/event accuracy and no timestep
guard is relaxed on that basis. Three analytical spectrum tests pass.

The free-node cable mass block is an isotropic tridiagonal consistent-mass
matrix coupled to a small set of body/drum coordinates. An exact Schur solve
therefore replaces a large dense solve with tridiagonal elimination and a
small dense solve, without changing any physical DOF. Two tests exercise 60
mesh/length/body configurations plus multiple RHS and invalid structure.

Warm mass-solve-only timings in `work/r12-arrow-mass-benchmark-v1` show the
candidate kernel at 24.2 us versus 4824 us dense for 32 cells, and 39.7 us
versus 15750 us for 64 cells on this host. The checked Python wrapper is slower
than the kernel and is separately reported. These timings exclude assembly,
derivatives, events, integration and JIT: they are not a lifecycle speedup.
The next join must verify full acceleration and constrained reaction parity.

The structured solve is now joined for meshes of at least eight cells,
including static constraint reactions and hybrid port mobility. Full reference
acceleration, dense constrained projection and reaction comparisons pass;
the source-frozen regression passes 162 tests in 76.69 seconds
(`work/r12-arrow-joined-regression-v1`). No physical or timestep limits change.

Crucially, the full acceleration benchmark does NOT reproduce the kernel-only
speedup: 32 cells improve only from 3495 to 3339 us, and 64 cells from 23288 to
22825 us. The assembly/directional-derivative path dominates. The next target
is local sparse mass assembly, with separate dense-matrix, kinetic-integral
and complex directional-derivative checks. Do not extrapolate the kernel
timings into a claimed whole-system acceleration.

## Local assembly join (2026-09-11)

Local element assembly now replaces dense per-element products for both the
mass matrix and its complex directional derivative. Independent dense matrix,
kinetic energy and derivative checks cover 1–64 cells, short/long payout and
optional bodies. The source-frozen regression passes **164 tests** with no
failures, errors or skips in 70.19 seconds (`work/r12-sparse-joined-regression-v1`).

The full mechanical acceleration benchmark now measures:

| Cells | Original dense (us) | Local assembly + structured solve (us) |
|---|---:|---:|
| 8 | 247.7 | 129.1 |
| 16 | 732.8 | 188.1 |
| 32 | 3475.1 | 438.5 |
| 64 | 26762.9 | 785.1 |

Maximum absolute acceleration disagreement is 1.40e-9 across these cases.
Cold first calls take 34.12 seconds dense and 17.55 seconds optimized.
Evidence: `work/r12-sparse-acceleration-benchmark-v1/summary.json`.
These are not full lifecycle timings. No constitutive parameter or accuracy
tolerance changed. Fresh four/eight-cell lifecycle runs are required because
the source-bound comparison correctly rejects mixing old and new sources.
The eight-cell run has a bounded 1200-second budget: the prior four-cell run
took 490 seconds and eight cells require approximately twice the CFL steps.
This budget permits a diagnostic refinement run, not relaxation of its gates.

Both fresh lifecycle runs completed with unchanged sources: four cells in
455.26 s and eight cells in 1029.91 s. Their maximum energy discrepancies are
8.35e-8 and 4.58e-8 J respectively. Neither achieves quiet hold at one second.
These timings include concurrent work on the host and are not a controlled
before/after lifecycle speed benchmark.

The four/eight-cell comparison **fails** unchanged gates. Capture timing differs
by 0.11336 ms (limit 0.100 ms) and motor angle by 0.10653 rad (limit 0.001 for
shared coordinates). Position 0.444 mm, material velocity 0.01982 m/s, tension
0.515 N and shared rates 0.04249 remain inside their declared limits. The earlier
two/four-cell motor angle difference was 0.07880 rad, so these meshes do not
demonstrate monotonic convergence. A diagnostic decomposition confirms that
motor angle, not person position, dominates the aggregate coordinate error;
the original gate remains failed, not reclassified on this basis.

Evidence: `work/r25-viscosity6-sparse-mesh4-v1`,
`work/r25-viscosity6-sparse-mesh8-v1`,
`work/r25-viscosity6-sparse-mesh-comparison-v1`, and
`work/r25-viscosity6-sparse-coordinate-diagnostic-v1`.

A sixteen-cell run is now explicitly budgeted at 3000 s, retaining all physical
parameters, timestep guards, adaptive tolerances and comparison thresholds.
This bounded increase follows the measured 1029.91 s eight-cell run and doubled
CFL step count plus increased per-step work. Its purpose is to test whether
the spatial error begins to converge; it must not be called passed before
completion, source verification and comparison. A failure or exhausted budget
must retain its state rather than silently extending or loosening the test.
