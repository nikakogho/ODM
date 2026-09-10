# Non-crossing contact correction required

The energy-consistent soft-contact capture run has nonadjacent centerline
distances effectively zero in saved frames (~1e-18 m). Therefore its improved
energy balance does not make it geometrically acceptable. The soft penalty
has finite barrier energy and the rope can pass through that barrier.

Next bounded implementation: an explicit inelastic nonpenetration impulse
substep, initially as a separate tested primitive. This is a new declared
contact model, not arbitrary damping added to repair a numerical energy trace.
Restitution zero is provisional; friction and calibrated rebound remain open.

At a closest pair, differentiate the geometric gap with respect to the actual
node positions. Map that covector through the actual ALE node-position-rate
mapping into the shared carrier/reel/free-node velocity coordinates. Apply its
impulse through the same kinetic mass matrix. Do not push only cable nodes
while ignoring the outlet/carrier/reel coupling.

For nonnegative current gap phi and step dt, require gap rate >= -phi/dt.
The corresponding projection reduces kinetic energy; record exactly that
collision loss separately from rope viscosity and brake heat. Multi-contact
iterations must report unresolved constraints, never silently accept them.
No position projection or reconstructed rope state is permitted.

A continuous join must still check actual post-step segment distances and
reject/refine unresolved crossings. A velocity inequality alone is not a proof
for nonlinear moving segment geometry. Penetration tolerance is a numerical
gate with refinement, not a physical compression allowance. Exact-overlap
initial states remain invalid because there is no unique separating normal.
