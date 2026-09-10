# Explicit articulated person reference

`scripts/articulated_body.py` accepts a rooted tree of up to 16 segments, each
with mass, principal inertia, parent/child joint offsets, and optional passive
joint stiffness/damping. Segment orientations are independent 3D coordinates;
joint positions and velocities coincide exactly by construction.

The 40 kg / 80 kg two-segment tests total 120 kg. That split is a **numerical
fixture**, not a population-derived anatomical estimate. No de Leva or NASA
numeric table has been imported. The source requirements are documented in
`r19-body-data-source-boundary.md`.

Six focused tests pass: spatial joint and attachment Jacobians, nonduplicated
mass, power and passive damping, invalid topology/inertia/chart rejection,
uniform free fall, and dynamic energy/momentum with timestep refinement.

This standalone body tree is not yet joined to the running winding/harness
scene. It has no tissue contact, anatomical limits, muscles or pressure model.
It provides the parameterized kinematics and equations needed for that join,
without identifying a rigid 120 kg point body as a detailed human model.
