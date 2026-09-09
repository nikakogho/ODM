# R13 independent conservative-contact reference (experimental)

The compiled-engine route has not qualified its multi-turn contact/energy/runtime
combination. This alternative exposes its constitutive law instead of using an
engine's soft-constraint impedance as an undocumented normal material law.

## Model boundary

- Full fixed material masses and finite-EA, tension-only springs.
- Contact between each straight rope segment and an infinite fixed cylinder.
  The closest point is solved on the segment, including its endpoints; the
  radial force is distributed with its actual barycentric weights.
- Explicit normal potential `0.5 * k_line * reference_length * penetration^2`.
  The candidate `k_line=1e9 N/m^2` is provisional, not measured rope compliance.
- Two-component tangential Coulomb impulse disks. Coupled impulses minimize
  kinetic energy at fixed positions/normals; the loss is recorded separately.
- No self-contact, cylinder-end collision, bending, moving cylinder, drive,
  storage, body or electrical integration yet. None of these omissions is
  silently covered by the stationary-cylinder tests.

## Verification and defects retained

Force gradients agree with the explicit elastic plus contact potential.
Slack carries no compression. Internal elastic forces balance momentum.
Single-contact sliding/stopping has an analytical check; randomized coupled
friction tests verify passivity, tangency, disk bounds and momentum transfer.

The first operator ordering was nonsymmetric and its energy residual scaled
approximately first order. It was stopped after three retained rows. The next
attempt exposed a stale transitive Numba disk cache: the runner had reused an
old imported implementation. Those results are explicitly rejected. This
experimental path now disables disk caches and tests the step directly against
the intended symmetric friction / conservative-Verlet / friction composition.
Existing compiled Hermite functions are in one source file; this specific
cross-file cache hazard is not evidence their previous results are wrong.

Fresh scalarized friction code is substantially faster, but the initial
100-iteration solve does not reach its residual target in the capstan case.
An exact tridiagonal all-stick candidate is therefore tried first and used
only when every Coulomb bound and the velocity residual pass. Otherwise a
projected coordinate solver handles the coupled disks. A repeated-roundoff
normal-impulse drift was caught by a test and fixed by projecting each candidate
back into its tangent plane, without widening that test's tolerance.

Six focused tests currently pass. The capstan campaign, spatial/temporal
convergence, stiffness sensitivity and useful-duration performance remain
separate gates. An exact restart alone does not qualify the physics.

The four symmetric, fresh-compilation transients finish with exact restarts.
Increasing the friction solve to 500 iterations reduces its worst residual
to roughly 0.6e-7--1.5e-7 m/s, but still misses the internal 1e-12 m/s target.
Final speed remains sensitive to timestep (about 3.0--3.5 m/s) and final
energy residuals are around 2e-6--4.5e-6 J. These are not converged holding
results. Fine six-turn simulation costs 28.4 s per 0.1 ms plus restart, so
useful-duration performance is still not established. Retained evidence:
`r13-penalty-capstan-stick-solver`. No friction tolerance was widened to pass it.

## Independent friction optimization check

An optional [Clarabel second-order-cone solve](https://clarabel.org/stable/python/getting_started_py/)
uses an independently assembled contact Jacobian and kinetic-energy quadratic.
The worst residual witness is retained at step 224 before the conservative
update. The cone solver reports `Solved`; its independently recomputed
projected velocity residual is 1.25e-9 m/s. The 500-iteration coordinate solve
differs by 6.11e-7 m/s and about 1.15e-15 J in objective. With 3,721 iterations
the original 1e-12 m/s iteration target is reached, agreeing with the cone
solution within 1.85e-9 m/s. The cone solver is not treated as exact truth:
one other frozen case reports `AlmostSolved`, retained as such.

This isolates convergence cost rather than an incorrect disk-friction
formulation. It does not close trajectory, contact-stiffness or runtime gates.
Oracle packages are isolated in `.venv-contact-dev`, with explicit pins in
`simulation/requirements-friction-oracle.txt`; no accepted environment changed.
Evidence: `r13-friction-cone-oracle`, `r13-friction-residual-witness`,
`r13-friction-witness-oracle`.

Full regression after this reference: **1,073 tests pass**, exact IDs and
unchanged source inputs, 324.8 s (`r13-contact-reference-full`).

Explicit warm-start force guesses now have eight focused tests, including
adversarial guesses and exact restart. They are carried as two explicit arrays,
not hidden solver history; guesses are projected onto current friction disks
and rejected if they add kinetic energy. The coarse capstan meets the original
velocity residual, but the fine case still reaches its 10,000-iteration cap.
Fine runtime is about 100 s per 0.1 ms. This is not a practical runtime seal.
Evidence: `r13-penalty-warm-tests`, `r13-penalty-capstan-warm`.

The separate [implicit experiment](r13-implicit-contact-reference.md) quantifies
its numerical losses instead of disguising them as physical damping.
