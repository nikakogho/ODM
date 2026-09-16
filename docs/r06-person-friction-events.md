# R06 brake/clutch events with an articulated person

The previous fixed-friction-phase implementation assumed the final two state
coordinates were clutch/brake heat. That assumption is false after appending
person coordinates, velocities and body/strap heat. Reusing it unchanged would
corrupt body state. The new explicit-layout phase validates the two heat slots
against the actual-current drivetrain prefix and leaves person state intact.

Three phase tests pass: exact old-layout derivative/force parity across 12
states, agreement with actual Coulomb selection with the person attached,
non-mutation and heat ownership, and rejection/probing of capacity crossings.
Three event tests also pass (119.90 s): exact old-layout event/state parity,
separate-person brake arrest with a second solver/half step, and invalid input
rejection. These are bounded software checks, not full supported stopping.

The first-event solver retains the actual continuous state, original physical
heat ownership, signed numerical cable defect, fixed friction mode and event
identity. It uses the existing exact carrier lock map. It returns at the first
zero-slip or capacity root; it does not hide a mode switch or project real slip
away. Geometric closure is measured on accepted solver states, not on numerical
Jacobian perturbations.

The full-stiffness supported-person campaign `work/r06-person-brake-event-v1`
starts from a **fresh, explicitly perturbed reference**: 1 mm/s payout, motor and
gear exactly synchronous with that payout, otherwise the supported 120+40 kg
fixture. A 150 N m assumed brake is applied instantaneously. It compares 8/16
cells and 16-cell temporal refinement over a maximum 5 ms. This is not a saved
lift-to-stop continuation, a finite-actuator model, or fall-arrest certification.
The campaign was running when this protocol was recorded.
