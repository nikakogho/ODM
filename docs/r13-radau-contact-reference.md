# Fully coupled stiff contact reference (experimental)

This alternative evolves rope positions/velocities, a fixed-axis shaft angle
and spin, and separate friction-heat/external-work states in one continuous
system. It uses the same tension-only axial and cylinder-normal potentials,
plus the declared smooth Coulomb approximation. It does not use split impulses
or an energy correction. Numerical energy error must remain within the audit
gate; numerical damping must not be counted as physical heat.

The analytic sparse Jacobian includes geometry-dependent contact weight,
normal, shaft arm, pressure, tangential relative velocity and heat derivatives.
Four focused tests pass in `r13-radau-focused-v2`: instantaneous power balance,
all state-Jacobian columns against independent perturbations, exact free-rotor
macro-boundary restart/energy, and invalid input/fixed-velocity rejection.

Each declared macro interval starts a fresh Radau solve from owned physical
state. This supports deterministic restart at those boundaries. It does not
claim restart within an unfinished internal adaptive step or equivalence across
changed macro schedules; those require additional gates. No internal solver
history is silently treated as physical state.

The carrier is fixed and the surface remains an infinite cylinder. Finite
inventory, bending/self-contact, moving articulated support, drivetrain and
electrical joins are not present. Regularization, tolerance, macro-step and
spatial refinement must all be checked before considering adoption. The
accepted supported-body runtime is unchanged.
