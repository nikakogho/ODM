# R30 winding/drive physical-input contract

Verified parameter-mapping substep, not final R30 and not dynamic integration.
The editable reference is `simulation/scenarios/r30_winding_reference.json`.
It supplies every accepted field explicitly; unknown/missing fields and
duplicate JSON keys are rejected. All numbers are SI: metres, kilograms,
seconds, radians, newtons, newton-metres, amperes, volts and derived SI units.
For example, an 80 mm drum width is entered as 0.08, not 80. There is no
implicit unit conversion. Provenance is mandatory for each input section;
writing "measured" does not confer physical validation.

## One physical inertia, consistent derived models

The file declares the physical motor axial inertia, gear-output inertia and
gear ratio. The winding benchmark's reduced drive inertia is derived as

`J_drive_at_output = J_motor * ratio**2 + J_gear_output`.

The electrical/gear model receives the separate physical inertias and the
same ratio. The derived reflected inertia and circuit motor inertia cannot
be independently overridden in the JSON. Changing the ratio rebuilds both
descriptions. These remain two benchmark descriptions, **not two copies of
the motor to be advanced simultaneously**. When dynamically joining the full
motor/gear model, the transfer coordinate must own only its actual physical
output rotor; it must not retain the reduced reflected motor contribution.

The reference uses provisional motor inertia 0.0002 kg m², gear-output inertia
0.0088 kg m² and ratio 16, giving approximately 0.06 kg m² at the output.
Ratio 24 changes the derived value to 0.124 kg m² without changing the physical
rotors. This is not a justification for treating a gearbox choice as inertia-free.

## Geometric sanity checks

For a rotor contained within radius R, axial inertia cannot exceed total
assembly mass times R². The contract applies this conservative bound to the
motor and drum hardware. It does not infer their actual inertia from mass.
The reference motor envelope is provisional 1.4 kg and 31.5 mm outer radius,
consistent with the nominal family dimensions already recorded in the R31
audit; the purchased variant still needs confirmation.

This catches an important mismatch: the standalone R08 circuit benchmark's
generic 0.002 kg m² inertia cannot represent the bare motor inside that
envelope (upper bound approximately 0.001389 kg m²). Its historical numerical
tests remain valid as generic tests, but that value is **not** adopted as the
machine's motor inertia. The new shared input file maps 0.0002 explicitly.

Likewise, the winding screen's 0.006 kg m² high-inertia counterexample needs
enough declared hardware mass/radius; it cannot silently retain the reference
0.8 kg hardware envelope. Capacity, winding geometry, electrical domains and
controller fields also pass their existing component validators.

## Usage and evidence

```powershell
.venv-r39-check/Scripts/python.exe simulation/scripts/check_r30_winding_inputs.py --config simulation/scenarios/r30_winding_reference.json --output simulation/results/my-winding-input-check
```

The output contains both fully derived models, raw-file and semantic input
hashes, and a source manifest. It refuses to overwrite an existing output.
58 dependency-focused tests pass, including 500 randomized physical versus
reflected kinetic-energy identities, parameter propagation, invalid inertias,
strict parsing, provenance and unchanged caller inputs. Evidence is in
`simulation/results/r30-winding-inputs-v1/` and `r30-winding-tests-v1/`.

This file describes the fixed-fixture 100 N benchmark, not the full person,
equipment, harness, receiver and two-line input contract. It does not select
commercial parts or validate the provisional resistance, inductance, friction,
thermal parameters, rope properties or manufacturing tolerances.
