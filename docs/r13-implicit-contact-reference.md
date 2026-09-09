# R13 banded implicit contact experiment

This is an experimental alternative, not the enabled supported-body runtime.
It uses the same explicit normal-contact potential as the independent contact
reference, with three-point average-vector-field force quadrature. The velocity
update is implicit. Coulomb friction is regularized below `1e-6 m/s`; this is a
numerical approximation that still needs an epsilon-refinement study.

The ledgers separate physical friction loss, numerical kinetic loss
`0.5 * sum(m * delta_v^2)`, and conservative-force quadrature error. Numerical
loss is never called motor, cable, brake or contact heat.

## What has been checked

- Initial direct Newton trials failed and are retained. Gradually tightening
  regularization within each solve (ending at the authored epsilon) resolves
  these initial cases; no intermediate relaxed law is accepted as the final step.
- Twelve finite-difference cases verify the analytical block-local derivatives
  of conservative and friction forces. Scalar force operations also agree with
  the independent reference. No relaxed floating-point math is enabled.
- An independent linear axial-mode recurrence agrees to about `4.5e-16 m`
  and `6.1e-13 m/s`. Its energy ledger closes within `7e-16 J`, physical friction
  heat is zero, pinned motion is zero, and split-run restarts are exact.
- Four six-turn transients now finish for 32/64 elements per turn and roughly
  1/0.5 microsecond steps. Runtime is about 9--32 s per 0.1 ms, excluding JIT
  compilation in the latest small-operation run.

## What has not passed

The capstan transients show about `0.027--0.029 J` of numerical kinetic loss,
against roughly `0.049--0.052 J` of physical friction loss. That is substantial
numerical damping, not an accurate reproduction of the fast rope transient.
Final speeds remain timestep-sensitive. Force residuals meet the prototype's
`1e-5 N` target, but that alone is not physical convergence. Conservative-force
quadrature error reaches about `2.7e-5 J` in these runs and needs refinement.

Thus this method is not promoted as a universal stiff-physics solution. Any
future bandwidth-limited use must demonstrate convergence of the actual body,
drive, peak-load and thermal observables against resolved references. It has
not yet joined a moving capstan, storage, powered drivetrain or supported body.

Evidence: `r13-implicit-penalty-probe`, `r13-implicit-penalty-continuation`,
`r13-implicit-penalty-analytic`, `r13-implicit-penalty-banded`,
`r13-implicit-penalty-small-ops`, `r13-penalty-jacobian-checks`,
`r13-penalty-jacobian-small-ops`, `r13-penalty-jacobian-scalar-force`,
`r13-implicit-analytical-reference`.

The first analytical timing included a derivative JIT compile. Later runs warm
the derivative functions before starting the timer. An earlier fine run was
stopped by its 45-second case budget; it is not counted as complete.

## Moving-contact prerequisites

The frozen carrier/relative-rotor port check covers 100 randomized cases with
one shared mass matrix, including rotor offset and cross-inertia terms. Power,
action/reaction and world momentum identities pass. Twenty frozen friction
impulse cases pass the owned solver's convergence, passivity, work and momentum
gates. The independent Clarabel comparison retains four `AlmostSolved` statuses;
these are not strict oracle successes. Neither test evolves moving geometry.
The current virtual centerline contact radius must not be confused with a
validated thick-rope surface/pitch-radius model.

Evidence: `r13-moving-contact-port-checks`, `r13-moving-friction-owned-solver`.
The full source-bound regression passes 1,075 tests in `r13-warm-contact-full`.
`r13-implicit-penalty-small-ops/solver-comparison.png` shows the unresolved
speed disagreement and separates physical friction from numerical loss.
