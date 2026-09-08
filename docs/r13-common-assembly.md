# R13.d — common material, rotor and articulated-body force balance

The closed material reference now exposes the unprojected generalized force
balance and storage-constraint acceleration target. The world-coordinate layer
transforms both consistently. This allows new constraints to be included before
guide pressure and friction are solved, not applied as an after-the-fact force.

The common assembly adds explicit relative rotors, their carrier cross-inertia
and gyroscopic terms, a lower rigid body, and the existing articulated-joint
elastic/damping law. Storage and body-joint constraints are solved together.
Pressure-dependent Coulomb modes use this common acceleration. A support
constraint test verifies that holding the carrier changes the material response
and computed pressure.

## Ownership and boundaries

- Carrier base mass includes hardware translational mass once; added axial
  rotor inertia is excluded from the base tensor and added exactly once.
- Relative rotor torque is applied once. Housing reaction follows from the
  coupled inertia; a second opposite torque would double count it.
- The material carrier is currently the upper-body COM frame. Actual arbitrary
  guide mounting and the final supported layout still need integration.
- Joint stabilization power is reported as constraint work, not heat. Joint
  damping and friction dissipation are separate physical outputs.
- Dependent constraint rows are rejected with an explicit numerical diagnostic;
  they are not silently dropped or interpreted as physical infeasibility.
- This is an instantaneous force kernel, not the complete shared-clock
  drivetrain/body trajectory or a 120 kg ascent qualification.

## Validation

Nine new tests pass: standalone-material reconstruction, 100 randomized
comparisons with the independent rotor/carrier solver, twelve comparisons with
the existing articulated-body kernel, pressure feedback under support, common
traction equivalence, body/rotor/material power identities and rejection of
inconsistent inertia ownership. All **36 focused dependency tests** pass with
unchanged sources (32.8 seconds). All seven gates of the 100-case seeded
assembly campaign pass (28.2 seconds): power/force/constraint residual budgets,
positive inertia, nonnegative heat, complete runs and unchanged sources.
Evidence: `simulation/results/r13d-common-assembly/`.

The immediately preceding full regression passed 956 tests before this new
assembly extension. That historical full result must not be relabeled as full
coverage of these additional modules.
