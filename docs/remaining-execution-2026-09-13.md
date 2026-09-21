# Remaining execution plan — 13 September 2026

This is the residual work, not a new numbering system and not a claim that
historical components need rebuilding. Canonical names and acceptance criteria
remain in [remaining-checkpoints.md](remaining-checkpoints.md). All parent R
gates below remain open. Component passes retain their recorded scope.

For the 21 September finite-receiver/brake continuation, use
[current-simulation-status.md](current-simulation-status.md). The historical
checkpoint below is retained for provenance, not presented as the newest
result. The exact parent completion tasks in the table still apply.

Latest prior checkpoint: `c672e0f`, a preloaded translating 160 kg model lifted
about 3 cm, stopped and handed over to a brief brake-only hold. The 428-test
experimental regression passed. That does not establish launch, full travel,
spatial convergence, rotating harness motion, endurance or real hardware ratings.

## Exact remaining completion tasks

| ID | Remaining completion task |
|---|---|
| R01 | Restart the joined guide/cable world, including reversal and exhaustion. |
| R02 | Integrate finite-radius guide contact; establish geometry convergence. |
| R03 | Integrate guide friction, slip and heat with passive limiting cases. |
| R04 | Integrate compliant terminations, retention loss and overload. |
| R05 | Resolve launch/retrieval routing and join finite storage, radius, inertia and capacity. |
| R06 | Complete clutch/brake/limiter lifecycle, actuator timing and faults. |
| R07 | Complete motor/gearbox loss, backlash, compliance and thermal duty. |
| R08 | Couple isolation, regeneration, dump/BMS and power-loss faults. |
| R09 | Qualify slack, pickup and retrieval with spatial and time refinement. |
| R10 | Qualify distributed 2D cable, sag and obstacles; recover 1D limits. |
| R11 | Qualify 3D cable and guide paths; justify bending/torsion/self-contact omissions. |
| R12 | Resolve failed spatial comparisons and establish practical verified runtime. |
| R13 | Seal the selected cable–guide–termination–storage–drive–body integration. |
| R14 | Join projectile flight to actual payout on one clock. |
| R15 | Join capture, retention, rebound and engineered-receiver failure. |
| R16 | Run attachment uncertainty and failure campaigns; no arbitrary-wall claim. |
| R17 | Complete environment and collision integration. |
| R18 | Include structural/mount compliance and reaction loads. |
| R19 | Complete parameterized articulated-body motion and joint constraints. |
| R20 | Complete harness routing, strap load sharing, sliding and body contact. |
| R21 | Compare harness positions, fit, posture and clearance. |
| R22 | Complete restartable launch/retract/stop phases, delays and interruption. |
| R23 | Test measured-state control, sensor faults and common-mode blind spots. |
| R24 | Qualify startup, brake release, motion, stopping and disturbance control across the operating envelope. |
| R25 | Run continuous single-line launch-to-stop scenarios without resetting state. |
| R26 | Run dual-line/asymmetric scenarios with shared body and power. |
| R27 | Run integrated and compound-fault campaigns. |
| R28 | Run worst-case, uncertainty and endurance campaigns. |
| R29 | Audit shared clock, ownership, conservation, restart, independent solvers and runtime. |
| R30 | Unify dimensions, units, parameters, provenance and reconfiguration. |
| R31 | Finish market/custom-manufacturing feasibility dossier; distinguish published data from vendor confirmation. |
| R32 | Compare whole designs against performance, mass, heat and cost. |
| R33 | Finalize measurement, calibration and held-out-validation protocols/import tools. |
| R34 | Acquire and qualify real measurements; external interaction required. |
| R35 | Calibrate and assess identifiability using the qualified calibration split. |
| R36 | Validate against untouched physical measurements and record discrepancy. |
| R37 | Finish synchronized full-state 3D visualization. |
| R38 | Finish validated solver-backed design/scenario editing and comparisons. |
| R39 | Complete reproducible release, benchmarks, exports and user documentation. |
| R40 | Final acceptance audit; empirical acceptance requires R34–R36. |

## Execution order and next named substeps

1. **R22.a — powered-motion controller-boundary restart.** Persist physical
   state, original energy reference, command history, policy coefficients,
   reference timing, grid and numerical/source identity. Check exact uninterrupted
   versus split execution and reject malformed or incompatible resumes.
2. **R24.a — powered startup and brake release.** Start from the actual unloaded,
   brake-held endpoint, preload through actual current/mesh state, and release
   only when the load-transfer criterion is met. Refine and test failed preload.
3. **R22.b — operational supervisor restart.** Include phase, held command,
   timers, sensor history and guard dwell through startup, stopping and handover.
4. **R09–R13 residual integration**, using the existing reference/production
   alternatives. First establish spatial-error budgets and isolate physical
   modelling error from solver error. No repeated long tighter-tolerance run
   without a new falsifiable diagnostic. Complete relevant R01–R08 interfaces.
5. **R14–R23 remaining joins**, followed by final **R24** acceptance.
6. **R25–R29** continuous system campaigns and qualification.
7. **R30–R33** final contract/feasibility/measurement seals. Work on inputs and
   feasibility earlier whenever those decisions constrain integration.
8. **R37–R39** provisional full-system viewer, explorer and reproducible release.
9. **R34–R36**, when real evidence is supplied, then **R40** acceptance.

R22.a is a bounded software dependency, not justification to postpone spatial
integration indefinitely. It does not close R22 or qualify a deployable controller.
Do not treat R34–R36 as the only remaining obstacles: substantial computer work
is still open. No purchases, physical trials or supplier messages are authorized.

Each substantive checkpoint needs a report, prospective checks, retained failure
evidence, proportionate regression and a Git commit. No finite scenario list
proves all physical cases. Test counts from different branches must not be added
to manufacture an integrated validation count.

## Execution receipts

- `7328608`: this exact residual plan recorded before implementation.
- `c4c7672`: R22.a bounded powered-controller restart verified; three nonlinear
  numerical settings reproduce uninterrupted results exactly, 441 tests pass.
- `d128788`: R24.a bounded actual-state startup verified: nominal and half-step load
  transfer pass, insufficient current retains the brake, 447-test regression
  passes. See [r24-startup-preload.md](r24-startup-preload.md).

R22.b.1 now verifies startup-supervisor restart, including mid-dwell and the
release decision, repeated JSON restores and fresh-interpreter continuation.
The retained raw tuple/list comparison failure and canonical reassessment are
documented in [r22-startup-supervisor-restart.md](r22-startup-supervisor-restart.md).
The final source-frozen regression passes 456 tests, no failures or skips.

R22.b.2 now also passes brake-handover restart through guard dwell, disconnect
decision and hold. Missing observations produce refusal without disconnect.
Nominal historical parity and fresh-process checks pass; 461 source-frozen
software tests pass. See [the R22.b.2 report](r22-brake-handover-supervisor-restart.md).

Next is **R22.b.3** (joined phase origins/history and a freshly generated full
lifecycle), followed by the
named R09–R13 residual integration work. These
receipts do not close parent R22/R24 or establish all computer work complete.

R22.b must specifically preserve the phase-local reference origin (the current
powered reference assumes the original motion origin), sampled guard dwell,
held command, scheduled next tick and sensor/history state. A physical checkpoint
alone cannot supply those policy values. Requalification must include a fresh
updated-source motion/stop/brake/startup prefix and interruption in each phase;
the old prefix must not be silently relabeled as a new-policy run.

## 16 September continuation receipts

- `d66c3cb`: R22.b.3 implementation and 468-test regression; fresh two-cycle
  physical/restart campaign still running, not declared complete.
- `4f14583`, `878b8d7`, `41b0547`, `29b7341`: directional flux, retained slack
  failures, independent endpoint comparison and ALE conservation screen.
  The subsequent combined regression passes 484 tests with unchanged sources.
- `3375c46`: exact pickup-front oracle and diagnostic of the retained strict
  pointwise-monotonicity failure; no blanket slack/3D acceptance.
- `e24b12f`: 216 necessary drivetrain-sizing combinations with four algebraic
  tests; exposes current/voltage/heating constraints, not component approval.

The program remains computer-work limited, not yet external-evidence-only.
R22.b.3 subsequently completed: `work/r22-motion-lifecycle-v2/summary.json`
passes exact two-cycle trajectory/snapshot replay and all four fresh-process
checks, with unchanged sources. Continue the named R09–R13 residual integration;
do not reopen the bounded lifecycle pass as an endless controller-wrapper task.
Parent R gates are unchanged. Next integration must address front/force/error
budgets explicitly, then qualify any selected directional/compiled backend
through source-bound events and the supported/rotating system. Historical
failures and non-adopted candidates must remain distinguishable.

## Rotating local-flux integration receipts (16 September)

- `aa4b7e2`: full 0.7 s, 25:1, disturbed-cable rise/stop passes at 16/32 cells;
  still fixed carrier orientation and exact-state control.
- `533acd1`: actual rotating annular inventory joined to spatial material flow;
  signed payout/retrieval, mesh/time/solver and conservation gates pass within
  the soft-material 50 ms interface fixture.
- `5216e80`: actual-current, geared rotating inventory and instantaneous Coulomb
  ports; ten short powered/isolated open-port trajectories pass.
- `6034fff`: exact clutch/brake/both locked coordinates and nine short refined
  trajectories pass. This does not yet include lock/slip event localization.

Next computer work remains, in order: qualify the same-equation faster rotating
inventory calculation; implement and qualify fixed-slip and lock/release event
continuation; establish practical full-stiffness rotating integration and useful
loaded travel; bind restart/state/parameter provenance to that backend; join
finite guide/contact and the existing articulated body/harness components;
then run the named remaining integration, fault and whole-system gates above.
These are enabling steps under R09–R13, not replacements for the stable R IDs.
No human-only blocker has been reached. The full R40 acceptance gate remains open.
