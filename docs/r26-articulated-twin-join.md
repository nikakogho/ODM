# R26 articulated twin mechanics and current join

The twin cable assembly now supports a chassis without an embedded rigid
person. Its shared coordinate count is six rather than retaining six unused
person coordinates. `twin_articulated.py` then adds one parameterized segment
tree, with reciprocal common straps, contact, routed straps and soft joint
cones through the existing harness force/potential/heat interface. Two ropes
and two rotors remain on the same chassis; the body is counted once.

Three new mechanical tests pass: exact translating mass and positive mass
matrix, independent harness potential gradients and reciprocal spatial momenta,
and short dissipative dynamics with energy/refinement checks. Existing rigid
twin and receiver/restart tests continue to pass.

`twin_articulated_drive.py` evaluates the existing shared two-current circuit and
cable forces at each RK stage and joins articulated forces at that same state.
Cable environmental heat, harness/contact heat, person joint damping and the
four friction ledgers are separately owned and enter accounted energy once.
Exact static clutch/brake coordinates remain on each cable. Two additional
tests pass for current/strap energy, momenta and refinement, and recovery of the
earlier rigid-person current dynamics when the articulated body has one segment.

The full experimental regression passes **241 tests**, no failures, errors,
skips or expected failures, with unchanged sources in 121.47 s
(`work/r26-articulated-current-regression-v1`). Dynamic four-port transitions,
receiver events and complete restart have not yet been joined to this new
articulated twin wrapper. Their passes on the rigid twin do not automatically
transfer. Full load/stiffness/duty and parameter contracts remain open.
