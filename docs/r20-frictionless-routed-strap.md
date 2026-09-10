# R20 explicit frictionless strap-routing join

An optional strap now takes the shortest exterior path around an explicitly
sized spherical surface on a selected body segment. The path consists of
two tangent spans and a great-circle contact arc. Endpoint/body motion changes
the route, tension and reactions within the actual-current mechanical stage.
It does not draw a straight strap through the person and then ignore overlap.

Each route declares chassis attachment, body endpoint/segment, wrapping
segment, sphere radius, strap rest length, stiffness, damping and width.
Conflicting sphere/ellipsoid geometries on the same segment are rejected.
Interior endpoints and ambiguous antipodal routes require a guide/side choice
instead of silently inventing one.

Five analytical geometry tests cover exterior tangency, all-point path-length
gradients, the contact/no-contact limit, rigid invariance and ambiguous/invalid
geometry. Four coupled tests check potential-force gradients, equal/opposite
spatial reactions, unloading passivity, actual-current energy/refinement,
pressure reporting and exact source-bound restart.

The ideal thin frictionless band reports uniform arc pressure `T/(R*width)`.
This is a model quantity, not tissue pressure or an injury threshold. No
tangential strap friction, pinching, wrinkling, finite-width shell mechanics,
multi-surface routing or anatomical contact calibration is claimed. This
is an editable spherical routing subcase, not the completed harness-fit study.

The combined source-frozen regression passes 156 tests without exclusions or
source changes (`work/r20-routed-strap-regression-v1`, 73.78 s). The inspected
geometry plot and exact input/output values are retained in
`work/r20-routed-strap-geometry-v2`; the earlier plot had overlapping annotations
and was corrected before this delivery.
