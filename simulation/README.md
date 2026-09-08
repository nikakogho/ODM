# ODM Simulation

## Current R-checkpoint work

The stable forward roadmap is in [remaining-checkpoints.md](../docs/remaining-checkpoints.md)
and actual completion evidence is in [r-progress.md](../docs/r-progress.md).
Historical stage descriptions below are not claims that every newer model is
already integrated into the supported-person runtime.

R04/R08 network solves and the R08 scientific figure introduce NumPy and
Matplotlib. The environment exercised for these checkpoints is Python 3.14.6:

```powershell
python -m pip install -r simulation/requirements-r-checkpoints.txt
python simulation/scripts/run_r08.py
python simulation/scripts/plot_r08.py
```

Dependency versions are pinned to those actually tested here, not a claim that
older Python versions have already passed the new checkpoint suite.

Stages 1 through 3 and the Stage 4A/4B/4C models are dependency-light,
hand-verifiable one-dimensional models.
They use Python's standard library, a transparent fixed-step RK4 integrator,
`unittest`, CSV/JSON result files, and SVG plots.

The models are intentionally not yet hardware-predictive. Stage 3 adds a
manufacturer-curve-calibrated 140KV motor equivalent, averaged inverter limits,
and a synthetic candidate battery while preserving the Stage 2 mechanics. The
exact ESC identity, actual battery, motor inductance, and pole-pair count remain
open, and the model still excludes regeneration, thermal state, a real gearbox
loss map, changing drum radius, cable elasticity/slack, controller, and contact.

Stage 5 adds a 200 Hz sampled supervisor, explicit clutch/brake sequencing,
encoder and tension-sensor faults, remote-heartbeat timeout, current and bus
limits, regenerative-braking refusal at high battery state of charge, and
lumped motor/ESC/battery thermal states. It remains a development model, not a
human-carrying-system validation.

## Run Stage 1

From the repository root with Python 3.12 or newer:

```powershell
python simulation/scripts/run_stage_01.py --run-id approved_baseline
```

## Run Stage 2

```powershell
python simulation/scripts/run_stage_02.py --run-id candidate_baseline
```

## Run Stage 3

```powershell
python simulation/scripts/run_stage_03.py --run-id candidate_baseline
```

## Run the Stage 4A parameterized sizing screen

```powershell
python simulation/scripts/run_stage_04_sizing.py --run-id candidate_baseline
```

## Run the Stage 4B constant-radius traction architecture screen

```powershell
python simulation/scripts/run_stage_04_architecture.py --run-id candidate_capstan
```

## Run the Stage 4C clutch, brake, limiter and traction dynamics

```powershell
python simulation/scripts/run_stage_04_dynamics.py --run-id candidate_real_components
```

## Run the Stage 5 controller, electrical, regenerative and thermal model

```powershell
python simulation/scripts/run_stage_05.py --run-id candidate_sampled_controller
```

## Run Track A1 one-dimensional launch and tether payout

```powershell
python simulation/scripts/run_anchor_a1.py --run-id candidate_flaked_rope
```

## Run Stage 6 two-cable 2D point-mass geometry

```powershell
python simulation/scripts/run_stage_06.py --run-id candidate_two_cable_geometry
```

## Run Track A2 two-dimensional tethered projectile trajectory

```powershell
python simulation/scripts/run_anchor_a2.py --run-id candidate_reduced_tether
```

## Run Track A3 engineered-receiver contact and capture

```powershell
python simulation/scripts/run_anchor_a3.py --run-id candidate_engineered_receiver
```

## Run Integration I2-2A static 3D geometry comparison

```powershell
python simulation/scripts/run_integration_i2_geometry.py --run-id candidate_motion_geometry_3d
python -m unittest simulation.tests.test_integration_i2_motion_geometry_3d -v
```

I2-2A imports the sealed I2-1 pose and compares current braced support,
closer/higher receivers, and a low-tension ground approach followed by wall
contact. It contains no time integration, motor command or support release.

## Run Integration Gate I1 continuous deployment-to-retraction handoff

```powershell
python simulation/scripts/run_integration_i1.py --run-id candidate_continuous_handoff
```

## Run Track A4 dual-command interlocks and deployment faults

```powershell
python simulation/scripts/run_anchor_a4.py --run-id candidate_dual_command_interlocks
```

## Run Track A5 reduced dual-projectile 3D flight and candidate classification

```powershell
python simulation/scripts/run_anchor_a5.py --run-id candidate_dual_projectile_3d
```

## Run I2-1 field-exact braced full-3D continuation

```powershell
python simulation/scripts/run_integration_i2.py --run-id candidate_braced_hold_3d
```

This imports the frozen A5B checkpoint and advances it for two seconds with the
provisional braced fixture, both holding brakes and zero capstan commands. It
does not authorize support release or motion.

## Run audited Stage 7 and the Stage 8A constrained 3D mechanics kernel

```powershell
python simulation/scripts/run_stage_07.py --run-id candidate_audited_harness
python simulation/scripts/run_stage_08a.py --run-id candidate_mechanics_kernel
```

## Run Stage 9B-2 static yoke hardware screen

```powershell
python simulation/scripts/run_stage_09b2.py
python -m unittest simulation.tests.test_stage09b2_static_yoke_hardware_3d -v
```

This imports the sealed Stage 9B-1 static topology without advancing body
motion, builds the parameterized welded/bolted yoke candidate, and screens its
members, welds, flanges, pins, lugs, terminations, clearances, assembly gaps and
manufacturing ranges. It remains non-hardware-predictive and does not authorize
motion or human use.

## Run Stage 9B-3 changed-geometry supported motion

```powershell
python simulation/scripts/run_stage_09b3.py
python -m unittest simulation.tests.test_stage09b3_changed_geometry_motion_3d -v
```

## Run Stage 10A distributed flexible-cable benchmarks

```powershell
python simulation/scripts/run_stage_10a.py
python -m unittest simulation.tests.test_stage10a_flexible_cable_benchmarks -v
```

## Run Stage 10B guide, termination, capstan and storage campaign

```powershell
python simulation/scripts/run_stage_10b.py
python -m unittest simulation.tests.test_stage10b_guides_terminations_capstan_storage -v
```

This verifies the selected loaded-capstan/low-tension-storage topology,
distributed dynamic impedance and slack pickup, then compares a validated
low-frequency series reduction in the supported Stage 9B-3 motion. It does not
put distributed cable nodes in the moving 26-state integrator and does not
authorize hardware motion or human use.

## Run Stage A6 detailed attachment and uncertainty campaign

```powershell
python simulation/scripts/run_stage_a6.py
python -m unittest simulation.tests.test_stage_a6_detailed_attachment_uncertainty -v
```

This imports the exact A5B nominal contact fields without advancing its runtime,
then evaluates candidate target geometry, nonlinear contact, layered wall
compliance, keeper timing/retention, named failures, material sensitivities and
deterministic grid/Halton uncertainty campaigns. Damage outputs are provisional
screens, not structural FEA or validation.

## Run Stage 11A environment, structure and external-contact campaign

```powershell
python simulation/scripts/run_stage_11a.py
python -m unittest simulation.tests.test_stage11a_environment_structure_contacts -v
```

This hash-binds Stage 10B and A6 outputs and evaluates drag, provisional
temperature functions, reduced structural modes, unilateral/friction contact
and obstacle/ground/wall geometry. It remains an overlay outside the inherited
26-state moving integrator.

This reconstructs the old pre-ascent pose with the physical Stage 9B-2 cable
eyes and yoke mass distribution, performs a supported zero-command settle, and
repeats the bounded motion, convergence, fault and sensitivity campaigns. The
old virtual-connector motion is comparison data only. Total worst-case mass
remains 160 kg because the yoke replaces part of the existing equipment
allowance. Physical motion, support release and human use remain prohibited.

Edit `simulation/scenarios/stage_04_parameterized_sizing.json` to change
requirements or provisional component dimensions. Populate
`simulation/data/exact-input-template.json` as exact hardware and geometry data
become available; unresolved fields remain visible and keep hardware-predictive
status disabled.

## Run tests

The consolidated Stage 10/A6/11 report is in
`docs/stage-10-a6-11-review.md`. The final regression passes 576/576 tests.

Stage 11B sensing and supervisory replay:

```powershell
python simulation/scripts/run_stage_11b.py
python -m unittest simulation.tests.test_stage11b_sensing_fault_supervision -v
```

This replays the complete Stage 10B ascent with noise and fault observations,
using sealed Stage A6 and 11A boundary values. Stop commands do not change the
recorded mechanical trajectory; that integration remains Stage 12A.

Stage 12A-1 explicit supported-motion timeline and restart contract:

```powershell
python simulation/scripts/run_stage_12a1.py
python -m unittest simulation.tests.test_stage12a_shared_timeline -v
python simulation/scripts/diagnose_stage12a_energy_boundary.py
python simulation/scripts/run_parallel_regression.py --output simulation/results/stage_12a1/verification --workers 4
python simulation/scripts/run_stage_12a1.py --seal
```

This preserves the Stage 10B trajectory exactly across JSON restarts. It is
still the supported-motion reference, not continuous launch-to-stop or the
new coupled fault model. The inherited fault energy-boundary issue is recorded
in `docs/stage-12a1.md` and must be resolved before fault-physics validation.

Stage 12A-2 adds instance-owned reduced cable/drivetrain energy ports:

```powershell
python simulation/scripts/extract_stage12a2_ports.py --check
python -m unittest simulation.tests.test_stage12a2_energy_ports -v
python simulation/scripts/run_stage_12a2.py
python simulation/scripts/run_parallel_regression.py --output simulation/results/stage_12a2/verification --workers 4
python simulation/scripts/run_stage_12a2.py --seal
.venv-reports/Scripts/python.exe simulation/scripts/render_stage_12a2_report.py
```

The new consistent-mode default is 0.5 ms; legacy mode retains 1 ms. The
coarse 1 ms power-loss run fails the fixed interface-energy tolerance and is
retained as a rejected numerical resolution. Read `docs/stage-12a2.md` for
energy boundaries, verification and remaining model limits. Battery-limited
regeneration and disconnected-clutch dynamics are explicitly unsupported,
not silently balanced or labeled safe. This is still supported motion, not
continuous launch-to-stop.

Stage 12A-3 has an isolated moving-endpoint preflight, not integrated cable
dynamics or a completed stage:

```powershell
python simulation/scripts/run_stage12a3_endpoint_preflight.py
```

See `docs/stage-12a3-assessment.md` for the discovered slack-law discrepancy,
the opt-in candidate, targeted test scope and required dynamic/transport gates.

To preserve a full regression log and before/after source manifest:

```powershell
python simulation/scripts/run_regression.py --output simulation/results/stage_11b/verification
python simulation/scripts/audit_stage_10_11_artifacts.py
```

The second command audits saved results and figure source hashes without
rerunning physics. The figures can be regenerated with Matplotlib 3.11.1:

```powershell
.venv-reports/Scripts/python.exe simulation/scripts/render_stage_10_11_report.py
```

```powershell
python -m unittest discover -s simulation/tests -v
```

Results are written beneath `simulation/results/stage_01/<run-id>/`,
`simulation/results/stage_02/<run-id>/`, or
`simulation/results/stage_03/<run-id>/`, or
`simulation/results/stage_04/<run-id>/`, or
`simulation/results/stage_04b/<run-id>/`, or
`simulation/results/stage_04c/<run-id>/`, or
`simulation/results/stage_05/<run-id>/`, or
`simulation/results/anchor_a1/<run-id>/`, or
`simulation/results/stage_06/<run-id>/`, or
`simulation/results/anchor_a2/<run-id>/`, or
`simulation/results/anchor_a3/<run-id>/`, or
`simulation/results/integration_i1/<run-id>/`, or
`simulation/results/anchor_a4/<run-id>/`, or
`simulation/results/anchor_a5/<run-id>/`, or
`simulation/results/stage_07/<run-id>/`, or
`simulation/results/stage_08a/<run-id>/`, or
`simulation/results/integration_i2/<run-id>/`, or
`simulation/results/stage_09b3/<run-id>/`, or
`simulation/results/stage_09b2/<run-id>/`, or
`simulation/results/stage_10a/<run-id>/`, or
`simulation/results/stage_10b/<run-id>/`, or
`simulation/results/stage_a6/<run-id>/`, or
`simulation/results/stage_11a/<run-id>/`, or
`simulation/results/stage_11b/<run-id>/`. Each run records the scenario hash,
code hashes, solver settings, platform, and applicable histories or event traces.
