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

## N09.2 — bounded numerical/constitutive checkpoint

The smaller finite-difference Jacobian scale is **not a successful fix** for
the undamped case: both 16- and 32-cell 40 ms requests hit their 180 s review
ceilings. Receipts are in `work/n09-jacobian-probe-v3`; no further blind sweep
of derivative scales is justified.

At the separately declared viscosity 20 N s, 8/16/32-cell curved runs complete.
The 8/16 comparison still fails, while 16/32 passes endpoint/material gates
(0.002085 m/s endpoint speed, 0.4866 N force-history difference). This is not
two successive passing mesh comparisons. The 64-cell run hits its 300 s budget
and remains incomplete. Damping has not been selected or measured. A passing
damped case must never qualify an undamped case.

The new `slack_pickup` fixture starts with a stationary tip and retrieving
spool. It reaches nonzero tension, unlike the old slack-translation fixture.
Its 8/16-cell comparison fails velocity (0.007294 m/s) and force history
(2.934 N), despite close peak forces. It therefore remains unqualified.

One avoidable runtime cost was isolated: fixing only the bodies still caused
a second large dense mass factorization. The exact constraint-space projection
uses the existing tridiagonal/Schur mass solve. Against the independent dense
KKT system, acceleration differences are below 3e-15 in the benchmark. At 64
cells, the projection operation alone is 15.35 times faster (not a whole-run
speedup claim); 8 cells are slower, so the integration uses it from 16 cells
and only when cable-node coordinates are not locked. General node guides retain
the original method. The physical force laws, state, tolerances and mass matrix
are unchanged. Full source-frozen runs and regression are active.

The source manifest now includes this optimization. Prior N04–N07 restarts
remain bound to their committed source state and must not be loaded by disabling
source checks. A later integrated seal must generate current-source traces.

An affine material-partition contract has also been tested independently:
`zeta_i = a_i + b_i L`. It can keep short outlet elements fixed in reference
length while the long free span grows. Its material-velocity correction is
`(1-b(s))*Ldot*x_zeta`; reusing `1-i/N` would be wrong. This contract is **not
yet integrated into the owned mechanics**, so it does not complete local
refinement, contact or N09.

### Completed results after profiling

The original viscosity force/heat formula now also has a local compiled form,
checked against the retained Python implementation in seeded rotating,
transporting, loading and clipped-unloading states. This changes neither the
constitutive law nor its coefficients. A still-air drag kernel is independently
tested but is not yet selected by the runtime.

Both 64-cell damped curved cases now finish inside 300 s, at 283.67 s and
259.95 s for the two Jacobian scales. The same-source 16/32 and 32/64 endpoint/
material comparisons pass. Finest differences are 0.0001034 m position,
0.0005239 m/s velocity and 0.1063 N force history. The 32-cell tighter-time run
also passes; endpoint force difference is 2.22e-8 N. This is not a temporal
qualification of the 64-cell reference or a passed historical nodal gate.

The final source-frozen checkpoint regression has **60 passing tests**, no
skips, 61.41 s (`work/n09-checkpoint-regression-v5`). Earlier failures and
incomplete cases remain. The force/energy port limits, local-mesh contract and
source-bound restart checks must not be mistaken for a full mission qualification.

[Actual saved cable shapes and force comparison](../work/n09-curved-figure-v5/curved-cable.png)
were visually checked. They reveal a key validity limit: endpoint tension
dies away within roughly 15 ms. Most of this 0.2 s fixture is then unloaded
motion, not sustained curved motion under a 120 kg load. Therefore extending
this same case for seconds is not the next useful qualification step. The
actual loaded assembly, pickup, guide and reverse/capacity cases remain needed.

### First loaded assembly stress test

`work/n09-assembly-stop8-v2` uses the actual provisional 165.854 kg assembly,
finite receiver, two harness straps and free cable nodes in all three axes.
Carrier/person transverse/attitude guides remain. The initial disturbance is
a 0.5 m/s downward body velocity while the drum is already held; it is **not**
a simulated brake-engagement sequence. Over 0.5 s, peak receiver force is
2441.54 N and each strap peaks near 1024.85 N. Sampled maximum downward motion
is 0.05206 m. The body subsequently rebounds and still moves at -0.18288 m/s
at the end: this is not a settled hold.

Energy error is 5.83e-10 J, including accepted-step/midpoint audits. The gate
uses initial elastic/kinetic storage and gravitational-work change, not the
absolute gravitational datum or battery storage. The earlier 0.1 s V1 receipt
used an unnecessarily datum-dependent scale; it is retained as a diagnostic,
not the checkpoint energy contract. A translation-invariance test checks the
corrected scale. Spatial/time qualification of these loads is still pending.

Next internal work: sustained loaded sway/stop and true pickup/reversal/capacity
with common-state restarts; local guide integration and route-based bending/
torsion/self-contact checks; then distributed mission verification. N09 remains
open, and no numerical or unknown-material issue here is a human-only blocker.

## N09.3 — loaded assembly numerical investigation (active)

The first 16-element stop/disturbance run (`n09-assembly-stop16-v2`) reached
only 0.18 s of 0.5 s before its 600 s review budget. Its conservation check
passes, but it is incomplete. The high cost occurs while every saved element
is stretched (minimum stretch 1.00647 initially, 1.00899 at 0.09 s), not during
a demonstrated slack/re-tension sequence.

Observation was separated from integration boundaries: `n05_stiff_interval`
can emit dense physical states at requested times without restarting the
solver. No sample is extrapolated past a terminal event. The default solver,
interval settings and old callers remain unchanged. The isolated N09 stress
case can use 50 ms integration intervals while retaining its 10 ms output
clock; this does not change a sampled active controller because this fixture
has none. Thirteen initial tests pass, including identical sampled/unsampled
solutions and a terminal-event sampling check. An 8-element 0.5 s run completes
in 111.10 s. The 16-element run still hits the per-interval budget at 0.10 s;
fewer restarts alone are not the solution.

An independent null-space projection at the saved 0.10 s loaded state differs
from the optimized constrained RHS by at most 4.53e-13. Jacobian relative norm
differences are 1.13e-15 for the alternative projection and 4.21e-9 for changing
the derivative scale from 1e-6 to 1e-8. These are single-state diagnostics, not
trajectory qualification. Reproduce with:

```
python -m scripts.n09_loaded_jacobian_diagnostic work/n09-assembly-stop16-v2/summary.json --index 10
```

A bounded **BDF versus Radau** comparison now uses the exact same physical RHS,
events, independent heat quadrature and acceptance gates. No physical damping,
support, stiffness or load was altered. BDF completes the 16-element, 0.5 s case
in 134.91 s: peak receiver 2441.536 N, peak strap 1024.855 N each, peak person
speed 0.535044 m/s. Maximum energy error is 2.69e-7 J against 9.62e-4 J.
This successful integration is not yet a mesh/time qualification. A 19-test
source-frozen focused regression passes; 32-element and tighter-time runs are
being evaluated. Historical Radau failures remain retained.

`n09_assembly_compare` enforces complete same-physics/source cases, a full
common output clock, body/hook motion, material length/rate, current, receiver
and strap force histories/peaks, events and sampled energy. It rejects stale,
incomplete and mismatched inputs. It deliberately makes no internal cable-field
or free-suspension qualification claim.

### Retained follow-up outcomes

The same-source 8/16 BDF comparison passes: maximum receiver force-history
difference 0.001122 N, hook velocity difference 8.26e-6 m/s, person velocity
difference 5.33e-9 m/s (`work/n09-assembly-space8-16-v4`). These are decision
outputs, not the historical internal cable-node gate.

The 32-element BDF run reaches only 0.30 s before its interval budget. The
16-element tighter BDF attempts stop at 0 s (50 ms intervals, both derivative
scales) and 0.02 s (10 ms intervals). The tighter 8-element case reaches 0.10 s.
All are incomplete and excluded from a full-duration comparison. The smaller
derivative scale also fails to complete the 16-element Radau case (0.25 s).
An overlap diagnostic up to that point gives a Radau/BDF receiver difference
of 2.50e-5 N, but is not credited as a completed cross-solver gate.

A profiled 8-element, tight-BDF initial 50 ms interval uses 38,953 RHS calls,
143 Jacobians and 1,539 steps. Of 47.16 profiled seconds, 30.50 are in the ODE
solve and 16.55 in independent heat quadrature. This is operation attribution,
not an unprofiled runtime benchmark. No heat budget was weakened.

The guarded held-drum analytical mechanical tangent passes four local tests,
including constant constrained mass and comparison with the existing RHS.
Its explicitly labelled process-local trial nevertheless stops at 0.10 s of
0.20 s at tighter tolerance. It is **not promoted into the main runtime**.
The most recent focused checkpoint is 28 passing tests, no skips, 57.00 s;
it does not cover the subsequently edited independent-reference prototype.

The 8-element loaded-sway case completes 1 s in 400.84 s, with 2.92e-9 J energy
error, peak receiver 1628.155 N and peak person speed 0.00017953 m/s. Its initial
10 mm cable curvature is a disturbance about the supported loaded equilibrium;
the carrier/person attitude/transverse guides are still present. Refinement,
brake-release cases and the independent straight-case reference are active.
No complete loaded-case qualification, full-N09 seal or free-body stability
claim follows from these results.
