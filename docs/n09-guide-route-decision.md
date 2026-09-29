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
