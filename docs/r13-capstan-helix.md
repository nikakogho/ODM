# R13.d — separated multi-turn geometry and vector slip

The six-turn candidate cannot be modeled as six circular paths occupying the
same plane. A new geometric reference has a 30 mm strand-centerline radius,
5.5 mm axial pitch, 5 mm strand diameter and six turns. These are editable
provisional inputs, not selected hardware dimensions. The path is about 1.13 m
long and spans 33 mm axially; minimum neighboring-turn clearance is checked
using the independently tested helical geometry routine.

This reference holds the helical route fixed relative to the carrier while the
cylindrical surface rotates. Maintaining that route requires lateral guidance.
It is **not** a model of a rotating helical groove: such a groove changes the
route geometry and its constraints as it rotates.

## Important difference from the one-dimensional arc

Material moves along the helical tangent while the rotor surface moves in the
circumferential direction. Matching their along-rope components still leaves
sideways slip. At about 0.2 m/s surface speed, the example has approximately
5.8 mm/s sideways slip even when along-rope slip is zero. Therefore the old
single scalar stick condition cannot certify sticking on this fixed multi-turn
route. A vector contact law and lateral reaction accounting are needed.

The primitive computes the actual relative surface velocity, kinetic force,
rope generalized force, rotor torque and dissipated power. One thousand seeded
reversal cases verify passivity and power conjugacy. Zero-slip kinetic calls
with nonzero capacity are rejected: static friction needs a set-valued solve,
not an invented zero-force answer. Geometry derivatives verify tangent and
curvature; insufficient pitch is rejected.

This does not yet solve distributed pressure, static vector friction, lateral
guide compliance or the closed multi-turn runtime. It documents and tests the
additional physics required by that geometry rather than quietly treating the
single-arc reference as the six-turn candidate.

![Geometry and vector slip](../simulation/results/r13d-capstan-helix/capstan-helix.png)
