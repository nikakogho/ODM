# R30: geometry and fresh-state integration contract

The editable receiver JSON is a model parser, not a general scenario builder.
The present receiver runners reconstruct the reference through
`supported_carrier_person.initial`, which fixes 120 kg person, 40 kg equipment,
two segments, centered vertical cable and fitted strap preloads. Several audit
and controller paths call that same fixture. A new JSON alone cannot qualify
arbitrary dimensions, masses, layouts or initial poses.

## Stable next substeps

These refine R30 without renumbering the overall R01-R40 programme. None is
declared complete by this contract.

Implementation update: R30.g1's pure checks are implemented and tested.
R30.g2 has a strict component-layout input/calculation path but no selected
parts layout. R30.g3.a's explicit fresh-state constructor and actual-model
initial audit are implemented; R30.g3.b has a bounded 2 ms time-continuation
gate and R30.g3.c has a source-bound separate-process restart witness.
These do not complete general time-continuation qualification.
R30.g3.b now also has a 5 ms 16/32-cell endpoint refinement witness.
R30.g3.d is the longer sampled explicit-input trace gate, retaining accepted
solver-state geometry and interval diagnostics; its work is documented in
[the trace report](r30-explicit-sampled-trace.md).
See [mass properties](r30-equipment-inertia-audit.md),
[layout inputs](r30-component-layout-inputs.md) and
[initial state](r30-explicit-initial-state.md). R30.g4-g5 remain open. The
[R30.g4.a-e execution contract](r30-equilibrium-initialization-next.md) names
the next residual, bounded-solve and controller-handoff substeps.

| ID | Deliverable | Required evidence |
|---|---|---|
| R30.g1 | Pure mass-property and envelope checks | Uniform-box and point-mass oracles, parallel-axis translation, rotation covariance, invalid/nonphysical tensor rejection, explicit necessary-only envelope bounds. |
| R30.g2 | Provisional component-layout document | Separate bought/published/assumed data, total mass and COM, full assembled inertia, explicit frame conventions and rotor accounting; no fabricated vendor dimensions. |
| R30.g3 | Fresh-state initializer | Read explicit poses, cable material state, strap rest lengths and electrical state; preserve measured fields, check closure and constraints, expose residual acceleration rather than claiming equilibrium. |
| R30.g4 | Equilibrium and controller initialization | Optional bounded solve with explicit free variables and feasibility residuals. Underconstrained or impossible layouts refuse; no hidden changes to measured strap lengths, anchor positions or masses. |
| R30.g5 | End-to-end parameter sensitivity | Fresh source-bound runs for multiple masses, inertias and harness positions, including off-axis moments; refinement and energy/force audits; record failures without retroactively changing the baseline. |

## Frames and mass bookkeeping

For a component mass m, local COM inertia J, proper rotation R and COM r in
the chosen assembly frame, accumulate mass M and COM c = sum(m r)/M. The
assembly COM tensor is sum(R J R^T + m[(d.d) identity - d d^T]), d = r-c.
Use explicit SI units. Do not treat radii of gyration as physical dimensions.

A rigid-body COM inertia must be symmetric and positive semidefinite and
obey the principal-moment triangle inequalities. Equivalently the second
moment tensor C = trace(J)/2 identity - J must be positive semidefinite.
These checks do not establish manufacturability or structural strength.

The current equipment mass implementation places dry mass at the body origin
and accepts three diagonal dry-inertia entries. It adds separate axial
motor/gear/drum terms and transported rope inertia. Consequently:

- A shifted dry COM requires corresponding translation-rotation coupling or a
  consistent new body frame and transformed attachments; dropping the offset
  is not a valid conversion.
- A composite tensor with off-diagonal entries cannot simply be reduced to its
  diagonal. Either support the full tensor or consistently rotate the entire
  geometry and initial state into principal axes.
- An assembled locked-rotor inertia must not be copied wholesale into dry
  inertia and then have the same axial rotor terms added again. The component
  inventory must specify which contributions each model term owns.

## Initialization tests, not just parser tests

Required cases include no-change baseline recovery; translated/rotated frames;
120 kg person with independently changed equipment mass; asymmetric harness;
slack and taut straps; impossible simultaneous cable/attachment geometry;
positive but nonphysical inertia; COM outside a claimed envelope; nonfinite or
unit-invalid inputs; and exact source-bound replay of every accepted initial
state. A non-equilibrium launch or transient may be accepted explicitly, but
must not be labeled a static supported start.

Source references: `scripts/carrier_material_port.py`,
`scripts/supported_carrier_person.py`, `scripts/ideal_supported_inventory.py`,
`scripts/motor_hold_reference.py`, `scripts/run_supported_flux_reference.py`,
`scripts/run_receiver_tracking.py`, `scripts/run_receiver_settling_probe.py`,
`scripts/run_receiver_moving_brake.py`, and `scripts/audit_receiver_brake.py`.

The geometry-consistency checks and provisional scenarios are computer work.
Hardware measurement is later calibration evidence, not an excuse to stop here.
