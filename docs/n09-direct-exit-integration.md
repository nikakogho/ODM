# Direct-exit single-layer integration contract

This is the selected next N09 layout candidate, not another simulator or a
qualified assembly. It replaces the optional nearby fixed fairlead with a
travelling finite guide and direct axial free span. The existing shared
variational/electrical/contact runtime remains the only main dynamics path.

## Why this is simpler

The exact taut geometry has a constant guide axis and straight axial travel.
The old fixed nearby outlet instead required a swivelling/shaped guide path.
The 400 mm single-layer drum avoids layer reversals during the declared duty.
All these are provisional design choices; the 40 kg equipment goal is not met.

## A plausible phase mechanism, not a special 5.5 mm screw

A standard 5 mm-lead ball screw with a 22:20 screw/drum speed ratio produces
the required 5.5 mm carriage travel per drum revolution. This is a kinematic
choice to screen; pulley, belt, shaft, bearings, nut, rail, limits and guards
must be inventoried, rated and modelled. The screw stays coupled during launch.
Disconnecting the motor must not make that inertia or its losses disappear.

The [Thomson precision-screw catalogue](https://www.thomsonlinear.com/downloads/screws/Precision_Screws_ctuk.pdf)
(checked 29 September 2026, printed pp. 25 and 28) documents 12x5 and 16x5
rolled ball-screw classes. Its 16x5 KGF-D example has 1.38 kg/m screw mass,
0.2 kg nut mass, 9.3/13.1 kN dynamic/static catalogue loads, 0.885 N m per kN
raising torque and 0.041 mm maximum standard backlash. Those figures are
component data, not an assembly rating or present-day quote. The 12x5 table
contains suspect repeated screw identification/ball-diameter values, so do
not use it as a confirmed exact part drawing. No vendor has been contacted.

At 17 m/s material speed the 5 mm screw would rotate about 3,924 rpm. Critical
speed, buckling, bearings, lubrication, duty and off-axis load isolation still
need checks; a static nut load rating does not settle them. The motion ratio
does not require a custom thread lead, but the drum and mount likely remain
custom parts. No cheap-price claim is made without a complete costed package.

## Required state/energy join, in order

1. **Stored rope:** use exact first/second material moments of the partial
   single helix, not the current uniformly filled annulus. Material particles
   rotate but do not translate axially merely because the takeoff travels.
   `n09_helix_storage.py` implements those moments, checked against independent
   composite material quadrature, complex derivatives and compiled parity.
   It is not yet wired into the runtime.
2. **Takeoff and payout:** use the actual moving takeoff position and its
   derivative with paid length. The material angular radius is 45.508 mm;
   do not substitute the 44.633 mm vertical-travel effective radius in the
   shaft incidence. Carriage forces enter through their own virtual work.
3. **Carriage:** remove its reference rigid mass contribution and add its
   moving translational contribution exactly once. Retain sheave spin,
   transverse inertia, screw/pulley inertia and phase relation. Account for
   carriage work and losses in all four sign combinations.
4. **Contact:** move the existing finite grooved-guide surface and its
   force/velocity map consistently. Rope contact remains unilateral, compliant
   and frictional; a taut geometric construction is only an initializer.
5. **Inputs/package:** derived geometry, inventory and mass own the model.
   The rail, nut, screw, pulleys, bearings, belts, fasteners and guards must
   appear in the package; old 46.25 kg traces cannot qualify the new layout.
6. **Verification:** independent kinetic/mass-matrix parity; force/work and
   momentum checks; transformed geometry; no-contact and locked-drive limits;
   fresh equilibrium; short hold; useful retrieval/stop; slack and launch;
   time/mesh/event/restart qualification; real moving clearance and faults.

Do not change the running historical ideal-inlet campaign's sources. Complete
and retain its comparisons, then integrate this candidate on the main path.
No physical measurement is needed to implement these provisional equations;
measured friction, winding reliability, rope fatigue and ratings remain later
external-evidence requirements.

## Equation checkpoint

Eleven source-frozen tests pass without skips in
`work/n09-direct-exit-equations-v1`: exact helix moments/kinetic integral,
seven-coordinate carrier/material mass block, phase-carriage mass replacement,
gravity/virtual work, compiled complex parity and direct-route inventory.
These are integration primitives, not a completed motion model.

`work/n09-direct-exit-screen-v2` explicitly selects the mirrored tangent branch
whose material takeoff velocity agrees with the model's positive shaft axis.
The new test checks `takeoff spatial velocity + material flux = wound material
velocity`. Scalar capacity/work/travel results are unchanged. V1 retains its
opposite geometric branch; it must not be joined to the same positive-axis
rotation law without reversing that axis. This convention is now explicit.

Stored-rope geometry is a constrained, deposited no-slip helix. These equations
do not establish rope/barrel grip, winding prestrain, fatigue or friction from
first principles. Such assumptions and their output sensitivity must remain
visible during integration and the later validation handoff.

## Owned-runtime checkpoint (29 September)

The helix, moving takeoff, phased carriage and separate screw rotor are now
wired into the shared reference and compiled dynamics, shaft ports, passive
force kernels and moving finite-guide contact. No second dynamics solver was
introduced. Independent mass/kinetic/acceleration/complex-derivative checks,
guide force/work parity, package ownership/phase rejection and strict direct
checkpoint tests pass. The existing N04/shaft regression also passes (16 tests).
These test runs are targeted development checks, not a full release regression.

`work/n09-direct-initial16-v1` retains the failed initial acceleration check.
The corrected V2 initializer uses the existing held tangent to remove the
remaining static residual rather than loosening the gate. It passes the full
3D acceleration check at 3.483e-5 m/s2 and balances the 1,694.195 N weight to
3.87e-11 N. The separate 100 ms hold (`work/n09-direct-hold16-v1`) passes with
unchanged sources, no measurable drift and zero reported ledger discrepancy.
Neither a long hold nor useful direct-route retrieval is claimed yet.

This inventory is 52.701 kg equipment plus the specified 120 kg person.
The moving group is 0.842 kg and is already included in the dry inventory;
the phase correction replaces its rigid translation rather than adding mass.
The 40 kg screening target fails, and every added part remains unquoted.

The first saved-state occupied-envelope screen finds four crossings: drum,
launcher, carriage plate and transmission guard. The carriage plate is an
actual provisional solid-layout error and must move to the side of the guide.
Drum takeoff, an explicitly hollow launcher bore and the actual belt route
need geometric resolution, not a blanket exclusion of their bounding boxes.
No clearance pass or N09 completion is claimed from the equilibrium/hold.

## Corrected static layout

The carriage, nut and rails are now on the side of the sheave, the two screw
bearing blocks have separate occupied envelopes, and the transmission guard
is aligned with the actual shaft-to-shaft line. The launcher is fixed off the
retrieval cable route. No unverified hollow pressure barrel or deployable
hinge is invented to explain away an intersection. This increases the forward
package footprint and leaves the actual launch alignment/cable path for the
same-store launch join; neither launch nor compact packaging is accepted.

`work/n09-direct-initial16-v4` passes the corrected 3D equilibrium, with maximum
unlocked acceleration 2.695e-5 m/s2. `work/n09-direct-clearance-v3` has no cable
crossing through the declared equipment boxes or explicit barrel/flange solids.
The drum check uses the actual cylindrical barrel and end flanges, not their
occupied bounding box; exact tangency at the takeoff is permitted only within
1e-12 m roundoff. This is a single-state conservative route screen, not swept
clearance, strength, other component/component fit, wound-rope contact or
free-body guidance qualification.

Twenty-seven source-frozen targeted tests pass with no skips in
`work/n09-direct-support-tests-v1` (137.764 s including cold compilation).
The before/after projection in `work/n09-direct-layout-figure-v2/layout.png`
was rendered and inspected. The first figure's legend spacing issue is retained
in V1 and corrected in V2; these figures are explanatory input geometry only.

The loaded direct-route campaign is now active. Its prospective cases are
16 contact elements, tighter-time 16, 32 and 48, each over the complete 6.2 s
lift/stop/isolation window. The guide-angle gate stays at 0.005 rad. No pass is
claimed before the saved trajectories and comparisons complete.
