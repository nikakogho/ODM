# R13: stable remaining-work substeps

**2026-09-09 approved plan revision:** the detailed capstan numerical track is
parked, unpassed. The active execution sequence is now E01–E07 in
[the engineering-model reset](engineering-model-reset.md). The numbered
requirements below are retained as historical/backlog definitions, not the
current critical path. No old gate is marked passed by this revision.

These are the executable breakdown of the still-open R13 integration seal.
They do not renumber R14–R40. Historical R13.a–d experiments remain evidence,
not equivalent completion claims for the integration gates below.

R13.01 is complete: see [the reproduced failure and diagnosis](r13-01-failure-diagnosis.md).
R13.02 is complete: see [robust stepping evidence](r13-02-robust-stepping.md).
R13.03–R13.22 remain open. Several have substantial implementation
and component evidence already; reuse and audit that work rather than rebuild
it. R13.03 was the pre-reset execution gate. Completion must be recorded against
the final coupled model boundary, not inferred from a test count.

## Rules for every substep

- "Through R13.xx" includes that substep and all necessary predecessors.
- Save implementation, focused tests, relevant regression, numerical checks,
  source/configuration-bound evidence and a short result report in a git commit.
  Failed investigations may have intermediate commits; a commit is not a pass.
- Use saved-state plots where informative. Label provisional parameters and
  distinguish physical heat, numerical loss, constraint work and residuals.
- Set explicit acceptance budgets before a campaign; retain rejected results.
  Never loosen a gate merely to accept an existing result.
- Check restart/event behavior as it is introduced, not only at the final audit.
- IDs are stable. Newly discovered work gets suffixes such as R13.07a; do not
  silently shift the requested stopping point or skip an unresolved dependency.
- Run in the order below by default. Preparation for a later item is allowed,
  but does not pass it or bypass a failed predecessor.

## Numerical foundation

| ID | Name | Required completion evidence |
|---|---|---|
| R13.01 | Reproduce and diagnose the fine-mesh solver failure | Save the exact pre-failure physical state, prior impulse guess, step controls and failed iterate; reproduce the 128-element failure and identify the failing equation/branch. Distinguish causes demonstrated by tests from hypotheses. |
| R13.02 | Make stick/slip stepping robust | Resolve the reproduced failure with an unchanged physical law or an explicitly justified replacement; certify every accepted root, preserve budgets and rejected attempts, and complete forward/restart pulses at both fine timesteps. |
| R13.03 | Qualify timestep, mesh and root accuracy | Pass separately declared temporal, spatial and root-tolerance refinements for trajectories, peak loads, heat and work. Retain coarse failures; define the accepted resolution window. |
| R13.04 | Establish an independent numerical reference and runtime baseline | Recover analytical limits and compare selected trajectories against an independently implemented method with its own accuracy evidence. Publish cold/warm runtime and cost scaling for a declared benchmark; do not call a correct but impractical solver production-ready. |

### Execution detail for the current R13.04 stopping point

These suffixes expose discovered work without renumbering the original IDs.

| ID | Named task | Current evidence/status |
|---|---|---|
| R13.03a | Audit the original temporal/spatial candidate | Complete as a rejected candidate; 64/128 spatial observables and 128 local temporal velocity miss 1% |
| R13.03b | Add and test local cable-field acceptance | Complete; union-material-grid displacement/velocity checks and CLI rejection tests |
| R13.03c | Resolve newly exposed 256-resolution Newton failures | Candidate fixes diagnosed and focused-tested; complete pulse qualification pending |
| R13.03d | Establish a passing temporal and spatial window | Open; finer endpoint experiments running, midpoint exploration rejected and stopped; no accepted window yet |
| R13.03e | Tighten roots in the accepted window and seal its evidence | Open; the earlier tight-root reference is not a substitute for this final accepted window |
| R13.04a | Compare dry-rotor events against an independent exact solution | Bounded reference passes |
| R13.04b | Compare deforming cable motion against an independent exact linear solution | Bounded reference passes at its declared finest timestep |
| R13.04c | Publish accepted multi-turn runtime and scaling limits | Open until R13.03d/e select a qualified window |
| R13.04d | Assemble final regression, plots, limits and checkpoint | Main baseline passed 1223 tests; assembled acceleration candidate passed 1233; accepted-window seal still pending |

No suffix completion implies the parent is complete. In particular, analytical
limits and a full unit suite do not bypass the failed field-refinement gate.

## Complete rope path and inventory

| ID | Name | Required completion evidence |
|---|---|---|
| R13.05 | Integrate the actual multi-turn capstan geometry | Editable radius, pitch, turns, axes and lead geometry; separated strands and checked clearances; converged contact pressure/slip and torque with no overlapping-circle substitute. |
| R13.06 | Join distributed outer spans and dynamic terminations | Spatial free spans, sag, slack pickup and elastic connectors feed back into the same traction solve; recover 1D/2D limits and refine peak loads without duplicate inertia or stored energy. |
| R13.07 | Join finite storage, tail tension and material transfer | Use the selected storage topology explicitly, including flaked storage where selected; track finite inventory, transported mass/momentum/energy and actual tail-load feedback. A constant prescribed tail force is only a reference, not completion. |
| R13.08 | Resolve empty/full storage and end-of-cable events | Declared end attachment/stop/release law, refined event times and impulses, rebound/retrieval cases and exact restarts around events; no geometry singularity mislabeled as an end stop. |

## Common body and mechanical drivetrain

| ID | Name | Required completion evidence |
|---|---|---|
| R13.09 | Join free 3D carrier and rotor inertia | Evolving orientation and arbitrary rotor axes; common cable/carrier/rotor force balance, gyroscopic terms and housing reactions; linear/angular momentum and power checks with each inertia counted once. Prescribed-orientation translation is insufficient. |
| R13.10 | Join the existing articulated body and editable mounts | Couple the existing upper/lower-body and joint model to the rope/drive assembly; test arbitrary poses, mounting offsets, joint reactions and the 120 kg person case with separately declared carried mass. Detailed new body segmentation remains R19. |
| R13.11 | Join motor and gearbox mechanical dynamics | The specified 140 KV motor and selectable gearbox share actual evolving states with traction; verify ratio/sign conventions, rotor ownership, losses, compliance/backlash and torque-speed limits under load. |
| R13.12 | Join clutch, limiter and brake with an explicit holding path | Model the chosen topology, separate disconnected rotors, slip/lock/trip/release and reaction torque. Resolve the upstream-brake/open-clutch holding gap explicitly; never add a hidden downstream brake. Test power loss and switching under load. |

## Electrical and thermal feedback

| ID | Name | Required completion evidence |
|---|---|---|
| R13.13 | Join battery, ESC and motor electrical dynamics | Electrical and mechanical evolution use the same motor state and shared clock; check bus/current limits, battery energy and motor power against the mechanical ledger. |
| R13.14 | Integrate regeneration and physical electrical faults | Model the declared regen/dump paths, contactor/BMS opening and supply loss; distinguish these from lost commands and test overvoltage and subsequent mechanical behavior. |
| R13.15 | Close thermal and duty-cycle feedback | Losses heat the corresponding components; temperature changes the declared resistance/limits and affects motion. Check cooling, hot/cold starts and a declared repeated-duty sequence without interpreting placeholders as measured ratings. |

## Supported runtime

| ID | Name | Required completion evidence |
|---|---|---|
| R13.16 | Restore the actual forward-wall supported configuration | Import the existing receiver arrangement and retained support/contact law into the common assembly. Demonstrate equilibrium, support reactions and contact changes; no overhead or floor-supported replacement. Dynamic harness refinement remains R20–R21. |
| R13.17 | Enable the joined chain in the owned runtime | One clock, authoritative state and event ordering across rope, storage, drive and body; legacy-disabled equivalence, validated configuration and full serialized restart including controller boundaries. Experimental scripts alone are insufficient. |
| R13.18 | Qualify nominal hold, retrieval and stop | Complete useful-duration supported hold/motion/stop scenarios for the declared person/carried masses, including 120 kg person input; report motion, loads, work/heat and numerical accuracy. Do not claim control tuning or launch integration, which remain later checkpoints. |

## R13 acceptance

| ID | Name | Required completion evidence |
|---|---|---|
| R13.19 | Run the coupled R13 fault campaign | Exercise drive disconnection, brake/limiter switching, supply/command loss, slack pickup and finite-end faults in this joined chain. Preserve physically failed outcomes and verify event/restart consistency. Whole-project compound faults remain R27. |
| R13.20 | Run coupled refinement and performance qualification | Repeat critical nominal/fault cases at finer mesh, timestep and event tolerances; quantify peak/trajectory errors and runtime at useful duration. Any acceleration must reproduce the accepted reference within declared budgets. |
| R13.21 | Run full regression and evidence/visualization audit | Full latest-source regression, source-bound reproducibility, interface and ledger audit; inspect saved-state visuals for geometry, forces and events. Record limitations and ensure reports do not substitute component passes for integrated evidence. |
| R13.22 | Issue the R13 integration seal | Reconcile every substep and original D1–D5/E1–E2 gate, document the enabled model and provisional parameter envelope, produce the checkpoint commit, and only then advance to R14. No physical-use qualification implied. |

## Mapping to the original closure gates

| Original gate | Numbered work |
|---|---|
| D1: common inertia assembly | R13.09–R13.10, R13.16–R13.17 |
| D2: distributed outer spans | R13.06, with R13.03 and R13.20 refinement |
| D3: finite inventory events | R13.08 |
| D4: actual multi-turn routing/storage | R13.05–R13.07 |
| D5: electrical/drivetrain join | R13.11–R13.15 |
| E1: supported configuration | R13.16–R13.18 |
| E2: seal campaign | R13.19–R13.22 |

R13.01–R13.04 address the numerical bottleneck underlying these integrations.
The prior 20–60 hour estimate is a low-confidence planning guess, not measured
task-by-task scheduling evidence. This breakdown defines scope and stopping
points; it does not validate that estimate.
