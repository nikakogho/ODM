# Spatial material-velocity flux candidate

The prior R09 code already contains a conservative 1D material flux. Rather than
discard that work, `spatial_material_flux.py` extends its material-gradient and
momentum variables to three dimensions. Its scalar axial limit recovers the
existing R09 face flux over 50 seeded cases.

The candidate carries vector material gradient and material velocity on an ALE
material domain, with tension-only radial elasticity and Rusanov face fluxes.
It exposes mass, momentum and energy influx and a **numerical energy defect**.
The latter is not physical damping or heat. Explicit incoming/outgoing data are
required; there is no implicit physical outlet rule in this component.

Six focused tests now pass inside the 282-test experimental regression:
scalar recovery, growing-domain geometric conservation, slack transverse
translation/refinement without growing amplitude, rotational covariance and
50 seeded mixed slack/taut periodic momentum/energy tests, plus vectorized/scalar
complete-step and ledger parity over 20 seeded cases. An initial exact
floating-point comparison of periodic domain lengths rejected a translated
domain at roundoff; it now uses a 64-epsilon coordinate-scale bound. No physical
or convergence acceptance limit was relaxed.

This first-order explicit candidate is **not adopted** as the full rope solver.
It lacks the moving outlet/rotor reaction closure, geometric reconstruction and
contact/body join of the current variational branch. Its numerical diffusion,
stiff-wave performance, boundary work and spatial convergence must be tested
before that comparison. It is a concrete alternative motivated by the retained
slack-transport instability, not an energy-correction patch to the old results.

## Stiff periodic wave check

`work/r12-spatial-flux-waves-v1/summary.json` retains EA2.5 MN, density
0.015 kg/m, 2 m periodic-span axial and small-amplitude transverse waves.
All eight declared checks pass. Axial gradient error falls from 16.6% at
16 cells to 2.29% at 128 cells; transverse error falls from 78.2% at 32
cells to 9.20% at 512 cells. Coarse transverse motion is heavily numerically
diffused, not physically damped. Momentum and explicit energy-ledger checks
pass. These are quarter-period microsecond-scale cases, not a full-duty runtime
benchmark. Sparse implicit integration is being evaluated separately; it
cannot remove spatial diffusion or supply the missing outlet/body closure.

## Sparse implicit candidate and retained failures

The first stiff implicit benchmark exceeded 20,000 RHS evaluations. Replacing
the numerical Jacobian with an independently checked exact Jacobian still
failed. Evaluating differences of large common stresses was the next identified
numerical issue: the repaired implementation evaluates material-gradient
increments and stress differences algebraically, without subtracting the
large common tensile preload. It does not change material stiffness, diffusion,
tolerances or the work budget. A further report-serialization failure is also
retained in the v3 failure directory.

The v4 campaign now passes all five checks at 32/128/512 cells, with tolerances
1e-8 and 1e-10. At 512 cells it uses 504 RHS calls and 69 accepted intervals
in 0.57 s wall time at the tighter tolerance. Normalized tolerance differences
are at most 2.08e-8. The spatial transverse error is still 9.23%: implicit time
integration does not cure spatial diffusion. All recorded energy increments
are nonpositive and momentum residuals are below 6e-21 kg m/s in these cases.
This remains a periodic quarter-wave check, not a full lifecycle speed claim.

See also [moving material-cut port](r12-moving-material-boundary-port.md): it
documents the exact mass, momentum and energy boundary rates needed for the
next storage/body join, without inventing its constitutive boundary condition.
