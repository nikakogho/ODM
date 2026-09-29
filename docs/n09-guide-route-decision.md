# N09 guide route: decision and remaining joins

Status: architecture review, not a selected/qualified hardware guide. This does
not close N03 clearance questions or N09 distributed mission qualification.

## Why the spherical fixture is insufficient

The N03 shaft axis is assembly Y, while the earlier supported outgoing cable
is also Y. A winding drum's tangential exit is perpendicular to its shaft.
The old massless fairlead reduction therefore hides a turn and its reactions.
The body-owned spherical port verifies contact work; it neither contains a
groove nor models a rotating sheave. Calling it a real pulley would be wrong.
The inventory also has no individually specified guide/mount mass. A future
route must add that mass, or explicitly reallocate and justify an existing
component, then regenerate the assembly tensor. Do not reuse an old passing
trajectory under the changed package name.

## Route candidates to compare

1. A finite-radius sliding fairlead. Existing ports supply a conservative
   normal force and passive material-slip loss. A confined groove/retainer,
   realistic shape, friction/heat bounds and mount ownership are still needed.
2. A freely rotating, retained sheave. Add its axial spin state and inertia to
   the same owned mass matrix, with housing reaction, bearing loss and cable
   contact/slip. Do not enforce no-slip while also adding a friction loss that
   implies slip, or count the spinning mass twice in the carrier tensor.

A necessary comparison for a 90-degree turn at line tension T is a mount
resultant near sqrt(2)*T when both sides have equal tension. For a sliding
capstan, steady taut-string tension ratio exp(mu*pi/2) gives a separate
limiting check, not a dynamic slack/contact solution. At T=1,600 N, mu=0.2 and
0.5 m/s, the corresponding tension difference is about 591 N and dissipated
power about 295 W. These are assumed-input calculations, not measured losses.
Sliding simplicity can therefore cost significant retrieval power and heat.

## Current catalogue comparator, read 29 September 2026

[Ronstan RF64100AW](https://www.ronstan.com/au/s60-core-blocksinglealum-rope-wire-sheave.html)
lists a 60 mm sheave, 292 g block, 1,000 kg maximum working load, 12 mm maximum
rope diameter and A$166.10 including GST on its Australian page. This is a
size/mass/load/price comparator, not proof of our rope compatibility, launch
speed, mounting fit, continuous duty or suitability for supporting a person.
The listed sheave diameter is not a measured groove contact radius. Shipping,
mounts, retainers, prices in another market and other missing parts remain
unpriced. No item was ordered or vendor contacted.

## Bounded next checks

- Finish common nonuniform material equations and limiting-case tests first.
- Solve a planar, loaded finite-radius turn from the potential; then rotate
  the whole case in 3D and release out-of-plane degrees of freedom. Refinement
  must include the local arc, free span, time and contact quadrature.
- Compare sliding and rolling losses/inertia at retrieval and launch speeds;
  select a conditional route using whole-device power/heat/packaging bounds.
- Add its real mass/geometry inputs and shared spin state if rolling wins.
- Run payout, retrieval, reversal, slack/capture and finite-capacity cases on
  that route, including retention/escape as outcomes, not hidden constraints.
- Only then repeat the continuous N07 mission with distributed cable and the
  selected guide. Source-bound restart and engineering-output gates stay open
  until this joined run and its comparisons exist.

The local-mesh implementation rejects active nonuniform self-contact pending
its local-measure/exclusion join. A no-self-contact route still needs a checked
clearance envelope; disabling contact does not establish absence of contact.

## N09.7b implementation checkpoint

The common mechanical model now optionally owns one guide spin coordinate,
between cable/lower-body coordinates and the person/motor/gear coordinates.
Its axial kinetic energy includes carrier angular velocity. N04 subtracts
the same axial moment from the identified guide component's carrier tensor;
mass and transverse inertia stay in the inventory. Invalid component identity,
impossible moment or non-unit axis reject. The input/configuration and restart
retain the actual guide, not only the underlying spring environment.

`n09_rolling_guide` supplies one carrier-owned, finite-width, grooved rolling
surface. Normal contact comes from a reference-length penalty potential;
material slip, actual surface spin and bearing losses account for work and
heat. It does not impose no-slip or an ideal capstan ratio. The optimized
local implementation agrees with a separate matrix/virtual-work assembly.
These are alternative evaluations of the same port, not competing simulators.

The surface is a cylinder minus a toroidal groove, represented by a signed
constructive-geometry penalty field. Cable-radius contact near nonsmooth
seams **rejects**, since that field is not a resolved rounded-corner distance.
The first attempted route exposed a wrongly positioned groove, with the
toroid center inside the outer rim. That initial seam failure is retained at
`work/n09-rolling-disturbance8-v1`; no trajectory is credited. The corrected
open groove places its center outside the rim and its bottom inside. A new
radial-approach test rules out spurious midplane rim contact. This is a geometry
correction, not removal of the seam guard. Keeper/escape and corner behaviour
remain unresolved.

The broad port/inertia/restart regression passes 45 tests at the first source
state (506.42 s on the busy host). After the geometry correction, eight focused
guide tests pass at the corrected source state (135.99 s). These cover dense
versus sparse kinetic energy, shared-RHS acceleration, internal torque recoil,
conservative pose/payout gradients, both slip directions, corigid zero-loss
motion, exact compiled/reference force/heat parity and restart ownership.
They are not motion, lifetime, retention or hardware suitability evidence.

The new fixed-body disturbance prototype uses the actual N04 assembly with
0.292 kg guide-block and 0.100 kg mount allocations added, an assumed
2e-5 kg m^2 sheave inertia and explicit provisional groove/bearing inputs.
Carrier, person and hook are fixed; straps are removed for this component
probe only. A loaded 90-degree turn is solved before a 10 rad/s sheave-spin
disturbance. The first corrected motion run is active. None of these support
conditions or guessed part dimensions may be promoted to the full mission.

The [saved static comparison figure](../work/n09-guide-figure-v1/guide-equilibrium.png)
shows the earlier spherical diagnostic, not this rolling guide. Its distinct
scope is printed directly on the figure. The 8/16 and 16/32 coarse failures
remain visible alongside the passing finer load comparisons.

### N09.7c — bounded rolling transient and retained runtime failures

The held-drum constant-mass derivative now includes the rolling contact and
bearing port; cable/strap terms remain analytic, and only the inexpensive
guide-force port is differentiated numerically. An exact small-constraint
projection also admits fixed cable endpoints. Eighteen focused source-frozen
tests pass, including comparison with full-RHS derivatives and independent
dense constraint projection (`work/n09-routed-tangent-regression-v4`).

Cold compilation is separately timed but included in total case time. The V2
failure spent its interval budget compiling. Warm V3 and V4 still hit runtime
limits; V4 reached 3.666 ms in trial integration but accepted no audited
interval. These are failures, not successful short traces.

V5 at tolerance 1e-6 completes the full 5 ms disturbance, with 4,359 accepted
steps, peak guide load 2,356.07 N and maximum energy error 3.027e-9 J against
4.2135e-4 J. Total wall time is 182.85 s including 49.86 s cold RHS setup.
Its 1e-7 refinement completes numerical integration but exceeds the shared
120 s budget during independent heat auditing. It is not qualified, and no
comparison pass is credited. Both receipts are retained. Splitting subsequent
runs into 1 ms numerical intervals will preserve the same physics, total
horizon and output clock while allowing each interval to complete its audit.

Five comparison tests pass (`work/n09-rolling-compare-regression-v1`), including
an equal-magnitude/wrong-direction force counterexample. The comparison
reconstructs actual guide-force vectors from retained states under exact source
identity. This is not a spatial pass, full routed motion or a hardware claim.

### N09.7d — exact profile and completed temporal comparison

The active guide now uses the exact nearest point on the meridional solid
profile: the groove arc, rim faces, end caps and their corners. Cable radius
offsets that distance rather than intersecting separately inflated fields.
Outside corner contact has the diagonal normal and matching conservative
gradient. Exactly-on-corner and deep-interior nonunique normals still reject.
The current 5 mm rope is the tested geometry; simultaneous contact with both
groove lips for a larger rope is not established. No keeper is modelled yet.

The implementation agrees with an independently sampled 50,005-point contour
at 200 seeded positions, with normal/gradient checks. Twenty-two focused tests
pass at this source (`work/n09-rolling-qualification-v6/tests`). An earlier
standalone geometry-candidate receipt is retained separately, not counted as
another trajectory or integrated test suite.

Both 16-local-element 5 ms disturbances now complete using independently
audited 1 ms intervals. Temporal refinement from 1e-6 to 1e-7 passes: maximum
guide force-vector difference 0.0003115 N, surface-speed difference
1.3983e-8 m/s and angle difference 1.4240e-10 rad. Peak guide-load difference
is 5.5490e-5 N. The two full runs take 160.04 and 215.26 s on this host.
The 32-local-element case exhausts its first interval's runtime budget at a
trial time of 0.160911 ms; no audited interval is accepted. Spatial qualification
therefore remains open. These are still fixed-body/held-drum component cases,
not material flowing around the guide or a successful full mission.

The explicit next numerical hypothesis and unchanged acceptance conditions
are in [the runtime review](n09-runtime-review.md). No physical parameter has
been changed in response to the runtime failure.
