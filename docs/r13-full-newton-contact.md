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

## Initial six-turn outcome and structured linear solve

The initial two-millisecond campaign fails its 180 s budget for both meshes.
The 32-mesh case completes the first millisecond with shaft speed
0.0374506609 rad/s and accepted internal progress to approximately 1.092 ms.
The 64-mesh case has no completed macro, although diagnostics show internally
accepted progress to approximately 0.495 ms. Neither is a successful complete
or restarted trajectory.

A further implementation generalizes the bordered factorization to three
stages: 18 rope states per node and 12 shaft/ledger border states. It rejects
couplings outside the declared neighboring-node structure. Fourteen focused
tests now pass in `r13-full-stage-band-focused-v2`, including a stage-specific
physical-root comparison and real/complex scaled-matrix comparisons.

The initial matrix test failed an over-stringent componentwise forward-error
requirement on an unscaled mixed-unit matrix. An independent diagnostic gave
condition number 1.455e12, relative infinity-norm solution difference 8.03e-10,
and componentwise backward error 3.21e-10. Dimensioned scaling reduced the
tested condition number to 2.87e4 and the scaled comparison error to 7.73e-13.
The corrected test verifies the conditioning and independent forward agreement
in scaled coordinates; the original failed report is retained. This does not
prove all future physical matrices are well conditioned.

Full Newton already scales its equations by their dimensioned local tolerances.
The new structured path is optional and still needs full-trajectory accuracy
and runtime evidence. Its initial campaign is not yet complete.
