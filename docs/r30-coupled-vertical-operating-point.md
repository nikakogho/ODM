# R30.g4: coupled vertical operating-point checkpoint

The gravity-face correction now has an explicit adapter into the actual
rotating cable/current, articulated-person, harness and compliant-receiver
RHS. `vertical_receiver_candidate.py` injects dependencies locally and does
not modify module globals or the default backend. It refuses a configuration
that would silently bypass the correction through the scalar-flux slot.
All vertical/taut domain restrictions of the candidate still apply.

## Coupled checks

The five adapter tests check corrected cable residuals, unchanged source
state and default operator, unsupported-domain refusal, total linear momentum
rate against gravity plus receiver force, and the full accounted-energy rate
against an independent centered derivative of stored energy. Symmetric energy
probes use positive heat offsets rather than invalid negative heat histories.
These are instantaneous checks, not a trajectory or event qualification.

The old preload remains unbalanced under corrected endpoint forces. Its
receiver and drivetrain residuals are retained; no hidden preload reset is
performed by the adapter.

## Declared bounded initialization

`vertical_hold_initializer.py` adjusts exactly five fresh-input variables:

1. A shared vertical translation of equipment, terminal and person root.
2. Winding-current state.
3. DC-bus voltage.
4. Motor angle, changing the motor/gear elastic preload while gear angle stays fixed.
5. Held duty command.

All model parameters, anchor location, harness geometry/rest lengths, cable
fields, other pose coordinates, velocities, chemical state and heat ledgers
remain fixed. Edited fields must be explicitly assumed, not measured or
published. Moving states are refused: this is not a continuation-reset tool.

Bounds in `simulation/configs/vertical-hold-bounds.json` are explicit scenario
choices (including the +/-100 A proxy bound), not hardware ratings. The solver
reports its residual scaling and scaled Jacobian singular values/rank. A
successful solver return is insufficient: the complete dimensioned hold audit,
fixed-coordinate comparison, physical-domain/closure roundtrip and expected
clutch-supported mode must also pass. Heat and battery chemical-state rates
remain nonzero, as a powered instantaneous operating point requires.

## Receipts

- `work/r30-vertical-receiver-tests-v1`: 15 focused tests pass.
- `work/r30-vertical-hold-tests-v1`: nine adapter/initializer tests pass.
- `work/r30-vertical-hold-tests-v2`: 20 focused tests pass, including insufficient
  translation range, asymmetric harness load, measured/moving input and invalid
  bounds/budget rejection. Counts overlap; these are not 44 distinct tests.
- `work/r30-vertical-hold-16-v1` and `work/r30-vertical-hold-32-v1`: both actual
  fresh-input solves meet every declared hold target in 19 RHS evaluations,
  with unchanged model/source files and full scaled rank five. The 32-cell
  input is separately retained in `work/r30-reference-32-input-v1`.

At 16 cells, equipment translation acceleration falls to 6.42e-12 m/s2,
terminal acceleration to 1.87e-11 m/s2, and maximum cable-cell acceleration is
2.58e-7 m/s2 (within the declared 1e-6 target). Closure is zero in the stored
audit. The shared translation is approximately -4.60e-8 m. This very small
correction is numerical consistency in an assumed model, **not** real-world
dimensional precision or evidence that tolerances can be manufactured that way.

The output `candidate-initial.json` files belong to the explicit
`vertical-gravity-receiver-candidate-v1` backend named in their reports. They
are fresh inputs, not checkpoints; loading them into the default flux does
not preserve this operating-point qualification.

## What remains

This completes bounded vertical examples of R30.g4.b-c and part of g4.d,
not the general parent gate. General 3D/slack reconstruction, coupled elapsed
motion/events, arbitrary layouts, and controller handoff (g4.e) remain open.
An implicit solver's legitimate transverse Jacobian probes are outside this
strict vertical candidate's domain; it cannot simply replace the general RHS.
The older 766-test full regression predates these additions. Production
physics/default policy and prior saved reference artifacts remain unchanged.

## Actual continuation probe and retained refusal

`work/r30-vertical-receiver-continuation-probe-v1` attempts 50 microseconds of
the full-state candidate using the accepted 16-cell input. DOP853 completes
at 1 us maximum steps and 1e-8 tolerance. Radau refuses with
`Vertical endpoint/material velocities required`: its legitimate transverse
Jacobian perturbations leave the strict vertical candidate domain. This is a
domain limitation, not evidence that the physical equilibrium is unstable.

The refusal is retained and `trajectory_qualified` remains false. One explicit
run is not temporal/solver/event qualification. No transverse coordinates are
clamped or hidden to make the implicit solver pass. A dedicated regression
test checks transverse equipment, hook and cable-velocity probe refusal.
Generalized reconstruction/backend qualification is the next prerequisite
for using this correction with the normal full-state implicit workflow.

`work/r30-vertical-hold-tests-v3` records 21 focused tests passing with frozen
sources, including the transverse-probe refusal. This is not a full regression.
