# R30.g2 input groundwork: explicit component mass layouts

This is the input/calculation path for provisional component layouts, **not**
a selected bill of materials or a dynamics initializer. The example contains
two synthetic blocks, not stand-ins with fabricated Flipsky specifications.

Edit `simulation/configs/component-layout-example.json` or create a new file.
The format requires explicit kg/m/radian units, component names, mass, COM
position in assembly axes, and a proper local-to-assembly rotation matrix.
Inertia is either an explicit local COM tensor or a uniform-density box
derived from full dimensions. The latter must remain marked **assumed** even
when outside dimensions are known: dimensional measurement alone does not
measure the internal mass distribution.

Each mass, center, rotation and inertia input has separate assumed/published/
measured provenance and a source. The parser verifies that the labels are
present; it cannot authenticate an alleged measurement. Unknown/duplicate
fields, unsupported units, reflection/scaled frames, impossible tensors,
nonfinite numbers and oversized/empty inventories are refused. Up to 128
components are accepted. An optional axis-aligned package envelope provides
a necessary-only moment/COM screen, not collision clearance or proof of fit.

```powershell
.venv-r39-check/Scripts/python.exe scripts/audit_component_layout.py `
  --input simulation/configs/component-layout-example.json `
  --output work/my-component-layout-audit
```

Use a fresh output directory. The report retains the exact input document and
source hashes, plus total mass, assembly COM and full COM inertia. An
`audit_completed` value is execution integrity, not approval of the envelope.
Check `envelope_screen.necessary_bounds_pass` separately.

Validation: `work/r30-layout-input-tests-v1` passes 25 tests, including the
existing mass-property stress oracles and nine parser tests. It was run in
the isolated checkout while the earlier full regression stayed source-frozen
on the main checkout. Unrepresentable integer inputs now raise a clean input
error instead of leaking a NumPy type/overflow exception.

Next integration remains substantive: choose provisional component geometry
with honest uncertainty, account for separately owned rotor/rope terms, and
map COM/full inertia and every attachment into a consistent dynamics frame.
Do not copy the output diagonal into `dry_inertia`, ignore products of inertia,
or substitute it into an ongoing saved state. R30.g2 is not yet complete.

The later `work/r30-layout-cli-tests-v1` receipt passes 27 tests with unchanged
sources, including actual subprocess execution, exact example totals,
existing-output refusal without overwriting bytes, and malformed-input refusal
before creating output. The selected source manifest now also freezes the
tracked example JSON used by these tests. The example audit is retained at
`work/r30-component-layout-example-v1`: 5 kg total, COM x = 0.03 m and COM
principal inertia (0.0416667, 0.1288333, 0.1621667) kg m2. These are calculated
synthetic-example values, not proposed hardware specifications.
