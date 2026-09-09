# E07 — engineering review package

## What this release is

A local, parameterized **short wall-supported ascent and fault simulation**,
with recorded 3D playback and an explicit validity envelope. It is not yet a
continuous shoot/capture/retrieve simulator, a detailed harness-contact model,
or an empirically validated device design. The E-series does not pass the
parked R13 contact-solver gates by renaming them.

Reports: [E03 architecture](e03-architecture.md),
[E04 integration](e04-integrated-supported.md),
[brake feasibility reference](e04-brake-candidate.md).
[E05 uncertainty](e05-decision-uncertainty.md),
[E06 refinement](e06-decision-relevant-fidelity.md), and
[final status](e03-e07-checkpoint-status.md) distinguish successful execution
from design acceptance. The full regression passes 1,288 tests; see
`simulation/results/e07-full-regression-v2/` and the verification notes.

## Run and view

From `C:\Users\nikak\source\repos\ODM`:

```powershell
# Existing installed environment; no dependency installation is implied.
.venv-reports/Scripts/python.exe -m http.server 8766 --bind 127.0.0.1 --directory simulation
```

Open [the local 3D review](http://127.0.0.1:8766/viewer/e-series.html).
If port 8766 is occupied by another service, choose another unused port; do not
stop unrelated processes. The page requires this local HTTP server because it
loads recorded case files. It has no remote JavaScript dependencies.

Select a campaign/case, scrub the timeline or press Play, and use Front, Side,
Orbit and Elevation. Time, actual body state, eye/receiver positions, line
loads and clutch state change together. The central brake request is separate
from each local available brake capacity. Capacity is not instantaneous reaction
torque. Numerical failures appear above the scene.

The dark body marks are segment orientation glyphs, not body-surface geometry.
Eye-to-COM links show mounting location, **not simulated straps**. Straight line
segments represent the reduced endpoint law, not a rendered distributed cable.
The viewer never invents a launch animation or pressure map.

## Change dimensions or parts

Edit a copy of `simulation/scenarios/e02_supported_reference.json`, retaining
the documented units and strict schema. Person mass and equipment mass are
separate. Geometry uses metres; Y is vertical and the wall is a Z plane.

```powershell
.venv-reports/Scripts/python.exe simulation/scripts/run_e04_campaign.py --config simulation/scenarios/my-design.json --output simulation/results/my-design
.venv-reports/Scripts/python.exe simulation/scripts/audit_e_series.py --campaign simulation/results/my-design --output simulation/results/my-design-audit
```

Then open `http://127.0.0.1:8766/viewer/e-series.html?campaign=my-design`.
The output folder name may contain letters, numbers, underscore or hyphen.
Inputs rebuild equilibrium and derived mechanics before motion. Recomputing
is currently a command-line operation, **not live browser-side parameter solving**.

Available variations: `--stage E05`; selected cases: `--only nominal left-clutch-open`;
refinement: `--dt 0.0001`. The timestep must divide all inherited event periods.
The runner refuses to overwrite an existing output folder. A ten-minute
per-case compute budget is enforced. A nonzero exit may preserve useful failed
case evidence; always read the failure and separate acceptance audit.

## Reproduce checks

```powershell
.venv-reports/Scripts/python.exe simulation/scripts/run_focused_checkpoint.py --output simulation/results/my-focused simulation.tests.test_e04_split_drive simulation.tests.test_e_series_audit simulation.tests.test_e02_engineering_inputs simulation.tests.test_e02_acceptance simulation.tests.test_e03_architecture
.venv-reports/Scripts/python.exe simulation/scripts/run_regression.py --output simulation/results/my-full
.venv-reports/Scripts/python.exe simulation/scripts/audit_e_series.py --waves --output simulation/results/my-wave-screen
```

The full suite includes historical launcher, cable, control and supported-body
modules. Passing their individual tests does not establish that those modules
are joined in the E04 world. Keep source, tests, scripts and scenario files
unchanged during a guarded campaign. Reports include hashes and scope.

## Measurements still needed

| Item | Needed data | Why it matters |
|---|---|---|
| Owned motors / ESC | Exact variant, dimensions, rotor inertia, torque/current and loss data | Fit, acceleration, heat and actual electrical limits |
| Brake / disconnect | Torque-time curves, wear/temperature limits, rotating inertia, mounting and coil details | Fault-stop dynamics and retained load path |
| Gearbox | Ratio, reflected inertia, directional loss/efficiency, backlash, shaft/load ratings and drawing | Torque/speed trade, energy and feasible packaging |
| Line / terminations | EA versus load, damping, linear density, creep, bend/friction ranges, termination compliance | Extension, traction and rapid transient loads |
| Battery / DC bus | Cell data, pack topology, resistance versus SOC/temperature, charge acceptance, contactor/dump design | Power loss, regeneration and heat |
| Body / harness | Segment dimensions/inertias, true pickup coordinates, strap geometry/compliance/contact data | Tilt, load distribution and eventual pressure |
| Receivers / environment | Capture geometry, compliance, retention and substrate properties | Whether the currently retained attachment assumption applies |

Do not fit and validate on the same records. Preserve raw units/provenance,
sensor timing and uncertainty; split calibration and held-out evidence before
parameter fitting. Existing R33-related import-contract work is supporting work,
not a claim that all empirical validation requirements have been fulfilled.
