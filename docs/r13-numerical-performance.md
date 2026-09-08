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
`simulation/results/r13d-arc-cache-validation/tests.json`.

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

## Opt-in common powered DOP853 path

An immutable `adaptive` configuration now selects stateless adaptive increments
inside the existing powered trial. The default remains the original RK4 path.
Electrical, contact and inventory transitions retain their existing event
owners. Source-bound snapshots include the settings; numerical method history
is not hidden outside the state. Electrical/thermal/boundary caps remain active
on internal steps. The wave cap is explicit and limited to one crossing, with
10% headroom for changing material intervals; it is not an accuracy guarantee.

The initial nine short soft-material runs passed all six comparison gates:
smooth power, diode extinction and BMS opening, each compared with 0.5 us RK4,
coarse adaptive and refined adaptive macrosteps. Maximum packed-state difference
was 2.14e-14; energy residuals stayed below 1e-8 J and restarts were exact.
The smooth run took 10.29 s for RK4 versus 1.34 s for coarse adaptive under
concurrent test load. Adaptive event-heavy cases were slower, not faster.
Evidence is in `simulation/results/r13d-adaptive-comparison/summary.json`.

The first stiff supported probe is deliberately a horizontal preloaded receiver
and passive floor pad, **not** the final wall-ascent configuration. Retained
setup/trajectory failures exposed refined extra-rotor indexing, NumPy scalar
type handling, an initially over-tight changing-interval cap, and scale-sensitive
mobility passivity testing. These failures are not counted as passing physics.

The mobility check now uses diagonal congruence scaling before testing symmetry
and the minimum eigenvalue, at the same 1e-10 threshold. This preserves the
mathematical inertia/signature and leaves the actual operator unchanged: no
eigenvalue clipping, artificial damping, or force/energy tolerance change.
The failing 2-cell example had mobility scale 1.54e6 and inertia condition number
1.40e8; its raw negative nullspace eigenvalue was only -5.70e-10. Further
validation must still check the original force/constraint/energy residuals.

The budgeted 10 us stiff receiver/floor probe completed all four 1/2-cell,
4/8-macrostep runs with exact restarts. Its largest saved total-energy residual
was 1.17e-10 J. Packed temporal differences were 1.95e-12 (one cell) and
6.45e-6 (two cells). **Spatial agreement does not pass:** the two meshes
predict substantially different guide normal loads. These initialized curves
are not a solved static equilibrium. The [saved-sample plot](../simulation/results/r13d-stiff-supported-budgeted/short-probe.png)
shows this explicitly. No hardware-load prediction follows from energy balance.

A separate profiling experiment identified duplicate complete material assembly:
the common body solve already owns it, but contact setup computed it again
while using only kinematics and pressure maps. A process-local candidate removes
the unused second solve and produces exactly identical accelerations/contact
forces for the stiff 1/2-cell states. Median evaluation times fell from
0.0390 to 0.0206 s and 0.0612 to 0.0326 s under concurrent test load. Evidence:
`simulation/results/r13d-contact-assembly-candidate/summary.json`. Production
adoption and event/reference validation are the next step, not yet claimed here.

Full regression for the current cache/adaptive/scaled-passivity implementation:
**1,060 passed**, no failures/errors/skips, exact unique test-ID coverage,
unchanged source/test/scenario manifest, 345.5 s. Evidence:
`simulation/results/r13d-adaptive-full/regression.json`.

## Single-owner assembly adopted

Contact kinematics are now separated from standalone material dynamics. The
common body/contact path performs one material-force assembly, not two. The
standalone contact solver still assembles its own dynamics as before.
Validation: 32 focused tests, nine repeated electrical/event comparisons, and
four stiff short runs. Every stiff final vector matches the pre-extraction
baseline bit-for-bit; frozen accelerations and the original powered trajectory
also match exactly. The internal-cap bypass is additionally guarded so calling
the mechanical RK4 entry point directly cannot inherit adaptive privileges.

The stiff fixture is now in `simulation/tests/r13_stiff_fixture.py`, included in
the normal hashed test-input manifest rather than imported from an untracked
script dependency. Evidence: `r13d-single-assembly-tests`,
`r13d-single-assembly-events`, and `r13d-single-assembly-stiff` under results.
