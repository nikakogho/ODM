# R30 editable articulated input substep

`scripts/articulated_model_inputs.py` provides a strict JSON roundtrip for the
current articulated actual-current model. The runner accepts `--inputs` and
retains the input document and its digest beside the fully instantiated model.
Changing inputs causes a fresh simulation; no prior animation is relabeled.

The included file `work/r30-articulated-input-v1/model.json` is explicitly
**assumed synthetic input**, not measured equipment or anthropometry. Its
provenance does not promote any user-supplied `measured` label into independent
verification. The parser checks structure and physical-domain constraints,
not the truth of a measurement or the suitability of parts for human use.

Editable quantities include cable/drum geometry and material values; chassis
mass/inertia and ports; variable-count body segments, joints and gravity;
straight/routed strap points, rest lengths and stiffness/damping; body contact
shapes/planes/reporting areas; environmental laws/springs; and the electrical
drive model. All fields are explicit. Numeric quantities use SI units and
angles use radians. In particular:

| Quantity | Units |
|---|---|
| positions, radii, rest lengths, widths, offsets | m |
| masses / principal inertias | kg / kg m² |
| gravity | m/s² |
| axial strap/contact stiffness / damping | N/m / N s/m |
| joint stiffness / damping | N m/rad / N m s/rad |
| strain viscosity | N s |
| bending rigidity | N m² |
| reporting area | m² |

Parent/segment indices are dimensionless integers. Electrical field units
retain the existing R30/component definitions; this substep does not replace
the component manufacturing/measurement dossier.

Missing/unknown fields, duplicate JSON keys, nonfinite values, numeric booleans,
invalid body trees and inconsistent duplicated cable/environment models are
rejected. No physical default is silently filled from a template: templates
specify types and every dataclass field must be present. Three new tests cover
roundtrip with changing segment count, contacts/routing and invalid inputs.
The source-frozen suite passes **183 tests** without failures/errors/skips in
101.87 s (`work/r30-articulated-input-regression-v1`). A real CLI run consuming
the file completes with unchanged sources and 4.66e-9 J maximum energy error
(`work/r30-articulated-input-cli-v1`).

Run from the repository root:

```powershell
.venv-r39-check/Scripts/python.exe -m scripts.articulated_model_inputs --output work/my-model.json
.venv-r39-check/Scripts/python.exe scripts/run_articulated_receiver_campaign.py --inputs work/my-model.json --output work/my-run
```

R30 is not closed: receiver/initial-condition/command configuration still uses
the bounded runner fixture, the unified dual-line schema and parameter editor
are unfinished, uncertainty is section-level provenance rather than a complete
per-parameter distribution contract, and empirical calibration is separate.

## Complete bounded scenario document

The subsequent `articulated-scenario-v1` contract adds explicit receiver,
complete initial articulated/circuit state, ordered command schedule, duration,
outer step and provenance for those fields. `simulate_articulated_scenario.py`
honors command boundaries on the physical clock and saves full restart/state
and failure evidence. This removes the hard-coded receiver/initial-state/
command limitation for this bounded branch; the other R30 limitations above
remain open. A completed run still does not mean useful retrieval or safety.

```powershell
.venv-r39-check/Scripts/python.exe -m scripts.articulated_scenario_inputs --output work/my-scenario.json
.venv-r39-check/Scripts/python.exe scripts/simulate_articulated_scenario.py work/my-scenario.json --output work/my-scenario-run
```

Two new scenario tests check the complete pose/command roundtrip and reject
missing state, bad schedules, invalid intervals and missing provenance. The
source-frozen combined suite passes **202 tests**, zero failures/errors/skips
(`work/r30-articulated-scenario-regression-v1`). The exported scenario actually
runs through the file-driven CLI in 400 outer steps, with unchanged sources and
4.66e-9 J maximum energy error (`work/r30-articulated-scenario-run-v1`). Its
40 ms soft, synthetic, zero-gravity scope remains explicit in the data.

A separate focused gravity-equivalence test also passes: adding uniform
gravity to the free articulated 120 kg person plus equipment translates the
whole solution by the expected free-fall displacement/velocity without
inventing internal electrical or strap effects. This verifies a symmetry of
the equations, not supported lifting or human-body fidelity.
