# N04 — one owned input/state and runtime choice

Canonical command (repository virtual environment):

```powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
.venv-r39-check/Scripts/python.exe -m scripts.n04_qualification --output work/NEW_N04_RUN
```

Use `scripts.n04_runtime --config INPUT_JSON --output FRESH_DIRECTORY` for one
case. The generated `input.json` is a complete editable parameter document;
`model.json` is its derived runtime model, not an independent second input.

## What changed

The package adapter feeds the existing variational winding/current runtime.
It transforms the *full* package tensor into principal axes and transforms
shaft, drum, outlet and strap coordinates with it. It does not discard products
of inertia. Explicit motor/gear/drum axial moments are subtracted once from
the co-rotating housing tensor, then owned by the existing rotor coordinates.
Incompatible rotor moments and non-coaxial connections are rejected.

At the 120 kg person input, the complete inventory is 165.854012 kg:

- Carrier including the inactive line's stowed projectile/rope: 42.754012 kg.
- Person plus person-mounted harness: 122.000000 kg.
- Active projectile: 0.800000 kg.
- Active line, wound plus deployed: 0.300000 kg.

There is one circuit, battery-energy ledger and clock. Physical heat integrals
are not numerical error compensation. The historical hybrid projection-work
diagnostic remains explicit. Real strap rest lengths remain inputs; an edit
rebuilds a fresh initial state, not the middle of an existing trajectory.
Restart envelopes bind configuration, derived model, source code and runtime;
changed inputs or source do not silently resume an old trajectory.

## Evidence and runtime decision

The V2 qualification ran nominal and half-step 2 ms cases, a 0.2 ms independent
reference/compiled pair, and a four-cell 2.5 MN stiffness probe. Maximum energy
error was 7.45e-9 J against a 1e-5 J probe gate. Time refinement differed by
1.95e-10 in generalized velocity and 1.51e-11 in circuit coordinates; the two
formula-evaluation paths agreed to roundoff. Forty-five focused tests passed.
V3 adds strict unknown-field, phantom-transmission and provenance rejection.
The complete V3 rerun passed all five cases and 46 tests in 56.84 s, including
48.13 s compilation. Evidence: `work/n04-qualification-v3/summary.json`.

The compiled runtime is selected; the uncompiled mass/derivative formulas stay
as the oracle. This is independent evaluation of the same physical equations,
not independently measured validation of them. Additional independent checks
cover aggregate translational kinetic energy and strap virtual work/heat.

Compilation took 47.5 s in the V2 run. Nominal steady-run cost was 1.40 s for
2 ms simulated; that includes diagnostics/restart and is hardware/load-sensitive.
This is too expensive to extrapolate blindly to full missions. N05 must compare
a stiff fixed-regime integration using the same force laws, retaining the tiny
explicit step as an oracle. A new integration method needs parity, event and
energy checks before longer scenarios receive credit.

## Fidelity boundaries that remain

This is one active line and a rigid-person reduction; the second line is
physically stowed, not a second independently simulated system. Body articulation
and the real dual-line shared system remain N11/N13. The free probe uses zero
gravity to isolate joins; it is **not** a supported-ascent result.

Winding uses the existing continuous-annulus reduction. The N02 layer model
predicts stepwise radii, so the adapter reports both rather than implying exact
equivalence. For 20 m stored, these are 53.871 and 57.500 mm respectively.
Layer crossings/level winding and their effect on mission loads remain to be
qualified. Rotor values within allocation bounds are not measured values.

No launch feasibility, receiver engagement, brake duty, useful movement,
thermal envelope, comfortable packaging, affordable BOM or hardware safety is
established by this checkpoint. N05 is the next useful-motion test.
