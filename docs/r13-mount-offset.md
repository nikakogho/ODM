# R13 mount-position integration contract

The current circular traction route is centered on the material carrier's
center of mass, which is also the articulated upper-body COM. Storage already
has an independent local offset. A traction mount needs the same explicit
geometric freedom before the supported-body layout can be represented.

The new local `capstan_offset` will translate the circular route in the carrier
frame. Its rotation Jacobian must include the entire COM-to-contact lever arm;
the surface tangent, radial normal, radius and relative rotor speed do not
change. The full transported cable inertia and gravitational potential must
use the offset positions. Rotating the carrier must transport this geometry
and its velocities consistently.

This does not add an unaccounted capstan housing mass. Carrier base mass and
inertia must already include fixed hardware; the separately owned rotor axial
inertia remains separately owned. A complete off-axis physical rotor mass and
transverse inertia audit remains part of layout/parameter consolidation.

Acceptance checks: zero-offset equivalence; analytic geometry and finite-
difference Jacobians at nonzero orientations; material continuity; positive
inertia; free-fall and conservation identities; reference/compiled equivalence;
restart configuration binding; and a short time-refined offset trajectory.
An offset is not a harness model, support constraint, or multi-turn route.

## Implemented evidence

`spatial.Model.capstan_offset` now carries the local route-center offset through
the existing material geometry, mass, potential and rotation Jacobians. The
zero default preserves the old path. Six dedicated tests cover geometry,
fixed-label Jacobians, material continuity, power, free fall, backend agreement,
short evolution, momentum, validation and restart configuration binding.

The first focused run had four fixture errors: NumPy scalar values were passed
to the deliberately strict native-number input validator. The fixture now
converts those values explicitly; no physical tolerance was weakened. The
corrected 24-test focused run passed. Both reports are retained.

The saved four-run campaign (centered/offset, 10/5 microsecond steps, 0.1 ms)
passes all six gates: energy, momentum, storage constraint, retained normal
contact, time refinement and unchanged inputs. Its geometry figure is sampled
from the actual initial states. Axis tick scales are explicit; this is not a
body/harness rendering or an accepted supported trajectory.

Full regression: **1,031 tests passed**, no failures/errors/skips, exact test
IDs and unchanged inputs, in 328.7 s (`full-verification/regression.json`).
