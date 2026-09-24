# R30: resolving the force/energy and slack representation mismatch

Follow-up: `r30-increment-refinement-diagnosis.md` records the subsequent
passing 16-segment re-tension refinement checkpoint and the still-failing
spatial study. Results below remain the historical baseline, not current
re-tension status.

## Decision

Do not repair the failed hydrostatic backend by removing its refusal or adding
artificial energy loss. Its local hydrostatic reconstruction chooses unresolved
taut curvature, while the retained energy and slack law describe a different
cell geometry. Accounting for the discrepancy does not make those forces
energy conjugate.

The corrective reference reuses `r10_planar_cable.py`, already present in the
repository. Its state contains explicit 3D node positions and velocities.
`resolved_cable_reference.py` adds endpoint masses with their exact kinetic,
gravitational, linear-momentum and angular-momentum contributions. There is
no numerical-defect ledger, no artificial damping and no force fitted to an
energy residual.

## One law for forces, energy and slack

For segment reference length h, resolved length l and axial rigidity EA:

```
U = (EA*h/2) * max(l/h - 1, 0)^2
T = EA * max(l/h - 1, 0)
```

The segment force is the negative positional derivative of U. It reaches zero
continuously at slackness; no compressive force is introduced. The force is
continuous even though its derivative changes at the threshold. A noncollapsed
slack segment under gravity falls freely instead of being assigned a hidden
hydrostatic taut shape. Collapsed segments remain outside this reference's
domain; no claim of arbitrary self-contact/folding is made.

Gravity acts on lumped nodal masses, including half-segment endpoint masses.
Static fixtures use segment-center continuum tractions to build a **discrete**
equilibrium: adjacent tensions exactly balance the intervening nodal weight.
This changes the spatial representation; it is not silent conversion of the
old averaged-gradient initial state. Continuum endpoint geometry is approached
under refinement, rather than presumed identical on a coarse mesh.

## Scope and tests

The reference is fixed-material, with 40 kg and 0.45 kg endpoint masses and no
reel inertia/payout. Its endpoints are dynamical under declared external forces.
The old reel fixture also included stored-line mass and reel dynamics, so
these are analogous cable tests, not identical whole-assembly A/B trajectories.
No current full-body input or replay has been replaced.

Unit tests independently differentiate stored energy and linear/angular
momentum, check exact discrete static equilibrium at 8/16/32/64 segments,
verify zero force for true slack under gravity, continuity at the threshold,
and invalid-mass refusal.

The compiled kernel is separately checked against the existing independent
evaluator with taut and slack geometries and random velocities. No fast-math
approximation is enabled. It changes evaluation cost, not the constitutive law.

The campaign uses 1.2 s in-plane waves on 8/16/32 segments, step refinement
on 16 segments, and 100 ms release and re-tensioning at two timestep limits.
No trajectory energy correction is permitted: the only energy ledger is
integrated external work. Gates are energy error <1e-9 J and linear/angular
momentum residuals <1e-9 in their respective SI units. Slack crossings are
localized with continuous nonterminal event functions; integration continues
through them without projections or resets.

## Integration still required

Passing this reference would resolve the demonstrated cable-level mechanism,
not qualify the existing coupled hydrostatic backend. Its old failures remain
retained. Moving material changes mass, momentum and energy transport; reel,
guide, electrical, harness and person ports must be joined consistently to
the resolved representation and independently verified. The existing
variational winding reference is a relevant integration starting point.
Production adoption and R40 remain open.

## Declared follow-up comparisons

Timestep-pair targets are maximum node-position difference 1e-7 m, velocity
difference 1e-5 m/s and first crossing-time difference per segment 1e-6 s.
Matching nonempty segment identities are required for release/re-tensioning;
these comparisons do not qualify every possible grazing/repeated event.

For the 8/16/32 spatial sequence, compare corresponding material nodes.
Report both absolute geometry and displacement relative to each mesh's own
discrete equilibrium, since those initial geometries are intentionally not
identical. The finer pair must improve the velocity discrepancy and meet
1e-4 m/s (10% of initial wave amplitude), with displacement discrepancy
<=1e-4 m. This is sampled refinement evidence, not an asymptotic-order proof.

## Actual results and retained failures

`work/r30-resolved-cable-campaign-v1` retains the initial pure-Python runs.
The smooth-wave conservation tests pass. Release at the smaller timestep and
both re-tension cases initially miss the 1e-9 J energy limit (worst 6.48e-9 J).
These are retained rather than relabeled or removed.

Attempt v2 fails before integration due to a runner closure-variable bug;
v3 is stopped at about 8 GB working set during an over-resolved smooth-wave
trial. Both have explicit failure notes. The corrected runner audits each
accepted step without retaining every dense-output polynomial. Smooth waves
keep rtol=1e-9, atol=1e-12; transition runs use rtol=1e-11, atol=1e-14. Acceptance
limits are unchanged. In-plane wave events are monitored via segment strains
at accepted/output states; individual continuous event functions are retained
for the release/re-tension cases. No observed smooth-wave state becomes slack.

`work/r30-resolved-cable-campaign-v4` passes all six conservation/transition
cases. Smooth waves run 1.2 s at 64 and 128 segments; release and re-tension
run 100 ms each with both timestep limits. Worst uncorrected energy error is
3.49e-11 J for these cases. Release reaches all 16 segments slack. Re-tension
starts slack and continues through repeated taut/slack crossings. No state
projection, energy-defect correction, artificial viscosity or skipped interval
is used. Tight release runs take 1.75/2.76 s, re-tension 17.57/17.99 s; these
are observed scenario runtimes, not a controlled same-settings speed ratio.

## What is corrected, and what is not

The **cable-level force/energy inconsistency and inability to cross slack**
are corrected in this fixed-material reference. That does not close the full
trajectory or coupled-backend gates.

`work/r30-resolved-cable-comparison-v1` deliberately remains **failed**:

- Wave timestep agreement passes: max velocity discrepancy 5.15e-11 m/s.
- Release timestep agreement passes: max velocity discrepancy 1.58e-9 m/s;
  first crossing discrepancy 2.07e-12 s.
- Re-tension first crossing times agree to 2.37e-11 s, but later trajectory
  agreement fails: position difference 2.27e-7 m and velocity 2.80e-4 m/s.
  Conservation and first-event agreement do not settle repeated crossings.
- Spatial velocity comparisons fail through 64/128 segments. That finest
  pair differs by 5.32e-4 m/s against a 1e-4 target; displacement discrepancy
  is only 3.28e-6 m. The velocity sequence is not monotonically improving.
  Do not infer spatial convergence from position or conservation alone.

Next work is a separate diagnosis of long-time wave/mesh phase accuracy and
repeated-crossing sensitivity, followed by resolved-state moving-material and
coupled-port integration. The failed hydrostatic backend stays unqualified;
the new reference has not replaced it in the person/winch simulation.

Final focused regression receipt `work/r30-resolved-cable-tests-v4` contains
55 passing tests with unchanged sources. These include tests that reject
incomplete traces and missing event identities and expose velocity disagreement
even when positions agree. They do not override the failed scenario gates.
