# N09 — distributed moving-material cable (in progress)

N08 assessment is committed as `19eb7f6`. N09 is not complete. The retained
stiff-stop force failure and historical nodal-velocity failure are not waived.

## First bounded investigation: moving-state baseline

Question: can the existing common-state variational runtime transport a curved
or straight cable in both directions with converged endpoint/material outputs,
without a solver or state-layout replacement? Test 1/4/8/16/32 cells as relevant,
EA 250 kN, density 0.015 kg/m, 8 m initially deployed, a 0.5 m/s initial material
rate, and 0.2 s initial investigations. The launcher/receiver are absent here.
Carrier and person are explicitly fixed; the spool and cable are free. Circuit
is isolated, clutch/brake open. No hidden supporting fixture is credited as
wearable performance. These are component tests, not another useful mission.

Use the existing physical RHS, mass/transport/rotor graph and source-bound
configuration. Common-time position, speed, material length/rate and endpoint
loads retain N-output-v1 gates; also inspect internal shape and velocities.
Energy has a 1e-6 J + 1e-5 physical-energy-scale budget, never a battery-energy
relative budget. Record accepted-step and midpoint extrema, incomplete states,
runtime and source hashes. A 600 s case / 1800 s investigation ceiling triggers
a method review, not a pass or a human-only blocker.

Next: finite guide/contact and actual compliant termination cases, independent
fixed-material limits, mesh/time/event comparisons, reversal/capacity and
restart checks, then the distributed cable in the continuous mission. Bending,
torsion and self-contact must each have an explicit route-based inclusion or
exclusion and sensitivity rationale. A guide fixture is not a real fairlead
rating, and numerical conservation alone does not establish transport accuracy.

## N09.1 — initial transport/contact diagnostic (not full N09)

The 8- and 16-cell undamped curved payout cases complete 0.2 s with energy
errors about 1.3e-9 J and 1.0e-9 J. Spatial comparison fails: endpoint speed
changes by 0.01829 m/s and force history by 51.15 N. The 16-cell tighter-time
case passes endpoint/material comparisons: force-history difference 0.002392 N,
position 2.1e-7 m, speed 1.13e-6 m/s. Interior mesh-velocity differences remain
0.0402 m/s even in that temporal comparison; these are not a cable-node pass.
The 32-cell run exhausted its 600 s case budget after 22,975 accepted steps,
reaching only 0.0277883 s of the requested 0.2 s;
it is incomplete and cannot be compared as a full passing case. There is
no rationale for more tolerance-only work on the diagnosed spatial discrepancy.

The first slack-retrieval fixture transports a still-slack line and passes its
conservation check. It does **not** cross into tension, because both the tip
and spool initially retrieve at the same rate. A separate pickup fixture must
hold the initial tip stationary while the spool retrieves; relabelling this
case as re-tension would be wrong.

The stationary spherical-guide port has conservative normal penalty energy
and regularized Coulomb sliding friction based on **material** velocity. The
world owns its reaction. Tests cover the full spatial/material energy gradient,
reaction balance, rotating/translating the problem, passivity, reverse sliding,
zero contact and rejected singular geometry. No moving guide is yet modelled.

The 4-cell dynamic guide probe starts with deliberate penetration/stored contact
energy and releases it. Its 20 m/s internal peak is not an operational guide
result: it is an impulsive numerical stress fixture, not an equilibrated route.
The analytic circular-guide limit is more informative for discretization:
on a 90-degree arc, force error falls from 7.91 N at 16 cells to 1.98 N at 32
and 0.495 N at 64. Increasing integration quadrature alone cannot repair polygon
geometry. Energy and friction-heat approximation errors are reported separately
and must not be confused with the dynamic conservation gate. This local arc is
only about 0.41 m long; using the same resolution uniformly over 16 m would be
an impractical default. Local refinement or an explicit guided-span treatment
is required where this route is actually used.

The initial focused regression has 27 passing tests, no skips, unchanged
sources, 31.66 s. It includes the independent fixed-material acceleration limit,
the analytic straight-through effective inertia and the uncompiled RHS oracle.
It does not qualify the failing dynamic mesh comparisons.
The final N09.1 diagnostic regression adds two analytic-contact tests: 29 pass,
no skips, unchanged sources, 32.55 s (`work/n09-initial-regression-v3`).

The unexpectedly tiny accepted steps in the 32-cell Radau case also warrant a
bounded **Jacobian** experiment. Its finite-difference perturbation is scaled
to full positions and may span a slack/taut branch near zero strain. Compare
smaller derivative perturbations at unchanged time tolerance and physics; this
is a method test, not justification to alter physical damping or acceptance.

### Constitutive and method decisions still to test

Keep zero-viscosity counterexamples. Test the already-declared N08 viscosity
coordinates as **different physical hypotheses**, not artificial numerical
damping. Do not fit damping to make a failed numerical gate pass. Public rope
experiments establish dependence on load history and nonlinear behaviour, but
cannot identify the coefficients of our unknown rope: see
[Weller et al., 2014](https://www.sciencedirect.com/science/article/pii/S0029801814000912)
and [Zeng et al., 2025](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0318190).
These sources justify investigating constitutive uncertainty, not selecting a
measured 5 mm rope or treating a Kelvin law as a complete textile-rope model.

The need to distinguish short highly curved contact spans from long free spans
is consistent with [Escalona and Mohammadi, 2022](https://d-nb.info/1263970583/34).
Their modal/no-slip formulation is not silently substituted for our slack/slip
problem. Next bounded decisions: test viscosity sensitivity, choose a local
spatial treatment with unchanged uniform-mesh limits, and qualify actual
compliant boundary transients before feeding loads into component selection.
