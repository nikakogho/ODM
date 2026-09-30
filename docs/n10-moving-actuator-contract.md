# Moving housing and internal brake mass

N10/N11 integration obligation; not yet a joined pneumatic or device pass.
The existing finite pneumatic plant rejects moving housings for a reason:
its piston mass/kinetic energy cannot be appended without carrier reaction.
The observed reference reaction reached about 50.6 N. It must be owned or its
omission bounded; merely deleting the fixed-housing check is unacceptable.

## Chosen first coupling check

`scripts/n10_mounted_slider.py` now implements the exact mechanical mass matrix
for one rigid housing and one mounted axial point mass. Housing mass and
inertia explicitly exclude that moving mass. With housing position X, rotation
R, body offset a, local unit axis n and stroke x, the point position is
`X + R (a + n x)`. Its velocity Jacobian and ordinary rigid-housing inertia
form one symmetric 7-by-7 mass matrix. Centripetal, Coriolis and rigid-body
gyroscopic terms are retained. Internal axial force acts only on the relative
coordinate; its carrier reaction follows from the same matrix, not a second
hand-added external force.

Four focused tests pass (`work/n10-mounted-slider-tests-v1`), including 30
seeded rotated/off-axis states with finite-difference energy-power, linear and
angular momentum checks, a separate analytical translating-two-mass limit,
proper-rotation covariance and invalid inertia/mass rejection. These verify a
coupling primitive, not the selected brake geometry, mass inventory, fluid
ports or integrated device.

## Next acceptance gates

1. Join the existing gas/spring/pad forces to a sealed mounted-piston reference.
   Do not duplicate relative piston kinetic or gravitational energy; retain
   gas compression, spring/contact storage, damping and ambient-work owners.
   Check free translation/rotation against the held-housing limit and reference
   momentum/energy balances, both time tolerances and a saved-state restart.
2. Resolve two separately moving calipers and their shared reservoir. A common
   aggregate piston cannot represent a jam or leak on only one side.
3. Declare moving gas mass/COM and vent momentum/enthalpy approximations and
   bound their consequence before free-carrier use. A gas energy ledger alone
   does not settle these mechanical ports. Do not claim a new fluid solver is
   required without first testing the size of the omitted effects.
4. Integrate the accepted coupling into the selected generalized mechanics,
   inputs, ownership, restart and actuator capacity events. Remove/subdivide
   the matching piston mass from the caliper inventory, not from an arbitrary
   miscellaneous allowance. Rebuild and rerun affected physical scenarios.

This is required engineering integration, not a reason to restart the completed
controller campaign or select additional synchronization hardware.
