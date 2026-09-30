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

## Sealed mounted-piston witness

The sealed chamber reference now passes held and translating/rotating housing
cases at 1e-8/1e-9 integration tolerances, with unchanged 1 microjoule energy
and 1e-7 momentum gates (`work/n10-sealed-mounted-pneumatic-v3`, 118.378 s).
For the free case, peak energy error is 1.201e-7 J, linear/angular momentum
residuals below 3e-13, and all temporal/state-restart comparison gates pass.
The initial angled, offset actuator excites a real carrier reaction rather
than acting on an immovable phantom mass. This is still only a 0.1 s sealed
actuator witness, not the valve/brake lifecycle or a whole-device join.

V1 failed NumPy-boolean reporting. V2 retained a 5.756 microjoule held-case
energy failure at 1e-7 tolerance and a redundant rotation-matrix internal-stage
failure in the free case. V3 uses a bounded local rotation-vector chart with
its body-angular-velocity Jacobian, not an attitude projection or state reset,
and refines to 1e-8/1e-9 without weakening the energy gate. All failed receipts
remain. Seven new/legacy tool tests pass: independent rotation derivative,
exact held-housing correspondence to the original gravity-projected pneumatic
law, no double-counted relative piston kinetic energy, and mechanical kernel
invariants. Source-frozen receipt: `work/n10-mounted-pneumatic-tool-tests-v1`.

No gas enters or leaves this witness. Its constant gas mass is allocated to
the housing; finite gas COM movement is unresolved. Opening flow paths without
declaring the moving-mass/vent-momentum approximations would exceed this result.

## Two independent sealed calipers

`work/n10-sealed-two-calipers-v4` passes both unequal-pressure free-piston
and one-jammed-open cases, each at 1e-9/1e-10 tolerance with actual midpoint
state restart, in 553.582 s total. One housing mass/inertia and one reservoir
are counted once; each chamber, piston and export ledger is distinct. The
largest energy discrepancy is 1.005e-7 J against the unchanged 1e-6 J gate;
momentum residuals remain below 3e-13. The jammed coordinate stays exactly
fixed from its declared initial condition, carries 4617.38 N reaction at the
end, and does not freeze the other piston. This is not a jam impact from a
previously moving piston or a prediction for a selected manufactured assembly.

Fourteen focused new/legacy tests pass in
`work/n10-two-caliper-tool-tests-v3`, with unchanged sources. They include
single-kernel parity, shared-reservoir ownership, internal-power balance,
independent jam response and rejection of a moving initial jam state.

Retained failures: V1 detected the 1e-8 energy residual and a solver Jacobian
probe on a locked coordinate; V2/V3 exposed adaptive numerical derivative
overflow on state variables with no force feedback. V4 eliminates exactly
constant sealed quantities and locked coordinates from integration and uses
bounded central Newton probes. It does not reset physical state or weaken
energy/momentum gates. No flow, disc torque or whole-device integration is
credited by these short sealed references. Next: bound gas transport/vent
mechanics and join the accepted internal masses into the selected runtime.
