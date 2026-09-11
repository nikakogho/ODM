# R24 configured load-path investigation

This is a software checkpoint, not closure of the parent lifecycle gate.

`scripts/run_configured_rigid_lifecycle.py` accepts a complete SI JSON document:
mechanics, environment, receiver, initial state, controller parameters and period,
adaptive tolerances, duration, timestep scale, provenance and an explicitly named
elastic or constitutive traction observation. Unknown fields, nonfinite values,
duplicate keys and nonzero initial time are rejected. Continuation is not silently
treated as a fresh initial condition.

The unchanged-geometry 20 ms input reproduces the complete prior final state,
supervisor state and energy reference exactly. The parity assessment also checks
physical inputs and common source hashes. The full experimental regression in
`work/r24-configured-observer-regression-v1` passes 246 tests without skips or
source changes. The parity run predates additional body-motion telemetry; its
original runner hash is retained rather than relabeled.

## Changed geometry, separately labeled

The provisional alternative puts the outlet on the chassis origin, the person
centre 0.3 m behind it, and four symmetric straps at y=+/-0.15 m, z=+/-0.2 m.
The nominal initial traction line passes through the supported person centre.
These are editable assumptions, not measured dimensions or a hardware choice.

The case also selects constitutive traction observation. Consequently it is not
an isolated geometry ablation; attribution requires matching observation settings.
The current observation affects quiet/hold logic, not the pre-capture command.

`work/r24-aligned-traction-v1/run` completed 1 s in 453.94 s wall time, with
33,720 accepted outer steps and maximum accounted-energy error 2.7474e-8 J.
It released arrest at 0.615 s and **did not reach hold**. A four-second run is
underway. Low numerical energy error is not evidence of successful control.

## Remaining checks

- Whole-body hold must include angular and translational motion, not only reel
  speed and cable traction. The legacy controller does not enforce this.
- Independently reproduce the sixteen-cell sideways-motion growth before deciding
  whether the mesh discrepancy is numerical or a model instability.
- Compare geometry and observation settings independently before claiming cause.
- These zero-gravity, soft-cable tests do not qualify full-weight operation.
