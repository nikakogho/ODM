# Finite receiver restraint on the articulated-person branch

This addresses one idealization in the currently verified person/drive chain:
the terminal point had been held by an infinitely rigid, zero-work anchor.
It does not solve hook capture, arbitrary-wall attachment or receiver failure.

The new model removes that ideal constraint and retains the existing finite
terminal mass exactly once. Three explicit linear spring/damper axes connect
the terminal to a stationary world support. Their force acts on the terminal
acceleration; spring potential and a separately owned positive heat ledger
are added to total accounted energy. The same cable, rotating equipment,
current/gear system, body and straps remain in the plant.

Parameters include the support point, three stiffnesses and three damping
coefficients. A fixed ideal anchor cannot coexist with this restraint. This
linear support can push as well as pull; it represents a bounded compliant
mount/receiver approximation, not a unilateral rope connection or a universal
surface attachment law. No retention/strength threshold is yet implemented.

Four tests pass: force/potential gradient and passive power; exact terminal
force, heat and mass ownership; invalid/duplicate-anchor rejection; and
full-EA preloaded-reference recovery at 10,000, 100,000 and 1,000,000 N/m.
The preload test matches the previous ideal reaction by choosing a fresh
support offset. This constructs a **new scenario**, not a silent model change
under a previously simulated moving state.

The first prospective trajectory campaign is
`work/r04-person-compliant-receiver-v1`: 120 kg person plus 40 kg equipment,
EA 2.5 MN, 100,000 N/m and 10 N s/m per receiver axis, a declared 10 mm/s
initial terminal-velocity perturbation and a 5 ms horizon. It compares 8/16
cells and a tighter 16-cell tolerance, checking original energy, geometric
closure, positive receiver heat and dimensioned endpoint differences.
These assumed coefficients are not measured receiver data. Passing this
probe would not qualify person transport with a compliant attachment or
replace the longer ideal-anchor lifecycle results.

## First trajectory result

V1 passes eight gates and four tests. Receiver force at 5 ms is about
1,578.02 N, stored receiver energy about 12.4501 J and receiver heat about
1.454 microjoules. Accepted cable closure is below 6.67e-16 m and total energy
error below 2.33e-10 J. The original terminal mass was not replaced or doubled.

The 8/16-cell endpoint position difference is 4.84e-8 m; terminal speed differs
by 8.34e-5 m/s (about 2.3% of the 16-cell final speed magnitude). The tighter
temporal full-state difference is only 9.36e-10. Thus the first declared gates
pass, but terminal speed is still visibly mesh-dependent; this is not evidence
of a mesh-independent general receiver response. The fixture remains a 5 ms
small terminal perturbation, not a full lift or attachment qualification.

`receiver_design_inputs.py` adds strict editable JSON inputs for all three
anchor coordinates, stiffnesses and damping coefficients alongside the existing
complete person/drive design. Each receiver field has explicit provenance.
Three tests pass: exact model/derivative roundtrip; a 10 mm anchor change
produces the expected 1,000 N force change with no mutation of the original;
and rejection of missing/unknown fields, wrong units, nonfinite values,
duplicate keys and empty provenance. Reconfiguration creates a fresh design,
not a live-state reinterpretation.

## Stricter mesh-comparison audit

The first 32-cell follow-up correctly **refused** to run because its strict
model comparison found that more than the cell count changed. The original
preload constructor recomputed the receiver support from each mesh's ideal
reaction. The 8- and 16-cell support Y coordinates differ by about 4.60e-8 m.
This small geometry change means the V1 differences above are not a strictly
same-geometry mesh study. Its original numerical gates remain recorded, but
they cannot be used alone to establish pure spatial convergence.

`work/r04-person-receiver-refinement-v1` retains the refusal. V2 fixes the
physical support at the existing 16-cell coordinate, reuses that exact 16-cell
result and recomputes 8 and 32 cells at tolerance 1e-8. Every model field other
than cell count must compare exactly. The prospective endpoint criterion is
that the new 16/32 terminal-speed difference is below 75% of the new,
same-geometry 8/16 difference, alongside energy, closure and positive heat.

The complete editable example is
`work/r30-receiver-design-v1/design.json`. Its exporter passes exact-model
roundtrip, source-integrity and three input tests. Every value is labeled as
an assumption from the specific saved 16-cell scenario. This is a design
document, not a state checkpoint or a claim that edited designs pass the
source scenario's tests.

V2 now passes all five same-geometry follow-up gates. The terminal-speed
difference falls from 8.05e-5 m/s (8/16) to 4.06e-5 m/s (16/32), a ratio of
0.5044, consistent with approximately first-order endpoint convergence in
this probe. The 32-cell energy error is below 2.33e-10 J and accepted closure
below 6.67e-16 m. This remains an endpoint witness, not a full-travel or full-
trajectory convergence result. Runtime for the 32-cell 5 ms integration was
109.37 s in this run, so longer campaigns need bounded intervals.

The next controller candidate accounts for receiver compliance in the
low-frequency series-spring/damper design only. The actual plant is unchanged
and retains the moving terminal mass. Three tests pass: exact initial hold
command, series-compliance relation, stiff-receiver limiting coefficients,
current/voltage command bounds, unchanged physical state, and rejection of
unsupported initial geometry/motion. No compliant-receiver controlled
trajectory has passed yet. The ideal-anchor coefficient calculation used
inside this design is not installed as a physical constraint in the plant.
