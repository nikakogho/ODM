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

## Midpoint update and equilibrium investigation

The experimental step now exposes `theta` in `[0.5, 1]` with the old value 1
unchanged by default. The displacement velocity is
`delta_x / dt = (1-theta)*v_old + theta*v_new`. Its numerical kinetic loss is
`(theta-0.5)*sum(m*delta_v^2)`. At 0.5 it vanishes by the discrete work identity,
not by deleting an energy residual. Conservative quadrature error is still
reported separately. Nonzero initial velocity on a fixed node is rejected.

Independent spring recurrences pass for both endpoints of the theta range.
Five new unit tests cover momentum/work, exact contact restarts, input ownership,
and invalid theta, timestep and moving-pin states. Full regression passes
**1,080 tests**, exact IDs and unchanged hashed inputs, 335.8 s in
`r13-midpoint-full`. The experiments remain disabled in the accepted runtime.

Four original six-turn midpoint transients complete, without numerical kinetic
loss. Two finer 32-element-per-turn runs restart exactly; at about 0.125 us the
net quadrature/energy error is 0.65 microjoule, with discrete energy-identity
error about 4.5 picojoules. This does not prove speed or spatial convergence.
Evidence: `r13-midpoint-capstan`, `r13-midpoint-refinement`,
`r13-midpoint-analytical-reference`, `r13-theta-backward-reference`.

The original transient is not initially in equilibrium. A separate fixed-end,
equal-authored-preload fixture was therefore minimized and Newton-polished.
The initial optimizer hits its iteration limit; that failure is retained.
Polishing reduces the free force residual below 4e-9 N. Normal compliance
reduces the relaxed end tension to roughly 13 N; the authored initial 40 N
preload must not be reported as the final tension. This is not the 1000/40 N
holding case. Evidence: `r13-capstan-equilibrium-probe`,
`r13-capstan-equilibrium-polished`.

An important fixture defect was then found: the old 32/64 meshes also moved
their lead endpoints by about 5 mm, because lead directions used the first
polygon chord. Their response difference is confounded, not a pure spatial
error. `r13-capstan-common-endpoints` uses one analytic helix tangent and exactly
identical endpoint coordinates. Its free force residual is below 4e-9 N.
Reference lengths are still authored per mesh for initial preload; a full
continuum/material-domain equivalence audit remains needed.

Six 10 ms smooth radial-pulse runs on the corrected fixture all restart exactly
(`r13-smooth-common-endpoints`). Post-compilation runtime is about 1--4 s.
However, even at 0.25 ms steps the 32/64 meshes give peak displacement about
39/88 micrometres and friction loss about 33/132 microjoules. This is an explicit
failed spatial/model-equivalence gate. Correcting the endpoint defect does
not solve all discrepancies. No slow-bandwidth qualification, moving capstan,
drivetrain or supported-body acceptance is inferred from these runs.

## Refine the complete free span, not just the wrap

The small-load midpoint and backward-velocity runs agree with each other but
retain a large 32/64 mesh difference. A separate frozen linear tangent-system
calculation reproduces the dominant difference and locates the largest motion
at node 1, the free-lead/wrap transition. This rules out blaming only the
nonlinear Newton iteration. The 100 mm free lead had remained one straight
element while the wrap alone was refined: it could not develop transverse sag.

The corrected study subdivides both free leads at the wrap's element scale,
without duplicating mass. All ten 1 N / 100 N pulse cases complete and restart
exactly. At 0.25 ms steps, peak displacement differs across the 32/64 meshes by
about 0.55% (1 N) and 0.18% (100 N). In the 100 N case frictional loss differs
by about 0.40%; tiny 1 N friction losses do not yet show comparable relative
convergence. The original confounded cases remain in the repository.

Evidence: `r13-smooth-small-midpoint`, `r13-smooth-small-backward`,
`r13-linear-contact-response`, `r13-capstan-refined-leads`,
`r13-smooth-refined-leads`, `r13-smooth-refined-leads-large`.
The latter contains `refinement.png`, visually checked against its saved traces.
Additional regularization sweeps are retained in
`r13-refined-leads-epsilon-fine` and `r13-refined-leads-epsilon-coarse`; their
completion alone is not a universal contact-law convergence claim.

An independent, 201-odd-mode continuum string solution checks the free-span
limit over three meshes and three timesteps. The larger initial load has
non-negligible nonlinear axial stiffening, absent from the linear oracle;
those differences are retained, not called solver errors. At one-tenth load,
the fine trace differs by 0.28% and decreases with both refinements. The force
residual target is now an explicit validated argument; the tighter study uses
1e-7 N, while the existing default remains 1e-5 N.
Evidence: `r13-transverse-string-reference`, `r13-transverse-string-tight`,
`r13-transverse-string-small`, `r13-implicit-tolerance-focused` (six tests).

Full regression now passes **1,081 tests** with exact IDs and unchanged inputs,
329.7 s (`r13-refined-leads-full`). These are still fixed-cylinder prerequisites,
not R13 completion. Moving rotor work is separately documented in
[the rotating reference](r13-rotating-contact-reference.md).
