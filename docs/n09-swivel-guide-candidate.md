# Incoming-tangent swivel candidate: geometric screen

The current open fixed guide is not a qualified off-axis load path. This
candidate rotates the entire guide housing about the incoming rope tangent,
through the nominal entry point. The rope-entry tangent stays fixed; the
sheave centre moves on a circle and its plane can align with the outgoing
ray. This is a target equilibrium geometry, not an instantaneous orientation
constraint added to the runtime.

`work/n09-swivel-geometry-v1` uses the actual original supported package
dimensions and seven outgoing directions from -60 to +60 degrees. All target
planes align to roundoff. Centre displacement reaches 28.50 mm at 60 degrees.
But every nonzero sampled angle has an occupied-box conflict: the drum on
one side and the carriage on the other. These are unresolved proxy overlaps,
not exact CAD intersections; the current placement is not accepted.

The allocated 0.292 kg block alone has 0.00050538 kg m² yaw inertia about
this proposed pivot. At an illustrative equal tension of 1700 N, the ideal
geometric restoring stiffness is about 48.44 N m/rad. The corresponding
block-only undamped frequency is about 49.3 Hz. Added bearings, housing,
retainer, friction and bracket alter this; it is not a hardware prediction.

Required next joins, before a new motion claim:

1. Relocate the unbought guide/carriage geometry and screen the whole travel,
   not only this one paid length. Recompute the cable route and takeoff.
2. Define an actual hollow pivot, bearings, retained side plates and mount.
   A generic swivel pulley listing does not confirm our exact arrangement.
3. Move the guide's mass and transverse inertia out of the fixed-carrier
   allocation into the coupled yaw motion, retaining axial sheave spin once.
4. Add bearing friction, limits, retainer contact and real reaction paths.
   Derive conservative force/mass/energy from the same geometry.
5. Solve fresh equilibria and repeat temporal/spatial, slack, off-axis,
   payout/retrieval, capacity and launch tests on the changed package.

This is a conditional architecture investigation within N09/N03, not a
selected part, a zero-mass guide, a purchase recommendation or a completed
retention model. No existing trajectory is credited to this proposed design.

## Relocation screen and full-range counterexample

Six of sixteen single-position layout combinations clear the sampled housing
conflicts. The smallest is a 20 mm translation along the incoming ray plus
50 mm side displacement of the adjacent carriage/traverse envelopes. The
incoming tangent remains unchanged by translating along itself.

But `work/n09-swivel-travel-screen-v1` rejects that smallest candidate when
checking 0.6, 1, 4, 8, 12 and 16 m free spans and every 5 degrees from -60 to
+60. Of 900 sampled candidate poses, only the layouts with at least 40 mm
outward and 50 mm side displacement clear the retained-kit housing screen.
The wider 60 mm / 75 mm combinations also survive. This is a sampled
geometric comparison, not a continuous swept-volume proof.

The old 0.1 kg guide mount is explicitly removed as a part to replace, not
treated as a completed mount occupying no space. Bearings, hollow pivot,
retainer, bracket, transmission realignment and their inventory remain
required. The saved geometry dictionaries are **not runtime inputs**:
cable partition, mass moments, ownership and equilibrium have not been rebuilt.
The original machine and trajectories remain unchanged. Ten focused
geometry/event/toy-oracle checks pass at `work/n09-layout-oracle-regression-v1`;
the whole-travel screen is a separate geometric receipt.

## Bearing-supported pivot screen (30 September)

The first simple arrangement uses two NSK 6305CM radial bearings and a
separate NSK 51105 thrust bearing. With 80 mm radial-support spacing, the
declared static-rating/load ratio of two passes the 1700/3500 N equal-tension
coordinates, but fails all 5000 N coordinates. The uniform shaft/housing plus
bearings already weigh 1.21052 kg per pivot, before retention and connections.
This is a rejected higher-load comparator, not a selected assembly.

A more compact comparator uses two Schaeffler NA4905-XL radial needle
bearings with inner rings and one 51105 thrust bearing. The indexed
[manufacturer table](https://medias-at.schaeffler.com/en/p/pdf/382401?timezone=UTC&unit=Metric)
gives 25/42/17 mm, 0.09 kg and 31,500 N radial static rating for that exact
needle-bearing variant. The direct document download returned HTML, not a
PDF: no drawing/render was verified. This source limitation is recorded in
`work/n09-swivel-bearing-sources-v1/source-status.md`. The thrust comparator
is from [NSK](https://www.nsk.com/my-en/engineering/51105-apn.html).

The compact screen declares 1700, 3500 and 5000 N equal line tensions and
80/90/100-degree bends. These are stress coordinates, not new mission limits.
Support reactions come from force and moment equilibrium; the radial
bearings are assumed axially floating, with a separate thrust load path.
The ratio of two is an explicit screening hypothesis, not a certification
factor or fatigue/shaft/whole-device approval.

All 36 initial compact layouts fail occupied-envelope checks. Near bearings
12/40 mm behind the entry overlap the guide envelope; 60 mm avoids that
conflict but its housing overlaps the drum. Merely installing larger-rated
bearings is therefore not a solution. Evidence:
`work/n09-compact-swivel-screen-v1`, 78.09 s.

The subsequent bounded relocation keeps the near bearing 60 mm behind the
entry, uses 60 mm bearing spacing and a 50 mm OD housing. It checks six
free lengths and 25 steering angles for eight layouts (1200 sampled poses).
An outward shift of **120 mm**, plus 50 mm carriage-side displacement,
clears the sampled guide and pivot envelopes; 80/100 mm shifts do not.
The 140 mm and 75 mm-side alternatives also clear. The minimum radial
rating/load ratio is about 2.49 at the declared stress points. Bearings,
uniform hollow steel shaft and uniform aluminum housing subtotal **0.85355 kg
per pivot**, excluding shoulders, end plates, fasteners, yoke/keeper and
carriage connection. Nominal shaft stress is reported, not judged against an
unselected material/allowable. Evidence:
`work/n09-swivel-pivot-relocation-v1`, 32.13 s. Eight focused statics,
counterexample, dimensional and input-preservation tests pass in 0.72 s.

This supersedes the 40 mm housing-only relocation as the smallest sampled
joint guide/pivot candidate. It is still not a complete mount or valid runtime
configuration. The belt transmission needs realignment, the cable route and
material partition need rebuilding, and added mass must be owned exactly once.
Oscillatory friction/fretting, bearing fits, neck/flange/shaft fatigue, keeper
geometry, continuous swept volume and dynamic yaw remain open. The next join
must use finite-mass yaw kinematics, not ideal instantaneous alignment.
