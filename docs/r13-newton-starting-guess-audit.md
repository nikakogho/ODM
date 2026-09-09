# R13: rejected Newton starts are not physical failures

R13 remains open. The endpoint-Coulomb solver is an experimental fixed-carrier
reference, not the integrated supported-body runtime.

The consistent contact Jacobian did not alone resolve the 128-element campaign:
both 5 and 2.5 microsecond runs rejected a Newton line search before completing
the 10 millisecond pulse. These outcomes remain failures, not completed traces.

Reconstructing the next step from the 5 microsecond run's last accepted state
with a cold impulse guess converged to a residual of 7.0042e-12 m/s and energy
defect -9.4116e-17 J. The old report did not save its prior impulse guess, so this
is deliberately not described as exact reproduction of the rejected search.
Evidence: `simulation/results/r13-failed-step-witness/diagnostic.json`.

## Implemented response

- Numerical failures now retain the iterate, residual vector, largest residual
  index, Newton correction and linear-solve residual where available.
- A failed warm-start banded Newton search can retry from zero contact impulses.
  It retains the same physical input state, timestep, equations, root tolerance,
  total evaluation budget and wall-clock deadline.
- Rejected starts are saved separately from the accepted physical result.
- Pulse reports now retain the final impulse guess for subsequent diagnostics.
- No material damping, altered friction coefficient or tolerance relaxation is
  introduced by this retry.

Twenty focused tests pass with exact declared test coverage and unchanged
source files (`r13-cold-retry-focused`). They include an injected failed warm
start, ownership of diagnostic arrays, direct Jacobian checks, contact limits
and the pulse driver. The new 128-element campaign is still running; neither
that campaign nor the complete latest-source regression is claimed passed.

## Remaining checks

Full forward/restart completion; temporal, spatial and root-tolerance refinement;
comparison with independent references; practical runtime; and all R13 common
body, finite storage, drivetrain and supported-motion integration gates remain
separate obligations. One recovered step does not establish any of those.
