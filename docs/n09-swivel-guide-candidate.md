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
