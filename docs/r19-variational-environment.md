# Editable attachment force ports

The rotating reference now supports explicit world, upper-body, lower-body and
projectile attachment points. A passive axial spring/damper maps its physical
endpoint forces through the same generalized-coordinate Jacobians used by the
mechanics. Compression-only springs can represent a toy launcher; tension-only
springs can represent a preliminary strap; bilateral springs can represent an
ideal compliant receiver fixture. These labels do not validate a real launcher,
harness or receiver.

Potential energy is separate from mechanical energy and environmental heat is
integrated in the shared electrical/mechanical stages. Friction mode selection
and capacity detection include environmental forces. Internal endpoint pairs
produce equal/opposite forces and the corresponding moments automatically.

Five tests check attachment Jacobians, force/potential/passivity consistency,
launch recoil and energy/momentum, environmental influence on brake selection,
and invalid input rejection. The initial central-difference gradient oracle had
roundoff error of 6.87e-8 at its 1e-6 increment; a fourth-order stencil at 1e-4
passes the unchanged seven-decimal-place gate. No force tolerance was relaxed.
Combined evidence: `work/r13-variational-tests-v8`.

Missing at this checkpoint: geometric capture/latch events, finite receiver
strength, collision, chassis/person separation, anatomical harness contact and
full-duty trajectories. No full R19 or R14 acceptance is claimed.
