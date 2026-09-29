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

## N09.4 — independent held-case reference and passive-ledger repair (active)

The held-drum disturbance has an independent 1D invariant: body attitudes and
transverse coordinates are fixed, the line starts straight, and its material
length is held. `n09_vertical_reference` constructs its consistent mass directly
from line elements, wound mass, carrier, hook and person. It uses the actual
3D strap lengths projected onto vertical motion, including their tension-only
branch. It does not call the variational acceleration/projection RHS to solve.
Shared initialization/parameters and shared output reporting are declared.

The first prototype was aborted without a result; its receipt is retained.
Using element strain increments relative to the initial geometry avoids
reconstructing small strain changes by subtracting large absolute positions.
The 16-element reference completes 0.5 s at tolerances 1e-10 and 1e-11, in
88.52 and 80.85 s including compilation/initialization/audits. Both have maximum
energy error 2.33e-10 J. Their force-history difference is 2.02e-9 N; peak-force
sampling difference is 0.000395 N. Three unit tests check independent vertical
accelerations against the 3D equations, the tangent and invalid settings.

At the committed V4 source state, the 3D BDF result passes against that tighter
independent reference (`work/n09-assembly-reference16-v4`): receiver-history
difference 2.50e-5 N, person-velocity difference 8.52e-9 m/s. Together with the
8/16 spatial check, this supplies a bounded held-case verification witness.
It does not cure every tight-tolerance/runtime failure or qualify payout, sway,
free-body motion, a brake-engagement sequence or all N09 regimes.

### Heat quadrature and runtime ownership

The first released-brake cases hit the old quadrature's locally divided
absolute budget: a roughly 1e-15 J estimated error was compared with a roughly
3e-19 J budget on a nanosecond leaf. The new positive-weight piecewise rule
retains one **global 1e-11 J absolute budget plus the existing relative budget**
over an accepted integration interval. It refines the largest estimated error
without imposing uniform error per unit time. An endpoint-aware Simpson
comparison detects a near-edge corner missed by two interior-only Gauss rules;
the regression retains that counterexample. These are estimates, not rigorous
quadrature bounds. Negative passive rates and exhausted budgets still fail.

Heat evaluation now reuses the exact electrical/environment/friction rate
expressions without solving for mechanical acceleration, which they do not
depend on. The actual motion RHS is unchanged. Tests check exact rate parity,
unchanged reaction state, identical motion with old/new ledger integration,
polynomials, corners, interval splitting and failure rejection. Eighteen
source-frozen focused tests pass (`work/n09-ledger-regression-v5`). The source
manifest now also records the quadrature and Jacobian helpers; earlier restarts
remain bound to their old sources, not silently migrated.

The revised quadrature exposes an independent-heat disagreement in the BDF
release runs. Those are retained failures. Radau with 10 ms intervals completes
the 8-element release over 0.5 s without weakening either heat or energy checks:
1.11e-7 J maximum energy error. The person falls 1.063 m and reaches 4.945 m/s
downwards. The saved 10 ms frames bracket crossing of the 0.15 m fault-descent
limit between 0.21 and 0.22 s; this is a sampled bracket, not a precise event
root. This is an **unsafe simulated outcome with both holding paths removed**.
Body/kit contact is not yet represented, so the late fall trace is not a human
impact prediction. Its mesh/time refinements are active.

The 8-element release time comparison now passes (`work/n09-release8-time-v5`):
person-velocity difference 6.33e-9 m/s, material-rate difference 5.14e-8 m/s,
receiver-history difference 5.32e-8 N. The 16-element Radau run rejects the
second interval. An exact-source same-state diagnosis finds a heat discrepancy
of 1.2441e-7 J at solver tolerance 1e-8, falling to 1.0257e-8 J at 1e-9.
The old code simultaneously tightened its consistency limit from 1e-7 to 1e-8
J, so both attempts were rejected. The 1e-10 attempt exhausts its time budget.

The adapter now retries a heat discrepancy from the **same original state**
with tighter integration, while retaining the original requested consistency
limit. For an outer 1e-8 request that limit stays 1e-7 J on every attempt; it
is never enlarged after seeing the result. The default permits one retry,
both attempts share the 120 s interval time budget, and accepted/rejected
attempts are recorded. Other failures are not retried or swallowed. No sample
callback runs on a rejected attempt. Twenty-four source-frozen focused tests
pass, including fixed-limit/same-state/exhaustion checks and the independent
reference tests (`work/n09-ledger-retry-regression-v6`). Full 16-element release
is being rerun with that policy; it is not yet qualified.

The ledger-rate optimization does not establish a full-run speedup: the V5
16-element sway trial still exhausts its case budget, reaching only 0.65 s in
642.59 s. Rebuilding numerical Jacobians remains dominant. Further exact port
and derivative optimizations are diagnostic candidates, not promoted results.

[Saved loaded outcomes](../work/n09-loaded-figure-v5/loaded-outcomes.png) were
visually checked. The graphic explicitly distinguishes the two starting
conditions and does not present them as a controlled A/B experiment.

## N09.5 — guarded port/Jacobian runtime integration (active)

The V6 16-element release run gets past the former heat rejection with the
fixed-gate retry policy, but reaches only 0.33 s in 634.12 s. It remains
incomplete. Separately, the explicitly labelled held-Jacobian diagnostic
completes the full 1 s, 16-element sway case in 536.01 s with 2.68e-9 J energy
error. That process-local override is retained as a diagnostic, not a release.

The next integration makes the same mechanical derivative available as an
explicit `held` option in the owned interval adapter. It applies only when
both shaft ports and body attitudes are held, the environment is the supported
point-spring environment, and air/bending/self-contact are absent. Unsupported
states fall back to finite differences. The constant constrained mass and
motor-current column are checked; the low-cost rate-only path supplies the
remaining derivative blocks. The physical motion RHS is unchanged.

Point-spring forces now have a sparse compiled form for upper/person/hook/world
attachments, with the original formulas retained and used for lower-body
attachments. Rotation, torque, tension/compression clipping and heat are
unchanged. The first dense-map prototype gave only 1.13x operation speedup;
the sparse form gives 7.08x for the same three-port state, with maximum
force/heat/potential difference 2.85e-14. Neither is a full-mission speedup
claim. Immutable mechanical parameters are cached; the independently tested
air-drag kernel is now joined with the viscosity kernel, with mixed-port parity
tests. New helper files are included in source-bound restart manifests.

The stress fixture now normalizes JSON scalar types and correctly describes
its free cable nodes in metadata. A zero-interval failure no longer reports
an assessed conservation pass. The current source-frozen focused regression
passes **45 tests**, no skips, 76.98 s (`work/n09-fast-assembly-regression-v7`).
Full source-matched sway/release and refinement runs are active. No whole-N09
or hardware qualification is asserted from local kernel tests.

The V7 full 16-element sway run completes in 204.65 s, but the 8/16 comparison
**fails**: hook-velocity difference 0.005597825 m/s exceeds the unchanged
0.005 m/s gate. Receiver magnitude history differs by 0.632 N and the other
compared outputs pass. That is not a complete spatial pass. The V7 tighter
16-element run exhausts 100,001 function calls in only 16.46 wall seconds;
the 16-element release reaches 0.38 s before the same cap during quadrature.
Both incomplete receipts remain retained.

V8 separates full mechanics, cheap rate derivatives and passive-ledger calls.
All attempts of one interval now share 100,000 full-mechanics evaluations,
2,000,000 total evaluations and the existing 120 s wall limit. Previously every
cheap derivative counted against the expensive-call cap, and each heat retry
received a fresh count. These are computational review guards, not physical
or numerical acceptance thresholds. Shared budget identity, separate counts,
total exhaustion and wall exhaustion for every cost class are tested.

New stress frames include receiver and both strap **force vectors**; the
comparison rejects missing/nonfinite vectors and compares their Euclidean
differences against 2 N + 0.5% of the larger magnitude. A direction reversal
cannot pass merely because force magnitudes match. Historical magnitude-only
receipts retain exactly their old narrower meaning. New independent-reference
output supports the same vector schema without changing its dynamics.

The source-frozen V8 regression passes **52 tests**, no skips, 40.72 s
(`work/n09-fast-assembly-regression-v8`). The fresh 16-element sway baseline
completes in 150.20 s and passes conservation. Its counters include 52,719
full-mechanics, 691,380 rate and 85,296 ledger evaluations. That remains a
baseline pending the 32-element and tighter-time comparisons. Source-matched
release and slack-pickup refinements are also active; no missing result is
treated as a pass.

## N09.6 — finer loaded qualification and moving guide port (active)

The V8 16/32-element loaded-sway comparison passes all declared decision
outputs, including full vector loads (`work/n09-sway-space16-32-v8`). The
hook-velocity difference falls to 0.00130736 m/s; receiver vector difference
is 1.03831 N (magnitude difference 0.163407 N). The runs complete the full
second in 150.20 and 302.57 s. This does not turn the retained 8/16 failure
into a pass, qualify internal nodal fields, or supply the pending temporal
comparison.

`n09_moving_guide.py` adds a finite spherical sliding-obstacle port attached
to the upper equipment body or person, alongside the exact fixed-world limit.
Normal force derives from its potential, including changing reference measure.
Friction uses cable **material** velocity relative to the translating/rotating
guide surface. Equal and opposite forces/moments act on the owning body;
friction heat equals lost mechanical power. The contact-location moment arm
is shared by both sides of the penalty interaction. This is not a rolling
pulley, bearing model or manufactured fairlead geometry.

Seventeen source-frozen focused tests pass (`work/n09-moving-guide-regression-v1`),
including the fixed-world limit, nonzero-contact potential gradients, owner
action/reaction, both transport directions, rigid co-motion, stationary-mesh
material slip, and energy rate through the owned physical RHS with a freely
moving owner. The initial test fixture incorrectly treated world offsets as
body-local under a rotated carrier; its positive-heat assertion caught an
absent contact. The fixture now transforms coordinates properly and explicit
positive-contact assertions prevent vacuous gradient/co-motion checks.

This port is not yet on the mission path or a clearance-verified route. Its
mass must be owned by the existing body inventory, not created by a massless
new component. Local spatial resolution remains necessary before a small
loaded fairlead can be simulated credibly. The affine partition contract must
be integrated consistently into kinetic mass, transport, strain, gravity,
guide measure and passive ports; changing only segment lengths would be wrong.

The 16-element sway temporal comparison now passes as well, using a complete
1e-7 / 2 ms run against the complete 1e-8 / 1 ms run
(`work/n09-sway-time7-8-v8`). Hook-speed difference is 7.80e-7 m/s and receiver
vector difference 1.03e-4 N, far below the unchanged output gates. The coarser
run completes in 80.39 s. This supports that tested integration setting, not
arbitrarily looser tolerances. The attempted 1e-9 / 0.25 ms run remains an
incomplete failure: 120 s interval limit at trial time 0.04679 s. It is not
retroactively reclassified as a successful refinement.

The V8 16-element brake-release run still fails its expensive-call guard at
0.39 s accepted time, 474.36 s wall time, with 0.61073 m descent already
observed. Conservation of the accepted prefix does not qualify the unfinished
interval. The 32-element slack-pickup run also remains incomplete: 600.03 s
wall time reaches only 0.191813 s, near the first local tautening, before the
endpoint develops significant tension. This is a transition-integration
limitation, not a successful 0.4 s pickup test. Complete looser-setting probes
are being attempted against the same decision-output gates; no numerical or
physical threshold has been relaxed to hide these failures.

### Failure boundary versus later unqualified fall

The complete 16-element release at tolerance 1e-7 takes 577.83 s; a halved
maximum step plus smaller derivative probes takes 375.39 s and agrees in
decision outputs (`work/n09-release16-step-jac-v8`). Nevertheless the 8/16
**spatial** comparison fails: hook speed differs by 0.04110 m/s and receiver
force history by 11.5126 N. The largest differences occur after 0.3 s, when
the model has already crossed the declared fault-descent limit. A 32-element
attempt remains incomplete at 0.09 s under its mechanics-call guard. None of
these findings is a complete half-second spatial qualification.

Only 54.50 s of the 577.83 s run's interval work occurred before 0.22 s.
Most computation was spent on the later fall, where body/kit impact is not
implemented. It is therefore useful to assess a **separate, explicitly bounded
engineering question**, not silently shorten or relabel the original case.

`n09_fault_boundary.py` removes both holding capacities and finds the exact
solver root of the already-declared 0.15 m descent limit. It records an unsafe
outcome and terminates there. At 8 and 16 elements the roots are respectively
0.2117980412 and 0.2117980792 s. Their difference is 3.80e-8 s. Common-prefix
histories through 0.21 s and terminal body/hook/material/current/vector-load
outputs all pass the existing gates (`work/n09-fault-boundary-space-v8`).
This is agreement on **failure**, not a safe stop; time refinement of this new
root protocol and its independent checks are still required. Historical
half-second comparisons stay failed/unqualified, and no impact claim is made.

### Slack derivative diagnosis and branch-consistent candidate

The 16-element slack pickup completes with a roughly 68.31 N endpoint peak.
Combined time/derivative refinement agrees: endpoint-speed error 1.19e-9 m/s,
force-history error 1.55e-6 N and peak error 0.000215 N
(`work/n09-slack-pickup16-time-v8`). At 32 elements, neither looser tolerance
alone nor smaller finite-difference probes completes within 600 s. Those
attempts are retained, not discarded in favour of the coarse result.

At the retained first failure state, position derivative probes cross the
slack/taut or clipped-load branch in 9 columns at relative step 1e-6, 5 at
1e-7, and none at 1e-8 (`work/n09-slack-branch-probe-v8`). That local fact
motivates a better derivative, but smaller probes alone did not cure the run.

`n09_free_tangent.py` is a guarded candidate for fixed-attitude, free-payout,
isolated cases. It leaves the physical RHS, force law and heat law unchanged.
For a Jacobian only, it freezes the cable's generalized force while numerically
differentiating the remaining inertia/environment/electrical terms, then adds
the analytic derivative of the current unilateral cable branch. It includes
the material-length force, not just endpoint forces. The clipped-load branch
can still have a nonzero material-coordinate force, which is retained.
Every derivative mechanics evaluation remains counted in the interval/case
budget. Unsupported states fall back to the existing finite derivative.

The local force and derivative checks pass, including free payout, clipped
load and full owned-RHS parity. A source-frozen focused regression and a fresh
32-element slack trajectory are active. This candidate is not yet credited
with a full-run accuracy or speedup result.

The first implementation regression caught a callback/coordinate-count name
collision before a new trajectory was produced. It is fixed and retained in
`work/n09-free-tangent-regression-v9`; the fresh V10 regression passes **30
tests**, no skips, 66.61 s. A subsequent three-test comparison-only regression
checks the exact terminal frame and actual threshold displacement. Unsupported
held-drive cases and nonzero holding-capacity cases do not use the free tangent.

The fresh 16-element free-tangent failure-boundary run completes in 101.76 s;
its tighter 1e-8 / 0.5 ms run completes in 116.95 s. Their root times differ
by 1.41e-11 s, and the complete prefix/terminal comparison passes
(`work/n09-fault-boundary-time-v10`). Its accepted energy errors are 3.13e-7
and 5.93e-8 J. This is a bounded unsafe-outcome verification, not nominal safe
operation. The 32-element free-tangent cases are still active.

A separately labelled DOP853 integrator trial uses the same transport RHS,
unilateral material law and accepted/midpoint energy/force audits. It does not
use Jacobians. This tests whether the implicit method is the source of poor
slack-transition runtime; it is not another physical simulator or a material
regularization. No result or speedup is credited before completion/refinement.

### N09.6e — explicit method completes fine-mesh slack; comparisons remain open

The separately labelled DOP853 trial completes the full 0.4 s, 32-element
slack pickup in 404.49 s including setup. Energy error is 1.223e-8 J against
1.1e-5 J; endpoint peak is 68.2953 N. It uses precisely the existing physical
RHS and viscosity 20 N s, not a smoothed unilateral law. The free-Jacobian
implicit attempt remains incomplete at its 600 s budget, as does the finer
32-element failure-boundary attempt (0.14 s accepted, no boundary outcome).

The method is now an explicit `--method DOP853` choice in `n09_transport`,
with a bounded maximum step and no unused Jacobian override. Dense output is
cached per accepted step, retaining the same midpoint/root/output polynomial.
Twenty-nine focused source-frozen tests pass in 70.21 s
(`work/n09-explicit-regression-v11`), including short explicit/implicit parity.
The canonical 16-element run completes in 303.65 s. On the concurrently busy
host, canonical 32-element and tighter-time attempts hit 600 s at respectively
0.398564 s and an earlier transition state. They remain **incomplete**; neither
their prefix nor the successful experimental run closes the requested comparison.

Runtime review: increasing the allowance for two source-frozen comparison runs
to 1,200 s each is justified by a completed same-equation 404 s trial and the
nearly complete canonical baseline, not by relaxing output accuracy. Run them
sequentially in a frozen checkout while local-mesh development continues. Include
wall times and host contention; claim no speedup from these incomparable loads.

Method review used the [MoorDyn troubleshooting documentation](https://moordyn.readthedocs.io/en/latest/troubleshooting.html)
and [pinned Line.cpp](https://raw.githubusercontent.com/FloatingArrayDesign/MoorDyn/319ff99771cffb835fea4423306a0849692afd53/source/Line.cpp).
MoorDyn distinguishes numerical segment damping from physical damping; its
elastic/slack and damping implementation is not the same law as this model.
No mesh-dependent damping or constitutive substitution was adopted to obtain a
pass. Our coefficient remains provisional and unmeasured.

The frozen-checkout canonical baseline subsequently completes in 737.74 s
(`work/n09-slack32-explicit-v12`, source `ac479e36`). The 16/32 spatial comparison
passes the declared endpoint/material gates: speed difference 0.001994 m/s,
force-vector difference 1.0404 N and peak-force difference 0.01274 N. Internal
interpolated cable-node diagnostics differ by 0.00535 m and 0.2366 m/s; these
are **not** historical nodal-gate passes. The finer 32-element temporal case
is still active. This comparison predates the later local-partition extension;
that extension has its own uniform-limit and equation-parity tests.

The V12 finer time run subsequently exhausts 1,200 s after reaching the
re-tension peak (68.2952 N) but before the full requested endpoint. It stays
incomplete. Review identifies an avoidable audit cost: `accounted` rebuilds a
dense mass matrix for each accepted/midpoint energy check. The independently
tested scalar kinetic integral can evaluate the identical energy in linear
cost. A frozen-checkout V13 campaign first tests that equivalence, then reruns
16/32 spatial and 32-element temporal cases under one unchanged source. It
does not compare mismatched source receipts or relax accuracy limits.

### N09.6f — complete source-matched slack qualification

The V13 campaign completes all three 0.4 s cases and both comparisons. The
exact qualification source is preserved as commit `f2ea8375`, based on
`ac479e36`, in the `n09-slack-qualification` worktree. Reproduction command:
`python -m work.n09_explicit_batch` from a fresh output directory at that
revision. The receipt is copied unchanged to
`work/n09-explicit-qualification-v13` in the main checkout.

Twenty-five tests pass before the campaign; every case and comparison reports
unchanged sources. The 16/32 spatial comparison gives endpoint-position
4.5112e-5 m, endpoint-speed 0.00199414 m/s, vector-force 1.04039 N, and
peak-force 0.0127419 N differences. The 32-element tighter-time comparison
gives 8.7118e-10 m, 4.5952e-9 m/s, 2.9592e-5 N and 0.000154462 N respectively.
Both pass the pre-existing N-output gates. All requested horizons complete;
no truncated trajectory is credited. The finer run takes 495.42 s, with
319,124 RHS calls and 18,946 accepted steps; its maximum energy error is
1.5134e-9 J against 1.1e-5 J. Whole campaign wall time is 1,486.82 s.

The scalar mechanical-energy audit replaces a dense mass-matrix construction
with the identical kinetic integral. Independent dense/scalar tests cover
seeded motion and both transport directions. Main-checkout tests additionally
cover nonuniform partitions and guide spin. A paired operation benchmark
(`work/n09-energy-audit-benchmark-v1`) measures approximately 169x less time
for the 32-element **energy operation**, not a mission speedup; the maximum
energy discrepancy is floating-point roundoff. No force law, material damping
coefficient, integrator accuracy gate or output threshold is changed.

The historical nodal gate remains unpassed: spatially interpolated internal
velocities still differ by 0.2366 m/s. The viscosity remains an assumed 20 N s.
These results qualify this isolated endpoint/material slack probe, not the
later local-mesh guide, launch, harness, or full distributed mission.

### N09.8b — complete straight bidirectional transport limits

`work/n09-bidirectional-v1` contains six complete 0.2 s runs: straight payout
and retrieval, each at 16 and 32 cells plus a tighter-time 32-cell run.
All four spatial/temporal endpoint/material comparisons pass with unchanged
source receipts. The greatest sampled force-vector difference is 3.489e-6 N
and greatest endpoint-speed difference 3.731e-10 m/s. These are near-unloaded
straight limits, not loaded routed retrieval. No reversal is expected or
claimed in these cases; the actual end-stop-induced reversal is separate.

The whole-energy sum reports zero difference at floating-point resolution;
that is not an assertion of mathematically exact time integration. The six
wall times are 83.86, 192.06, 261.90, 36.53, 203.86 and 268.97 s, including
differing cold setup and host contention. No cross-case speedup is inferred.
Reproduce with `python -m work.n09_bidirectional_v1` in a fresh output directory.
Existing uniform-transport effective-mass, velocity-map and independent-RHS
tests support these limits; no new claim of full cable-node qualification is
made. Routed transport, guide spatial qualification and mission joins remain.
