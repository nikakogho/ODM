# R30: independent curved-cable equilibrium reference

## Purpose and equations

The strict vertical backend cannot accept the transverse perturbations needed
by a full-state implicit solver. Before extending it, we need independently
specified nonvertical equilibria. This checkpoint adds those references; it
does not add a corrected 3D dynamics backend.

For material coordinate s, mass per reference length rho, constant gravity b,
and prescribed end traction p0, static balance and the existing elastic law give:

```
p(s) = p0 - rho*b*s
dx/ds = p(s)/|p(s)| + p(s)/EA
```

The helper checks the minimum tension over the entire interval analytically,
refusing a zero-tension crossing. Gauss-Legendre integration returns actual
cell-average gradients and endpoint geometry. This is a prescribed-traction
oracle, not a boundary-value solve for arbitrary prescribed anchor positions.
It has no reel, human, harness, contact, bending stiffness or slack dynamics.

## Findings

`work/r30-curved-cable-oracle-v1` preserves eight source-frozen diagnostics
against the **unmodified scalar ALE** operator, at 8/16/32/64 cells:

- Assumed stiff oblique cable (EA 2.5 MN, rho 0.015 kg/m, 1 m,
  initial traction [600,800,0] N): closure is zero, but maximum cable-cell
  acceleration stays about 4.905 m/s2. This reproduces the half-cell boundary
  defect outside vertical alignment. These are cable-cell, not person,
  accelerations. Gradient-rate residual is about 0.570/s.
- Deliberately strongly curved soft reference (EA 10 kN, rho 0.2 kg/m,
  3 m, initial traction [1,-2,1] N): continuum tension is everywhere at least
  sqrt(2) N, yet some cell-average gradients have norm below one even at
  64 cells. Applying the local tension-only law to those averages incorrectly
  calls those cells slack. At 8 cells the minimum apparent strain is -0.01055.
  This is an averaging/representation limitation, not physical slack.

The soft reference is a numerical stress test, not a purchased-rope estimate.
No endpoint supports are applied to the original evaluator; only cable field
and traction diagnostics are compared, not whole-system hold acceptance.
The report is a diagnostic, not a pass certificate for the existing operator.

## Verification and next work

Tests cover exact vertical and zero-gravity limits, cellwise/global force
balance, rotation covariance, quadrature and mesh endpoint agreement,
invalid inputs, tension zero crossings, and the apparent-slack averaging case.
`work/r30-curved-oracle-tests-v2` records 23 focused tests passing, including
the existing vertical candidate, coupled adapter and initializer tests.

The next reconstruction must preserve geometric closure, distinguish true
slack from unresolved curvature, use reciprocal endpoint forces, and pass
independent momentum/energy and transverse-Jacobian checks. Do not normalize
cell averages or suppress transverse states to manufacture a pass. After
those checks come temporal/spatial refinement, actual coupled continuation,
events and controller handoff. R30.g4 and R40 remain open; this is computer work.
