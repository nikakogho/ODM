# R13.02 — robust stick/slip stepping

Complete for the declared fixed-carrier numerical benchmark. This is not a
spatial/temporal accuracy seal or a complete physical-system qualification.

## Correction

The retained R13.01 failure was at the Coulomb projection boundary. The
generalized Jacobian now selects the exterior limiting derivative within
roundoff of that boundary. The physical residual and dry-friction law are
unchanged. No friction smoothing, material damping, or relaxed root tolerance
was introduced. Rejected warm attempts remain recorded; a cold retry shares
the same total evaluation and deadline budgets.

The exact previously failing step now passes with both initial guesses. The
permanent regression verifies input ownership, root and energy certificates,
and agreement of velocities and rotor spin. An additional stress test checks
90 cases around positive/negative capacity boundaries against the scalar
endpoint law.

## Full pulse and restart campaign

Evidence: `simulation/results/r1302-boundary-pulses/summary.json`.
Mesh counts are elements per turn, not total nodes. All four 10 ms, six-turn
benchmark pulses complete and replay exactly; every accepted root is below
1e-9 m/s and maximum absolute energy defect is below 4e-14 J.

| Elements/turn | Timestep (microseconds) | Forward seconds | Including replay seconds | Rejected warm attempts |
|---|---|---|---|---|
| 64 | 5 | 199.219 | 298.796 | 0 |
| 64 | 2.5 | 257.586 | 408.796 | 0 |
| 128 | 5 | 666.369 | 1111.462 | 9 |
| 128 | 2.5 | 988.597 | 1824.617 | 19 |

These are observed runtimes under concurrent host load, not isolated scaling
measurements or forecasts for a useful-duration full system.

`r1302-checkpoint-focused/tests.json`: 23 tests passed, no failures/errors/skips,
and source files unchanged. The retained `r1301-r1304-full` campaign passed
1217 tests with unchanged sources on the reference-enabling branch using this
same solver; this is not a claim that its whole-source manifest equals the
current main checkout.

## Next gate remains open

R13.03 must establish numerical accuracy separately. A subsequent local-field
check on the newly prepared 128/256 fixture finds a 3.93% final velocity change
between 5 and 2.5 microseconds, failing the declared 1% criterion despite
passing aggregate temporal curves. Finer timestep campaigns are required.
R13.04 has bounded independent references but cannot be sealed ahead of R13.03.
