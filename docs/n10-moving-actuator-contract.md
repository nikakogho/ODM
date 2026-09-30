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

## Common generalized-runtime join

The runtime now has an opt-in `pneumatic_mount` for one sealed aggregate
piston. The gas state remains the sole owner of piston position/velocity;
the cable coordinate layout is unchanged. Exact internal-coordinate elimination
modifies the mass/load used by both continuous evolution and clutch/brake mode
selection. Constraint projection recovers the piston velocity impulse and
accounts signed full-system kinetic work. Gravity and relative kinetic energy
are counted once. No new general-purpose solver is introduced.

The old fixed-housing path remains the default. Moving gas flow and leakage
are explicitly rejected on this new path. A single aggregate piston does not
represent the independently jammed pair already studied in the separate
reference. Constant gas mass is still allocated to its housing; gas COM motion
and through-flow momentum are not silently qualified by this join.

`work/n10-mounted-runtime-tests-v1` passes 38 source-frozen new and legacy
tests in 190.07 s: independent body-rate mechanics, condensation/saddle solves,
real mode impulses, exact next-step restart, held-housing equivalence, shared
RHS/mode mass, electrical and existing supported pneumatic/valve regressions.
The longer coupled trajectory/restart campaign is a separate required gate.

The first common-runtime trajectory campaign completes both 20 ms free-body
runs (1e-8 and 1e-9); it then fails in the restart test harness while restoring
in-memory tuples through a JSON-only parser. It is retained as overall failed
in `work/n10-mounted-runtime-reference-v1`. The repair serializes through JSON
and reconstructs the explicit hybrid modes; no physical equation or trajectory
tolerance is changed. A new v2 campaign reruns both trajectories and restart.

V2 times out during first-interval heat quadrature and remains failed. Reusing
the already accepted v1 physical pair avoids erasing or repeatedly rerunning
that work: `work/n10-mounted-runtime-restart-v1` verifies every physical parent
dependency and permits only the exact two-line JSON/hybrid reconstruction
repair in the driver. The actual 10-to-20 ms restart passes in 166.40 s, with
zero differences at the shared saved clocks. The v1 time pair passes the
declared state gates; its larger energy residual is 1.1234e-7 J and momentum
residuals remain below 1e-13. No unfinished v2 interval is reused.

This is a 20 ms free-body piston/cable/rotor witness with brake friction set
to zero. Nonzero brake/clutch impulse and constrained-force joins are covered
by the separate tests; a full moving brake lifecycle is not claimed from this
trajectory. N04 component-level piston ownership, independent caliper states,
moving flow and a full free-body actuator mission remain open.

## Vent-recoil omission is not yet justified

`work/n10-gas-motion-bounds-v1` uses actual exported mass from the supported
regulated trace and the conditional ideal-gas enthalpy speed ceiling
`sqrt(2 cp Tmax)`, with a declared 500 K gas-domain ceiling. The sampled maximum
is 386.646 K, not a measured temperature or a proof of all intersample extrema.
Three cycles export 12.099 g. Fully aligned exhaust gives an impulse ceiling
of 12.127 N s. At assumed lower inertial masses of 55.21448 / 175.21448 kg this
corresponds to 0.220 / 0.0692 m/s; a 0.4 m lever gives 4.851 N m s angular
impulse. These are intentionally broad conditional bounds, not predicted
motion, an updated mass inventory, or a demonstration that this disturbance
will occur. They do not support ignoring exhaust recoil in free-body use.
An explicit exhaust-direction/momentum port or a tighter mission-specific
bound is required before opening the moving-flow guard.

## Common join: independently moving sealed bank

The shared finite-flow bank now exists, so the next mechanics change reuses
the accepted internal-mass correction and exact Schur elimination for all
one-to-four bank pistons. Position and velocity stay in each bank chamber's
owned state. The same augmented mass must enter the continuous RHS, static
mode mobility, constraint reaction and velocity impulse. The rigid inventory
already includes frozen piston material; only its motion correction is added.

Acceptance before any flowing free-body work: multiple offset/axis/count
cases, reference/compiled parity, independent full saddle/impulse calculations,
fixed-housing limit, shared total-energy derivative, exact restart and short
time-refined motion. N04 named component mounts must regenerate after geometry
edits. Explicit zero regulator/supply/vent areas define this sealed reference;
any relief, leakage or other through-flow remains rejected. No support guard
is removed from the ordinary flowing bank. This join alone cannot qualify
gas transport, vent recoil, actual assembly gas inventory or a complete wearer.

The implementation checkpoint passes **47 selected tests in 164.986 s**, with
unchanged sources (`work/n10-moving-bank-tests-v1`). One-, two- and four-piston
cases use independent full-mass accelerations and impulse calculations;
reference/compiled parity, fixed-housing limit, energy identity, strict restart,
ordinary supported-bank/relief regressions and N04 edited named mounts pass.
N04 accepts explicit `moving_pistons: true` only with zero regulator, supply
and vent areas and no relief. Leakage is rejected. Ordinary finite-flow
configuration still requires fixed housing. The 2 ms four-piston free-body
trajectory pair and in-process replay now pass in 474.794 s
(`work/n10-moving-bank-reference-v1`). The larger energy residual is
1.201e-7 J (gate 1e-6); linear/angular momentum residuals are below 6e-15.
Both runs complete at 1e-8 / 1e-9 tolerance, with every declared state
comparison passing. The actual 1-to-2 ms restart matches every final state
exactly. A separate fresh-process replay is being run before changing this
source state. Zero disc friction and sealed gas are explicit limitations;
this is not yet a complete moving brake lifecycle or flowing pneumatic system.

The first fresh-process replay is retained as a runtime-budget failure:
no interval is accepted before its 120 s limit. A second replay explicitly
warms the **unchanged actual saved RHS** without advancing or altering state,
while charging that work to the same 600 s total budget. Preparation takes
112.518 s; total fresh replay takes 240.795 s. All three shared full states
(1, 1.5, 2 ms) match exactly, with unchanged physical sources. Receipts:
`work/n10-moving-bank-fresh-replay-v1` (failed) and `...-v2` (passed). This
does not increase any accuracy/energy gate or credit the unfinished attempt.
