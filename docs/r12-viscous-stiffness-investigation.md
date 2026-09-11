# R12 physical viscosity changes the numerical stiffness

The sixteen-cell 6 Ns lifecycle starts much more slowly than an elastic-wave
CFL count alone predicts. This is not evidence of hardware infeasibility.
A new tangent calculation exposes the viscous decay modes of the exact
implemented Kelvin-Voigt force. Its damping matrix is the sum of
`h * viscosity * rate_map.T * rate_map` over taut elements. Two tests verify
the matrix against the actual force and dissipated power, positive
semidefiniteness, zero-viscosity behavior and mesh scaling.

For the provisional EA6000 N, 6 Ns, 0.3 m deployed fixture:

| Cells | Outer wave-based step | Taut RK4 stability bound | Ratio |
|---|---:|---:|---:|
| 2 | 9.487 us | 53.031 us | 0.18 |
| 4 | 4.743 us | 4.952 us | 0.96 |
| 8 | 2.372 us | 0.913 us | 2.60 |
| 16 | 1.186 us | 0.210 us | 5.65 |
| 32 | 0.593 us | 0.051 us | 11.54 |

The existing error controller must subdivide unstable/insufficiently accurate
outer trials; refining the mesh adds a viscous stiffness cost as well as more
degrees of freedom. These held-chassis linearized bounds are explanatory,
not permission to change nonlinear accuracy limits. Coefficients remain
unmeasured. Evidence: `work/r12-viscous-spectrum-v1`.

A separate warm sixteen-cell free-port profile does not show a speed win from
setting `OPENBLAS_NUM_THREADS=1` (0.312 vs 0.310 s for 100 instrumented steps).
This rejects that narrow suspected bottleneck for this profile, not all
possible BLAS effects. It excludes the damped lifecycle's actual environment
and adaptive rejection pattern.

## Implicit candidate, not promoted

`scripts/implicit_material_trial.py` compares SciPy Radau with DOP853 on the same
passive moving-carrier equations, with explicit positive physical dissipation.
The initial v1 run accidentally included a second Numba specialization inside
the first Radau timing. v2 makes stage arrays contiguous and source-binds the
report; v1 is retained, not cited as a warm benchmark.

At 16 cells over 0.1 ms, the v2 Radau run takes 210 RHS evaluations / 23 accepted
steps versus DOP853's 3206 / 208. Times are 0.641 vs 1.122 seconds on this host;
both have energy discrepancies below 3e-15 J and final-state agreement below
1e-6. Two/eight-cell comparisons also pass. Three tests cover exact free fall,
cross-solver/tighter-tolerance agreement, positive heat and invalid domains.
Evidence: `work/r12-implicit-material-screen-v2`.

This is a short passive fixture, not the full hybrid lifecycle. Actual-current,
static-port and discontinuous friction/capture events must be separately
joined and checked before using the candidate to resolve the failed spatial
gate. Numerical dissipation from an implicit method must not be mistaken for
the physical heat ledger; the unchanged energy/refinement checks remain required.

## Actual-current and event candidate

`implicit_drive_trial.py` integrates the same actual-current circuit and
reduced static clutch/brake coordinates using Radau increments. Three focused
tests cover all four fixed modes against small explicit steps, energy,
overload rejection, electrical isolation and interval halving.

The first hybrid join failed its heat and capacity-event tests; the retained
failure record is `work/r12-implicit-hybrid-failure-v1/README.md`. The corrected
candidate does not clip negative heat. It integrates nonnegative physical heat
rates with positive Gauss weights on the accepted dense trajectory, compares
orders 3 and 6, and rejects an excessive correction to the provisional implicit
heat state. Internal Newton friction evaluations use a smooth fixed-mode
extension, while accepted nodes and quadrature points retain physical capacity,
slip-sign and heat checks. This prevents Newton iterates from masquerading as
real mode transitions. These sampled checks are not continuous-contact proof.

Five hybrid tests now cover free/static parity, synchronization, abrupt and
within-interval capacity loss, timestep/event refinement, spatial momenta and
separate simultaneous clutch/brake heat. The ideal receiver candidate adds
capture/miss/failure and refinement comparisons. A full source-frozen regression
and an initial 20 ms lifecycle trial now pass. The source-frozen experimental
suite has **198 passing tests**, no failures/errors/skips, in 107.89 s
(`work/r12-implicit-hybrid-regression-v2`). The four-cell 20 ms trial completes
with unchanged sources in 70.67 s including startup and maximum energy error
1.16e-10 J (`work/r25-implicit-initial20ms-v1`). Its half-interval and independent
explicit comparisons are still pending. Neither this text nor the passing
focused checks promotes the candidate to the original lifecycle.

The initial 20 ms half-interval and explicit cross-solver checks now pass, with
maximum rate differences 1.36e-12 and 7.60e-13 respectively. The checker verifies
physical models, controllers, common physics sources and the explicitly named
solver difference, and hashes its input reports. Two negative tests reject
source/model/shape changes and failed numerical gates. Evidence:
`work/r25-implicit-initial20ms-comparison-v2`.

The next 0.5-second run **fails at about 45.2 ms**, retaining full state and
unchanged sources, on `Physical heat quadrature unresolved`
(`work/r25-implicit-capture500ms-v2`). Its maximum energy discrepancy before
failure is 1.16e-10 J. A fixed quadrature order is insufficient near the
transition. The next repair is adaptive quadrature, then numerical interval
refinement if its physical integral disagrees with the implicit state—not
loosening the heat acceptance criterion.

A sixteen-cell initial 20 ms implicit trial completes in 371.36 s. Repeating
with `OPENBLAS_NUM_THREADS=1` completes in 153.12 s. These runs were not isolated
benchmarks, so timings are diagnostic rather than a controlled speed claim.
The earlier free-port profile did not predict this cost: the implicit solver
also factors a larger state Jacobian. The raw reports retain both outcomes;
environment selection is recorded here and in the executed command, not yet
inside the runner's runtime metadata. No mesh-convergence claim follows.

The fixed-interval implicit solver now has an explicit 20,000-evaluation
ceiling, with a test that budget exhaustion raises rather than silently
accepting. The corresponding pre-scenario full suite passes 200 tests
(`work/r12-implicit-bounded-regression-v3`).

## Adaptive heat repair and retained limits

The first adaptive repair also failed independent tests: interior Gauss rules
could both miss an endpoint kink, and allocating error tolerance in proportion
to interval width prevented convergence at a jump. The repaired positive-weight
integrator compares Gauss rules with endpoint/midpoint samples and refines the
largest estimated error against a global budget. Polynomial, kink, discontinuous
and negative-rate cases are tested. This remains an error estimator, not a proof
against every possible unsampled oscillation. Numerical heat-resolution failures
alone trigger bounded interval refinement (20 levels and 256 calls); physical
domain and evaluation-budget failures are not swallowed.

The retained 45.2 ms state passes a diagnostic next interval under the repair
(`work/r12-implicit-heat-repair-diagnostic-v1`). This explicitly changes solver
sources and is not a source-equivalent restart or continuous acceptance. The
fresh experimental regression passes **207 tests**, with no failures, errors,
skips or expected failures and unchanged sources, in 104.55 s
(`work/r12-adaptive-heat-regression-v4`). A fresh continuous 0.5 s run is pending.

The explicit sixteen-cell run exhausted its 3000 s budget at 0.471445813 s,
after capture at 0.425512612 s, with maximum energy discrepancy 1.86e-9 J
(`work/r25-viscosity6-sparse-mesh16-v1`). This is incomplete. The capture time
already differs materially from the eight-cell value; small energy error does
not establish trajectory convergence. A source-bound continuation to 1 s has
an additional declared 1800 s budget, based on the faster post-capture progress.

The repaired fresh implicit 0.5 s run now completes in 892.41 s, 5002 outer
steps, unchanged sources, and maximum energy discrepancy 8.27e-9 J
(`work/r25-implicit-capture500ms-v3`). Its half-step verification is running.
The comparison checker now also checks physical topology and independent heat
and numerical projection ledgers. Negative tests demonstrate that a matching
trajectory with mismatched ledgers or isolation/mode state cannot pass. The old
20 ms refinement and cross-solver comparisons still pass the stronger checker
(`work/r25-implicit-initial20ms-comparison-v3`).

The independent explicit 0.5 s run agrees with the repaired candidate under the
stronger gate: maximum rate difference 4.88e-9, ledger difference 2.75e-8 J and
capture time difference 5.48e-10 s. The reference is faster here (298.86 s versus
892.41 s); implicit integration is not automatically a speed win in this soft
four-cell case. Evidence: `work/r25-implicit-capture500ms-comparison-v3`.

The sixteen-cell continuation also exhausted its declared 1800 s budget just
past 0.97 s. A further source-bound 300 s continuation is budgeted to reach 1 s,
using the observed final step cost. Both incomplete reports remain retained.
The original spatial gate is unchanged and has not been declared passed.

The repaired four-cell 0.5 s implicit half-step comparison also passes: maximum
rate difference 3.73e-10, ledger difference 4.00e-9 J and matching capture timing
(`work/r25-implicit-capture500ms-comparison-v3/refinement.json`). The next
sixteen-cell implicit run has a declared 3600 s budget to independently assess
the divergent finer-mesh trajectory. This is not a request to relax its gate.

The older three-second two-cell run remains at payout speed 0.0337 m/s near
98.87 N, not quiet hold. Extending it under current code is correctly rejected
because its source manifest differs. Instead a current source-matched four-cell
one-second result is being continued to four seconds, with a declared 1200 s
budget. This checks settling without modifying controller gains or thresholds.

The sixteen-cell source-bound chain completes one second after the final
122.06 s continuation. Its eight-to-sixteen-cell gate **fails**: position
29.34 mm, material rate 3.382 m/s, shared-coordinate difference 0.1282, shared
rate difference 3.631, and capture-time difference 10.85 ms. Elastic tension
alone differs by 1.23 N and passes its bound. Evidence:
`work/r25-viscosity6-mesh8-16-comparison-v1/summary.json`.

This is worse than the previous four/eight comparison and requires diagnosis,
not extrapolation or a claim of spatial convergence. A branch from the retained
0.471 s state to exactly 0.5 s supplies a matched endpoint for the sixteen-cell
cross-solver investigation. The independent implicit run is pending.
