# Common carrier-translation/contact precursor

Status: new experimental D1 substep of R13. Not the R13 integration seal.

The fixed-cylinder dry-contact reference now has a separate dense counterpart
that simultaneously solves every free cable-node velocity, three carrier
translation velocities, the axial rotor speed and all contact impulses.
Normal/contact forces act equally and oppositely on the cable and carrier.
The normal potential uses cable coordinates relative to the carrier, so its
discrete work includes carrier movement rather than treating the guide as a
stationary source of work. Carrier mass is explicit and owned once.

The same Coulomb impulses supply cable force, carrier force and shaft torque.
External node forces, carrier force and shaft torque have an explicit work
ledger. Numerical kinetic loss includes the carrier's velocity change and
is separate from friction work. World-fixed nodes and optionally fixed
carrier translation have explicitly reported constraint impulses.

Carrier orientation is **prescribed**, not dynamically stabilized. The
required orientation-constraint impulse is reported, including the transverse
contact moment; it is not hidden or claimed to come from a real harness.
The shaft torque is an external input, not yet a motor/gear/housing model.
Thus this is not free rigid-body rotation, an articulated person, a supported
wall configuration or a tail-drive/storage join.

Initial checks pass the fixed-carrier limit against the existing reference,
common linear momentum and energy balance, nonzero carrier response,
Galilean covariance, external force, exact replay, immutable input ownership,
invalid constraints and deadline failure. Five focused tests pass initially.
The expanded seven-test suite also passes uniform-gravity relative-motion
equivalence and successive coupled-motion timestep refinement, with decreasing
explicit numerical loss and retained force/work residual checks.

The dense reference is limited to 2–64 nodes. A banded implementation now
passes full local/global finite-difference checks and dense-solution agreement
with free/fixed carrier translation and free/pinned cable nodes. Its global
reaction rows are reconstructed from local unprojected momentum and per-edge
rotor contributions, not extracted from aliased global colored differences.
The expanded nine-test suite passes. A six-turn runtime campaign remains open.
Its local force model and prescribed
orientation boundary must be retained in comparisons. Arbitrary carrier
orientation/rotation, common rotor inertias and body joints, finite material
inventory, real drivetrain and supported motion remain separate required joins.
