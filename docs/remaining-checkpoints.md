# Remaining checkpoints: stable stopping-point IDs

**Active execution (2026-09-10):** the reduced E01–E07 work is retained at its
documented boundaries. Continue the R programme using
[r-through-r39-execution.md](r-through-r39-execution.md), including that ledger's
open integration work. The detailed capstan gate remains parked, not passed.

Baseline: 2026-09-08, after commit `a6f7191` (stationary guide benchmarks).
**No R checkpoint below is being declared complete by publishing this plan.**

Use these IDs for future instructions, for example: "Continue through R08,
test and commit each checkpoint, then stop." R IDs are a forward execution
index, not replacements for the historical Stage 9–12 reports.

## Meaning of an endpoint

- "Through Rxx" means complete that checkpoint and its required predecessors,
  inclusive, then report and stop. Do not silently jump past a failed gate.
- Each checkpoint includes implementation, targeted tests, appropriate full
  regression, numerical/refinement and fault checks, saved evidence, a report,
  relevant visualization and a checkpoint commit. Completion is about its
  stated model boundary, never human-use authorization.
- IDs stay fixed. Necessary additional work becomes a substep, such as R09.a,
  rather than shifting every subsequent number. Significant new scope or an
  unmet external dependency must be reported explicitly.
- This is the complete currently identifiable work breakdown, not a guarantee
  that research, integration or failed feasibility tests cannot reveal more work.
  These are substantial deliverables, not a promise of one chat turn each.
- Extend input schemas, provenance, diagnostics and visualization alongside
  every relevant step. R30 and R37 are final consolidation gates, not permission
  to postpone parameterization or comprehensible visuals until the end.

## Stage 12A: mechanics and continuous integration

### Cable, guide and drivetrain foundation

| ID | Name | Completion criterion |
|---|---|---|
| R01 | Restartable passive-guide world | Promote solved feed into the owned runtime; preserve full guide/cable state, clock, parameters and ledgers across source-bound restarts, including reversals and exhausted-domain events. |
| R02 | Finite-radius guide geometry and contact | Replace the point-guide approximation where relevant with finite bend geometry and contact constraints; demonstrate path, force, moment and geometry convergence. |
| R03 | Guide/capstan friction, slip and heat | Model selected friction/wrap behavior, stick-slip transitions and dissipation; verify passive limits, slip direction, power accounting and uncertain coefficients. |
| R04 | Dynamic cable terminations and connectors | Couple termination compliance, damping and connector reactions to the evolving cable, with loss of retention/overload cases and no duplicate stored energy. |
| R05 | Finite wound storage and spool dynamics | Add selected winding geometry, changing effective radius/inertia, finite capacity, payout/retrieval and end-of-cable behavior; account for transported mass and reel energy. |
| R06 | Independent clutch, brake and limiter dynamics | Separate connected/disconnected rotor states, switching/slip, housing reactions, holding and stopping; verify energy and event handling in faults. |
| R07 | Motor and gearbox mechanical/thermal dynamics | Refine torque-speed/loss limits, compliance/backlash where relevant, inertias and heating; retain the specified Flipsky 63100 140KV with replaceable unbought drivetrain choices. |
| R08 | Battery, ESC and electrical fault dynamics | Integrate battery/DC-bus limits, regeneration/dump paths, BMS/contactors and power loss with mechanics and heat; distinguish command loss from physical electrical disconnection. |

### Distributed cable fidelity and body coupling

| ID | Name | Completion criterion |
|---|---|---|
| R09 | Slack-capable 1D elastic payout | Extend the coupled model through slack, pickup and retrieval; settle explicit constitutive choices and quantify peak-force, timestep and mesh errors. |
| R10 | 2D distributed cable, sag and obstacles | Evolve transverse motion, gravity/sag and relevant contact while transporting material; recover verified 1D limits. |
| R11 | 3D distributed cable and guide network | Evolve spatial cable paths and forces; assess bending, torsion and self-contact relevance, implement required effects or justify bounded omissions; recover 1D/2D limits. |
| R12 | Efficient, verified coupled integration | Establish practical timestep/subcycling/implicit or reduced-model choices for relevant stiffness ranges; verify energy, convergence, events and performance without hiding solver error as damping. |
| R13 | Cable–drive–supported-body integration seal | Enable the verified cable/guide/termination/storage/drive chain in the supported-body runtime; pass legacy-off, restart, interface and fault gates. This closes the current Stage 12A-3 integration scope. |

### Attachment, environment, body and control feedback

| ID | Name | Completion criterion |
|---|---|---|
| R14 | Projectile flight coupled to actual payout | Connect launch/flight states to evolving tether and storage loads on one clock, including misses and interrupted deployment; no precomputed handoff replacing feedback. |
| R15 | Capture, retention and target-failure feedback | Integrate contact/capture/keeper/retention and substrate response with cable/body motion; handle rebound, marginal capture and release/failure explicitly. |
| R16 | Attachment uncertainty and failure campaign | Exercise geometry/material/target variations and failure regions with the coupled attachment; do not equate a successful idealized wall case with universal attachment. |
| R17 | Environment and collision integration | Couple selected terrain/wall/obstacle geometry, gravity, drag/wind and environmental conditions; test collision, constraint and contact-resolution edge cases. |
| R18 | Structure, mounts and receiver compliance | Integrate relevant chassis/mount/connector/substrate compliance and structural screens or justified reduced equivalents; carry force/moment reactions consistently. |
| R19 | Parameterized articulated-body dynamics | Refine body segments, dimensions, masses, inertias, joints and pose response; preserve a 120 kg person design case plus explicit carried mass rather than hard-coding 40 kg forever. |
| R20 | Dynamic harness routing, straps and body contact | Evolve strap elasticity/sliding, load sharing, connectors and body contact during motion; report pressure as a model output, not an unsupported injury/safety claim. |
| R21 | Harness-position and fit trade study | Compare editable harness/cable pickup layouts, fit, adjustment and posture; quantify moments, strap loads, clearance and sensitivity rather than freezing the old yoke/layout. |
| R22 | Hand commands and operational state machine | Couple hand-command inputs, launch/retract sequencing, interruptions, delays and stop logic to actual physical states. |
| R23 | Sensors, estimation and fault supervision | Integrate latency, noise, bias, dropout and disagreement; address the known common-mode blind spot and test detection coverage/false trips. |
| R24 | Closed-loop control and performance tuning | Address overshoot, asymmetric loads and disturbance response after mechanics stabilize; check useful performance over person/system mass and uncertain parameters. |

### Whole-system verification

| ID | Name | Completion criterion |
|---|---|---|
| R25 | Continuous single-line end-to-end simulation | Run launch through capture, load transfer, retrieval and stop without reconstructed states or missing energy/mass handoffs. |
| R26 | Continuous dual-line and asymmetric operation | Integrate both lines, shared power and body/harness interactions; test unequal capture timing, geometry, loading and one-line outcomes. |
| R27 | Integrated fault and compound-fault campaign | Run electrical, brake/clutch/limiter, sensor, attachment, cable and contact faults in combination where meaningful, preserving actual failure outcomes. |
| R28 | Worst-case, uncertainty and endurance campaign | Sweep influential inputs and adversarial scenarios; run long-duration/thermal cases and quantify numerical uncertainty and failure regions, including the 120 kg person case. |
| R29 | Stage 12A integration qualification seal | Audit shared-clock/state ownership, conservation, constraints, restart/event equivalence, cross-solver checks and runtime benchmarks; publish exactly which integrated claims pass or remain unsupported. |

## Stage 12B: parameters, feasible choices and empirical validation

| ID | Name | Completion criterion |
|---|---|---|
| R30 | Complete dimension/parameter/provenance contract | Audit every modeled geometry and part input, units, uncertainty, dependencies and runtime reconfiguration; reject missing requirements instead of silently inserting hidden defaults. |
| R31 | Market/manufacturing feasibility dossier | Tie unbought component ranges to current published parts or credible manufacturing requirements, drawings, mass and cost estimates; distinguish verified specifications from vendor confirmation still needed. No purchases implied. |
| R32 | Whole-design feasibility and optimization | Search gearbox/battery/drum/structure/harness choices against stated performance, mass, heat, cost and manufacturability constraints; expose incompatibility rather than assuming a suitable part exists. |
| R33 | Measurement and validation protocol | Specify needed measurements, data formats, quality checks, calibration/held-out split and acceptance criteria; prepare import and analysis tools before fitting data. Computer-completable without acquiring hardware. |
| R34 | Real-data acquisition and qualification | Obtain and quality-check applicable measured/vendor/experimental evidence. **External-evidence gate:** unavailable real measurements cannot be fabricated by simulation. |
| R35 | Calibration and identifiability | Fit on designated calibration data only; quantify parameter identifiability, uncertainty and sensitivity. **Depends on R34.** |
| R36 | Held-out physical validation and discrepancy | Test untouched real cases, quantify mismatch, revise and revalidate where needed; publish the physical validity envelope. **Depends on R34–R35.** |

## Stage 12C: auditable delivery

| ID | Name | Completion criterion |
|---|---|---|
| R37 | Complete synchronized 3D viewer | Show saved physical geometry, body/harness, cables, guides, attachments, loads and events with readable frames/scales; verify rendering against state, not invented animation. |
| R38 | Interactive scenario and design explorer | Provide validated dimension/part/command inputs, comparisons, failure explanations and uncertainty views; parameter changes regenerate coherent physics and visuals. |
| R39 | Reproducible release and user documentation | Package scenario catalog, environments, run/test/benchmark commands, data/source manifests, exports and explanations; verify a clean-machine workflow in proportion to available environments. |
| R40 | Final simulation acceptance and scope audit | Review all prior evidence against the requested integrated parameterized 3D deliverable; record remaining limitations and physical validation boundaries. Cannot claim empirically validated completion while R34–R36 are open. |

## Scheduling and external boundaries

The default sequence is the numbered order. Relevant schema, source research,
data-planning and viewer work may begin earlier as enabling work; starting it
does not declare its later final gate complete. R12 performance investigation
should also begin earlier if stiffness makes a preceding benchmark impractical.

R01–R33 are planned software/research work that can proceed from the computer
with explicit provisional parameters. R31 may identify missing supplier
evidence; such claims remain provisional until verified. R34 needs applicable
external data, although public data may satisfy some items. R35–R36 require
those data. R37–R39 can be completed with a clearly labeled provisional model
while empirical validation is pending; they do not unblock R40's validation claim.

For example, "Do all currently computer-completable work through R39" permits
progress on R37–R39 while leaving unavailable R34–R36 explicitly pending. It
does not authorize purchases, vendor messages, physical tests or fabrication.

Useful stopping points: **R08** (drive foundation), **R13** (current cable/drive
integration), **R21** (dynamic body/harness), **R29** (integrated verification),
**R33** (design/data plan), **R39** (packaged software, possibly provisional),
and **R40** (final evidence-backed acceptance).
