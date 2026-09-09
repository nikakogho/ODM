# Stage-specific Newton contact experiment

The continuous contact model has a correct local analytic Jacobian in the
retained derivative tests, but its taut/slack and sticking/sliding transitions
remain difficult for a common-tangent modified Newton iteration. This is a
solver hypothesis, not a proven complete explanation of the stalls.

The experimental alternative uses the three-stage, fifth-order Radau IIA
tableau and solves all three stage increments together. Each stage has its own
physical Jacobian. Sparse, scaled Newton equations and a residual line search
replace the common-tangent iteration; the force law, inertia and heat law are
unchanged. It uses step doubling, with the fifth-order Richardson divisor 31,
to estimate endpoint integration error. Independent tolerance/mesh/macro-clock
and energy checks remain required; the estimator is not a global error proof.

Eight focused tests pass in `r13-full-newton-focused-v2`: exact stiff linear
collocation stages, nonlinear comparison with an independent Radau reference,
refinement, free-rotor energy and exact macro-boundary restart, deadline/input
ownership, observational progress callbacks and the prior dimensioned-tolerance
contract. This is not a successful six-turn contact result yet.

Progress callbacks expose accepted internal time and work counts. Their
diagnostics are separate from completed macro states: a failed macro must not
be called complete because it has an internally accepted prefix. Callbacks
receive only scalar diagnostics and are tested not to change results.

The fixed carrier, missing supported-body/drivetrain join and provisional
material/geometry boundaries are unchanged. No physical material damping or
unexplained energy correction is introduced.
