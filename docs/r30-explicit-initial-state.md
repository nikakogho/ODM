# R30.g3.a: explicit fresh state and actual-model initial audit

The new constructor does not call the old supported fixture or refit strap
rest lengths. It reads the chosen model plus explicit equipment coordinates/
rates, terminal position/velocity, cable gradients/material velocities,
current, voltages, heat ledgers and articulated person coordinates/rates.
Array sizes follow cable-cell and body-segment counts from the model.

The format is `fresh-receiver-state-v1`, with SI units, per-field provenance
and an explicit initial command/topology. It checks numeric types, shapes,
rotation charts, cable closure, electrical domains and nonnegative heat.
The constructor does **not** solve equilibrium, select a control policy or
advance time. Neither a schema pass nor `audit_completed` means safe support.

`describe` is a lossless physical-state representation, not a restart format.
It omits clock, event history, controller state and numerical ledgers. It must
never be used to reset an evolved run to time zero. The provided exporter
reads only the original `initial` array, requires the exact original model,
and refuses existing outputs. It calculates a current-balance duty using the
present circuit's reciprocal `kt` coefficient, not a measured motor model.

## Reproduce the existing original state as explicit inputs

```powershell
.venv-r39-check/Scripts/python.exe scripts/export_receiver_initial_reference.py `
  --design work/r30-receiver-design-v1/design.json `
  --origin work/r24-person-receiver-stop-v1/16-1e-08.json `
  --output work/my-fresh-inputs
.venv-r39-check/Scripts/python.exe scripts/audit_receiver_initial_state.py `
  --design work/r30-receiver-design-v1/design.json `
  --input work/my-fresh-inputs/initial.json `
  --output work/my-fresh-audit
```

The saved example is `work/r30-explicit-initial-reference-v1/initial.json`.
All 152 physical values exactly match the original initial state. The actual
physics RHS audit at `work/r30-explicit-initial-audit-v1` gives zero initial
current derivative, approximately zero person acceleration, and equipment
vertical acceleration **0.000113936 m/s2**. That small residual is exposed,
not silently declared exact hydrostatic balance or fitted away.

## Parameter and pose sanity probes

`work/r30-initial-parameter-checks-v3` passes ten checks across seven fresh
instantaneous cases, with unchanged sources. This campaign intentionally uses
the centered stationary 40 kg reference; the lower-level constructor is not
restricted to that fixture. Strap models and supplied preloads stay unchanged.

- Reducing equipment mass to 35 kg while retaining its old cable/strap preload
  produces **1.387291 m/s2 upward equipment acceleration**. An independent
  force/mass balance including the stored rope reproduces it. Changing mass
  without re-equilibration really changes the initial motion.
- Shifting the person 0.05 m sideways rotates the person but produces almost
  zero equipment angular acceleration: the two identical strap forces cancel
  their moments about the equipment origin. This is a useful negative control.
- Tilting the equipment with rotation vector (0.04, 0, 0.05) rad excites its
  angular response. World angular acceleration is approximately
  (0.798699, 0.041667, -1.915710) rad/s2 for dry inertia (10,15,10), versus
  (5.339333, -0.162500, -7.997583) rad/s2 for (1.5,1.5,2.4) kg m2.
  Coordinate accelerations are retained separately; they are not mislabeled
  as world angular acceleration. Initial equipment angular rates are zero.

The smaller tensor is an explicit sensitivity assumption, not a selected
package or a solved rotor/structure mass inventory. This is an instantaneous
response, not elapsed motion, a stable controller, a passed stop or physical
validation. R30.g4 equilibrium/control and R30.g5 dynamic sensitivity remain.

Retained V1 fails two gates because it incorrectly expected a lateral person
shift to excite equipment rotation. V2 adds a genuinely tilted equipment case
and passes nine checks. V3 adds an independent mass-balance check and explicit
world angular acceleration. These are not retroactive changes to V1 results.

## Verification and implementation corrections

The first 38-test selected receipt covers state construction, layouts and
mass properties. The next 39-test receipt adds the real initial exporter.
Tests include exact reference recovery, no mutable input aliases, changed
mass/inertia, one-segment sizing, translated and rotated geometry, nonzero
rates without an equilibrium claim, closure/domain refusal and strict command/
provenance parsing. The later combined CLI/replay receipt also executes the
actual-model initial audit and checks immutable output behavior.
That receipt, `work/r30-initial-cli-selected-v1`, passes all 44 tests with
zero failures/errors/skips and unchanged sources in 22.327 s. The separate
717-test full pass predates this input/initialization implementation; it is
not being presented as a full regression of these later changes.

During development a translated-test fixture supplied NumPy scalar types to
the strict existing receiver model; it now converts those to native floats.
The exporter initially referenced a nonexistent `ke` attribute; the actual
circuit uses reciprocal `kt` for both ports. The real subprocess test now
exercises that code path. Neither correction changed the physical model.

This completes the bounded construction/audit substep R30.g3.a. The subsequent
[R30.g3.b short-motion gate](r30-explicit-short-trajectory.md),
[R30.g3.c restart](r30-explicit-restart.md), and
[5 ms endpoint mesh audit](r30-explicit-mesh-refinement.md) now pass their
documented bounded cases without rebuilding the old supported fixture.
A general equilibrium solver and arbitrary-layout controller are not
implemented here; the old controller/audit paths are not all converted.
