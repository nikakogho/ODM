# R30.g4.a.1: hydrostatic boundary residual explained

The nominal supported fresh input fails the new stationary audit in its cable
field, even though person acceleration is essentially zero. This is not an
unknown force on the person: it is a reproducible spatial boundary treatment.

For a vertical, stationary tensile cable parameterized by material position s,
the continuum stress is T(s) = T0 + rho*g*s. The diagnostic samples this
stress at cell centers, with h = L/N, and sets all material velocities to zero.
The current operator averages stresses at interior faces, but uses the first
and last **cell-center** stresses as endpoint tractions.

At either boundary cell the supported stress difference supplies only half
the gravity balance. The resulting cell acceleration is -g/2. Interior cells
balance to roundoff. At the same time the numerical strain flux produces
gradient derivatives +g/(2*c) and -g/(2*c) in the first/last cells, where
c = sqrt(EA/rho). Their opposite signs preserve overall cable closure;
therefore a passing closure check cannot establish stationary equilibrium.

With the reference assumptions EA = 2.5 MN, rho = 0.015 kg/m and L = 1 m:

- Boundary acceleration magnitude is 4.905 m/s2.
- Boundary gradient-derivative magnitude is approximately 0.00037994 per s.
- Endpoint traction errors are +rho*g*h/2 and -rho*g*h/2.
- Maximum acceleration does not vanish under refinement, while its integral
  over material length is L*g/N and halves when N doubles.

At 16 cells, each boundary cell contains only 0.0009375 kg of cable. The
half-cell traction discrepancy is about 0.0045984 N. These figures must not
be misrepresented as a 4.905 m/s2 acceleration of the 120 kg person.

## Evidence

`work/r30-hydrostatic-boundary-probe-v1` verifies ten cases: scalar and
directional fluxes at 4, 8, 16, 32 and 64 cells. Independent analytic boundary
acceleration, gradient-rate and traction formulas agree with the actual
operators. Maximum acceleration-oracle error is 8.50e-7 m/s2 and maximum
gradient-oracle error is 9.18e-11 per s. The uniform-stress zero-gravity control
has exactly zero cable acceleration and gradient derivative.

`work/r30-stationary-boundary-tests-v2` passes eight tests with unchanged
sources, including the five stationary-report tests. V1 is retained: it ran
the same formulas using the cable module's soft default material. V2 pins
the current reference's explicit assumed material properties. Both are
mathematical tests, not measured cable data. The diagnostic marks
`stationary_equilibrium_qualified` false despite successfully explaining the
residual. No physical solver code has been changed by this diagnosis.

## Consequence and next correction gate

Transient state/refinement/energy receipts remain valid within their scopes.
They do not become equilibrium receipts. Before R30.g4's bounded solver is
asked for an exact stationary start, investigate a gravity-balanced spatial
reconstruction and consistent endpoint tractions. Treat it as a new numerical
candidate: preserve coupled endpoint/housing reactions, mass and energy
accounting, and validate static, perturbed, nonvertical and eventful cases.
Do not merely subtract the observed acceleration, freeze cable cells, invent
a balancing material velocity or loosen the stationary targets to hide it.
This correction and its validation are computer work, not a human-only block.

The first [separate vertical reconstruction candidate](r30-vertical-gravity-flux-candidate.md)
now passes local static/perturbed checks. It is not adopted in the coupled
receiver/person model, and the original diagnosed residual remains there.
