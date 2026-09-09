# Engineering-model reset — approved 9 September 2026

## Decision

The user approved moving the detailed capstan research off the critical path.
The objective is a parameterized, understandable 3D engineering simulation that
supports hardware, routing, harness and control decisions. It is not a new
general-purpose contact solver. Detailed physics remains available where its
effect on a decision justifies the cost.

The original R13.03/R13.04 detailed acceptance gates remain **unpassed and
parked**, not weakened or retrospectively satisfied. Completed R13.01/02 and
all failed/partial investigations retain their original scope. The E-series
below is the explicitly revised active sequence; it does not silently rename
old R checkpoints. R14 onward remains a backlog to reconcile at E07.

## Active stopping points

| ID | Deliverable | Evidence required |
|---|---|---|
| E01 | Recover and audit the useful reduced 3D baseline | Fresh nominal supported-ascent run, timestep comparison, actual motion/load plot, component tests, explicit omissions; no new physics |
| E02 | Editable engineering inputs and scenario interface | Person and equipment masses separate; harness/line/anchor positions, dimensions and candidate part parameters; changed inputs rebuild initial equilibrium and derived properties; tests reject inconsistent inputs |
| E03 | Compare winding drum and traction-capstan architectures | Same duty, length and load envelope; speed/torque/current, capacity, payout drag, holding path, mass and complexity; both remain unbought candidates |
| E04 | Join the selected reduced mechanisms and main use cases | One evolving state for body, elastic/slack lines, drive, brake/clutch, storage and electrical limits; hold, retrieve, stop, asymmetric load and power/command loss; inspect 3D visualization |
| E05 | Quantify decision uncertainty | Parameter ranges separated from numerical error; 120 kg person case plus explicit equipment mass; sensitivity, limiting cases and meaningful fault combinations |
| E06 | Add only decision-relevant detailed physics | For each proposed refinement, name the affected output and show discrepancy versus reduced model; retain higher fidelity if it changes ranking, margin or behavior materially |
| E07 | Release the integrated simulation and reconcile backlog | Latest-source regression, independent limits, restart/event tests, usable runtime, comprehensible 3D interface, assumptions and measurement requests; map remaining R work without claiming hardware validation |

Every E checkpoint gets a report and commit. [E01 recovery is complete](e01-reduced-baseline.md);
[E02 input-interface verification is complete](e02-engineering-inputs.md).
The [E03–E07 checkpoint pass is documented here](e03-e07-checkpoint-status.md),
including remaining acceptance boundaries and failed design cases. E03's full
hardware selection and the complete E04 integration boundary remain open.
The full editable end-to-end simulation is not being declared complete.

## Accuracy and effort policy

Numerical budgets must be tied to outputs: body pose/speed, peak line/harness
loads, stopping distance, current, energy and temperature. Retain the existing
reduced-model 2 mm final-position and 2 N peak-tension timestep comparison
budgets for E01. These are numerical checks, not physical safety margins.
Other E01 development limits are inherited unchanged from Stage 12A-2.

Before E03/E04 comparisons, declare practical duty requirements and allowable
decision uncertainty. Do not select tolerances after seeing results. A failed
reduced-model check remains a failure; a detailed model may expose effects
that require changing the reduced model. Small rope oscillations are not
assumed irrelevant without an output-sensitivity check.

Default exploratory run budget: 10 minutes wall time per case and 30 minutes
per investigation. Exceeding this triggers a recorded cost/benefit review,
not automatic additional solver development or a relaxed accuracy threshold.
Full regression is separate and runs at integration checkpoints, not after
every documentation or reporting change.

## Reuse and limits

Reuse `stage12a2_energy_ports.EnergyWorld`: articulated 26-state body dynamics,
editable underlying geometry, tension-only reduced elastic line/termination,
drive/brake/battery accounting, supported ascent and restart machinery.
Its current reference loader fixes 120 kg person + 40 kg equipment; E02 must
remove this reference-only restriction through a new explicit adapter, not
silently change sealed historical scenarios.

Known limitations include reconstructed supported initial conditions, retained
receiver constraints, no continuous launch-to-retrieval chain, no distributed
rope waves in the moving baseline, incomplete disengaged rotor and electrical
fault dynamics, no dynamic harness pressure, and provisional physical inputs.
Thermal and electrical states already present are not proof that every fault
path is coupled. The launcher and receiver track remains separate until E04
defines the join. Arbitrary-wall attachment is not assumed.

## Parked-run evidence

Owned numerical runs and the incomplete broad regression were deliberately
stopped after approval. No owned matching Python campaign remains running.
Partial data and interruption notes are committed on their original branches:
`9bd66fb`, `22f095f`, `e6b65ea`, `dbc734a`, `b610fd8`, and main `6704437`.
This is intentional interruption, not an inferred numerical failure or pass.
