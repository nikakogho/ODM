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
# Four-port event join checkpoint

The new `twin_articulated_hybrid.py` applies mode selection to the full
articulated-system mass and harness acceleration, uses reciprocal cable-only
friction incidence, and keeps four heat ledgers plus numerical projection work.
The initial focused run caught a tuple-versus-array absolute-value error; it was
fixed before any passing result was recorded.

Four focused tests now cover free/static recovery, capacity drop, asymmetric
slip, energy and momentum, half-step agreement, a bracketed synchronization
event, and one-segment recovery of the existing rigid-person hybrid trajectory.
The full experimental regression passes **253 tests** with unchanged sources
in `work/r26-articulated-hybrid-regression-v1`. This does not yet join the two
receiver events, strict articulated-twin restart, or full lifecycle inputs.

The separate saved-sample body-motion audit explicitly distinguishes a temporary
quiet interval from quiet motion at the final time. The aligned 1 s case has
the former, not the latter, and no controller hold. A body-only quiet interval
does not mean the entire mechanism is holding.
