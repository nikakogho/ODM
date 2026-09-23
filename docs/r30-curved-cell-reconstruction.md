# R30: local curved-cell reconstruction checkpoint

## What changed

Added an opt-in, standalone inverse reconstruction. For an existing averaged
cell gradient, it finds the center traction p such that the cell average of
the taut elastic gradient agrees with the input:

```
traction(s) = p - rho*gravity*s,  -h/2 <= s <= h/2
gradient(s) = traction(s)/|traction(s)| + traction(s)/EA
average(gradient(s)) = supplied cell gradient
```

This uses the same material law as the independent curved equilibrium oracle.
It does **not** normalize or change the input gradient, hence does not alter
the cell's geometric displacement. It can recover positive traction even
when the norm of that average is below one because of curvature.

The nonlinear solve uses the analytic averaged compliance as its Jacobian.
Acceptance separately checks geometric residual <=1e-10, 32/64-point
quadrature disagreement <=1e-10, positive tension everywhere (>1e-8 N), and
successful solver termination. Invalid inputs and exhausted budgets refuse.
The returned inverse compliance is checked against centered perturbations
in all three gradient directions. No sideways coordinates are suppressed.

## Evidence

`work/r30-curved-reconstruction-campaign-v1` contains 440 successful local
reconstructions, frozen source hashes, complete fixture inputs and individual
errors. It includes the two prior oblique/strongly curved references at
8/16/32/64 cells and 100 seeded random orientations/material combinations
(two cells each). Seed 3004; random cases deliberately avoid tension crossings.

- Maximum face-traction error: 7.94e-7 N.
- Maximum averaged-gradient residual: 9.04e-13.
- Maximum quadrature disagreement: 6.48e-16.
- Maximum nonlinear evaluations: 18; campaign wall time approximately 2.47 s.

These are observed sampled results, not bounds for every input. The campaign
uses 32-point forward integration and the inverse uses 32 points with a
64-point check; exact vertical/zero-gravity and independent derivative tests
also matter because matching quadrature alone is not an independent proof.

`work/r30-curved-reconstruction-tests-v2` records 28 focused tests passing:
local reconstruction, equilibrium oracle, vertical coupled adapter, vertical
initializer and vertical flux candidate. The earlier four-test receipt is
retained. This does not replace the older full-regression receipt.

## Limits and next checkpoint

The assumed within-cell profile is **hydrostatic**. A transient cell need not
have that profile. A successful inverse solve does not distinguish all real
slack configurations, resolve arbitrary curvature, establish a physical
energy law for cell averages, or qualify moving/paying-out cable dynamics.
Do not insert reconstructed traction into the old RHS without addressing
these differences.

Next: construct and audit the corresponding face flux/source treatment;
verify static curved references, momentum, geometric closure and independently
computed energy changes. Then test transverse Jacobian probes, moving cable,
mesh/time refinement and coupled implicit continuation. True slack/taut
transitions need their own treatment. No production backend changed here.
R30.g4 and R40 remain open, with computer-completable work remaining.
