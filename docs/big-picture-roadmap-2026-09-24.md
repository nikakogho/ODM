# Big-picture audit and executable roadmap — 24 September 2026

Status: approved by the user's “go ahead” on 29 September 2026. Execution
starts with N01; progress is in `n-programme-progress.md`. Audit source: `aa15982`.
The N identifiers below are stable execution milestones, **not replacements
for R01–R40**. Historical passes, failures and parent R obligations remain.
Saying “through N07” means finish N01–N07, with evidence and a commit at each.

## 1. Bottom line

We have a substantial simulation research and component library, several
checked reduced 3D motion demonstrations, and partial detailed integrations.
We do not have one fully qualified, configurable launch-to-capture-to-retrieve
dual-line machine. We do not yet have a defensible cheap/light complete design.
We do not have measured validation of the proposed assembly.

The main remaining work is integration, deciding on a coherent physical
architecture, and demonstrating useful performance across a declared envelope.
It is not inventing more isolated tests or indefinitely polishing one cable
benchmark. Useful existing work should be reused, not restarted wholesale.

There is no honest percentage-complete estimate: the missing joins and design
feasibility have more uncertainty than the amount of existing code suggests.

## 2. What exists, and how far it supports a claim

| Area | Existing evidence worth reusing | Remaining boundary |
|---|---|---|
| Requirements and inputs | Bought parts identified; 120 kg person separated from equipment; geometry, mass/tensor and provenance tools | Several architecture families and provisional geometries coexist; not one complete configuration |
| Reduced 3D motion | Approximately 0.5 m wall-supported ascent, explicit loads/drive states, stop/fault cases, editable harness pickup | Pre-attached/supported boundaries and short motion; not full launch, travel or arbitrary wall attachment |
| Detailed equipment/person dynamics | Rotating inventory, actual-current drive, hybrid modes, finite receiver, body/strap joins and short transfer traces | Different experimental branches have different fidelity, state definitions and unresolved numerical gates |
| Brake transfer | Actual-state unloading, guarded isolation and brief holding, including delayed-brake branch | Not indefinite support, all duties, all faults or measured actuator performance |
| Cable | Independent laws, mass/energy accounting, slack reference, normal-mode diagnosis | Corrected fixed-material model is not payout/person integration; spatial velocity qualification remains failed |
| Latest re-tension result | Three 100 ms, 16-segment runs; two successive temporal comparisons pass | Not all slack events, longer duration, spatial convergence or full-system qualification |
| Launch/receiver | Flight, capture, compliance, keeper and uncertainty components; explicit incompatible-routing screens | No sealed launch-to-retrieval chain using the same physical storage and drivetrain |
| Harness/structure | Parameterized body proxies, static routed straps/yoke, preliminary structural checks | Full moving strap/contact/fit validation and realistic compact packaging remain |
| Parts feasibility | Gearbox/brake/limiter screens and conditional mass/torque envelopes | No final BOM, credible total price, confirmed fits or measured performance |
| Interface and release | Saved-state 3D replay, reduced explorer, environment preflight and restart tools | Existing viewer is not the new cable correction or complete future system |
| Validation infrastructure | Configuration-bound imports, uncertainty and leakage checks, protocol draft | No actual calibration/held-out assembly data |

Evidence anchors: [current status](current-simulation-status.md),
[E03–E07 report](e03-e07-checkpoint-status.md),
[latest cable result](r30-increment-refinement-diagnosis.md),
[routing incompatibility](r05-launch-routing-reconciliation.md),
[mass/inertia audit](r30-equipment-inertia-audit.md),
[combined parts screen](r32-combined-caliper-envelope.md), and
[validation draft](r33-validation-protocol-draft.md).

The latest focused regression is 60 passing tests. The historical 766-test
experimental and 1,356-test reduced-package receipts cover different source
states/suites. They must not be added or called a current whole-system pass.
This roadmap audit did not rerun those physics campaigns.

## 3. Work that could be wasteful or counterproductive

1. **Chasing every cable-node velocity before testing design consequences.**
   The 1024/2048 linear diagnostic still differs by 2.14e-4 m/s against its
   1e-4 gate. That failure is real. It does not yet establish an unacceptable
   body motion, anchor load or stopping prediction. Establish those effects
   before making an ever-larger cable mesh the critical path. Do not relabel
   the old gate as passed or claim spatial convergence from an output subset.
2. **Repeating tighter time integration for a diagnosed spatial error.**
   The independent normal modes reproduce the mesh discrepancy. Another
   tolerance-only run needs a different, falsifiable question.
3. **Treating a soft numerical fixture as actual cable qualification.**
   The recent EA=10,000 N fixture and older 2.5 MN cable input are different
   parameter regimes. Both are provisional. A pass in one cannot validate the
   stiffness, event bandwidth or runtime of the eventual rope.
4. **Maintaining several competing full solvers indefinitely.** Keep an
   independent oracle, but select one integrated runtime. Reconcile physical
   state and mass matrices explicitly rather than adding more wrappers around
   incompatible models. Preserve failed branches as evidence, not active defaults.
5. **Optimizing an infeasible package.** The old 40 kg tensor did not fit an
   illustrative compact box. The conditional brake/gearbox survivors needed
   only 8 kg for much of the remaining kit. Those are reasons to inventory and
   redesign now, not assume a cheap custom part will repair the design later.
6. **Letting launch and retrieval quietly use different machines.** Existing
   screens show large inertia and tail-work incompatibilities. One physical
   cable route, load path and store must work across the entire sequence.
7. **Counting component tests as integration progress.** Every substantial
   change must either unlock a named scenario, reduce an important uncertainty,
   or change a documented design decision. More tests alone are not a milestone.
8. **Heavy full regressions after trivial changes.** Use targeted checks per
   change and full applicable suites at integration/release seals. Discover and
   reconcile test IDs; do not silently omit suites or count duplicate IDs twice.
9. **Premature visual polish, tissue modelling or detailed custom gearing.**
   First make the basic physical route feasible and visible. Add detailed contact,
   structural or tissue models only for declared outputs and supported inputs.
   Full 3D does not mean atomistic simulation of every component.
10. **Repeated planning resets.** This plan makes a real change in execution
    priority; it must not become another report followed by the same indefinite
    cable investigation. Keep these milestone IDs fixed and track completion.

The [approved engineering-first reset](engineering-model-reset.md) already
called for output-based fidelity and investigation budgets. The next work
should enforce that policy rather than merely cite it.

## 4. Scope and feasibility decisions

### Fixed versus provisional

- Fixed bought constraints: two Flipsky 63100 140 KV motors and the listed
  controller/remote/module. Exact physical revisions and shaft variants are
  unknown, so public bounds may be used but identity must not be invented.
- Fixed load requirement: include a 120 kg person. Equipment mass is calculated
  from the design; it is not permanently fixed to 40 kg.
- Provisional screening targets already in the repository: 16 m useful line,
  0.5 m/s line speed and a 40 kg equipment budget. They are useful search
  coordinates, not user-confirmed performance or ergonomic requirements.
- “Cheap” has no numerical ceiling yet. Report total estimated cost ranges,
  mass/performance tradeoffs and unpriced items; do not manufacture a budget
  or force a single winner. Buying nothing is always permitted.
- Engineered receivers are the current tractable attachment candidate.
  Arbitrary unprepared walls are **not solved** and must not be implied by a
  receiver demonstration. A “go ahead” here continues that candidate while
  preserving arbitrary-wall attachment as an unresolved scope distinction.
- Keep ground/wall-supported motion and free suspended motion as separate
  scenarios. An invisible brace cannot stand in for a wearable working alone.
  A free-suspended case may fail; that is a useful result, not permission to
  add a hidden support or change the requested outcome.

### Why early whole-device feasibility matters

For an illustrative 160 kg total mass in a vertical static one-line case,
weight is about 1,570 N and a 70 mm drum needs about 110 N m before losses.
At 0.5 m/s vertical motion, ideal lifting power is about 785 W. These are
algebraic necessary bounds, not a motor/gearbox qualification. Inclined lines,
acceleration, braking and fault load redistribution can increase demands.

Public sources rechecked for this audit: the
[Mito PLF table](https://www.nbmito.com/product/straight-tooth-series/plf-series-planetary-gearbox.html)
still lists two-stage 25:1 PLF80/90 at 142 N m and 4.5 kg, and PLF120 at
280 N m and 8.8 kg. That illustrates torque-versus-mass pressure; it does not
select these parts or establish price, thermal duty or mounting suitability.
The table's malformed inertia unit must not be silently corrected.
[Mach III's limiter guidance](https://www.machiii.com/products/nema-frame-mechanical-friction-torque-limiter/)
distinguishes momentary overload protection from continuous slip/tension duty.
A torque limiter, commanded disconnect, holding brake and service brake are
not automatically interchangeable. This is not a general product ban.

Feasibility outcomes must be **rejected**, **conditional candidate**, or
**evidence-supported within a stated envelope**. Missing data is unresolved,
not zero mass/cost/loss/delay. A custom component requires plausible geometry,
materials, manufacturing processes, interfaces, tolerances and required ratings;
generic “a factory can make it” is not supporting evidence.

## 5. Exact remaining execution milestones

Every milestone below is open as a full deliverable. Existing substeps are
reused and credited, not rerun merely to rename them. Execute in numbered order;
within a milestone independent checks may run together if host resources permit.
If an earlier candidate is rejected, retain the counterexample and feed the
finding back to N02/N03 rather than silently mutating a successful trajectory.

### N01 — Freeze the mission, evidence inventory and acceptance contract

Map each required output/scenario to its current implementation and witness
artifact. Record source/configuration hashes and known failures. Declare
parameter ranges, mission lengths/durations, accuracy budgets and runtime budgets
before new results. Separate modelling, numerical and measurement uncertainty.
Retain historical limits; a new decision-specific limit is a separately named
prospective protocol, not a repair of a failing historical test.

**Done:** machine-readable requirement/scenario/claim ledger, no orphaned R
obligation, one reproduction command per credited capability. Include 60/90/120 kg
person probes as test points, not a claim that those exhaust body variation.
**R mapping:** R29, R30, R32, R40 planning.

### N02 — Whole-device go/no-go bounds and architecture comparison

Compare winding drum and traction-plus-storage routes under the same launch,
hold, retrieval, stop, reuse, one-line and dual-line demands. Include launch
energy/recoil, retained inertia/drag, cable storage/bend constraints, line angle,
gear speed/torque, battery/current/regen, thermal duty, mass, packaging and cost.
Reuse the existing analytical screens, filling their missing common inputs.

**Done:** reproducible candidate/rejection table and dominant constraint for
each rejection. At least one conditional route must survive before expensive
detailed integration is justified. If none survives, try changes to unbought
parts/layout within the declared envelope and report a constraint conflict if
the fixed requirements still cannot be met. Do not tune requirements to pass.
**R mapping:** R05–R08, R14, R31, R32.

### N03 — Select a simulation architecture and concrete provisional package

Choose a conditional reference and retain a comparator where the choice is
uncertain. Specify the cable route in every phase; physical shaft/inertia graph;
brake/limiter/disconnect locations; storage/changeover; receiver; battery;
person/harness pickups; and component geometry. Build a complete mass/COM/inertia
inventory and catalogue/custom-part dossier. Select for simulation, not purchase.

**Done:** no missing load or tail-power path, no mass counted twice, no unexplained
8 kg miscellaneous bucket, no shaft fit assumed from the old Gemini dimensions.
Unknown ratings carry explicit bounds and supplier questions. A feasible layout
and conservative envelope are distinguishable from a confirmed manufactured BOM.
**R mapping:** R01–R08, R18, R21, R30–R32.

### N04 — One owned state, parameter contract and restartable runtime

Select the runtime using existing reduced/variational/component evidence and a
small integration benchmark. Define ownership of cable material, rotor/body
energy, physical heat, numerical error, contact, electrical state and clock.
Adapt reusable modules; do not build a new general-purpose simulator. Derive
geometry/inertia from inputs and solve a fresh admissible initial state when
inputs change. Preserve real strap rest lengths and support boundaries.

**Done:** units/frame/ownership checks, changed-input cases, impossible-initial-
state rejection, source-bound restart and an independent port-work test. One
canonical scenario command; incompatible state layouts cannot be substituted.
**R mapping:** R01, R12, R13, R22, R29, R30.

### N05 — Geometry-consistent supported retrieve/stop/hold vertical slice

Reuse the supported benchmark with the selected hardware topology and actual
provisional mass layout. Run preload, brake release, useful movement, stopping,
unloading and brake-only hold. Make support/contact visible. Start reduced where
its validity is declared; label that fidelity, do not call it the final model.

**Done:** actual simulated motion, load/current/heat histories and a readable
3D replay; time refinement, restarts across switches, weak-brake/failed-preload
counterexamples. Complete an entire useful segment, not another microsecond
interface run. Nominal engineering limits must pass or expose a design failure.
**R mapping:** R06–R08, R13, R19, R22, R24, R37 incremental.

### N06 — Join launch, actual payout and receiver capture

Use the same store, cable and rotors as retrieval. Couple projectile flight,
recoil, drag, payout work, finite capacity, capture/rebound, keeper timing and
receiver compliance. Include hit, miss, partial capture, early command loss,
end-of-line and interrupted deployment. No teleport, rethread or energy reset.

**Done:** one-clock physical traces with force/work/reaction closure, event/time
refinement, zero-drag ballistic limit, and input/output state compatibility with
N05. A failure during capture is an outcome, not an endpoint declared successful.
**R mapping:** R04, R05, R14–R16, R22.

### N07 — First continuous single-line launch-to-stop mission

Join N06 to preload and N05 through explicit synchronization/engagement and
load transfer. Run both the nominal receiver case and a miss that prevents
loading. Preserve absolute time, all material inventory and complete controller
history. This is an early engineering integration milestone, not final fidelity.

**Done:** one restartable trace from before launch through capture, movement,
stop and hold, with a phase-labelled replay. Fault detection must affect actual
actuator dynamics; appending an alarm to a precomputed nominal path is insufficient.
**R mapping:** R13–R16, R22, R25, R29, R37 incremental.

### N08 — Decide exactly which cable detail changes engineering conclusions

Compare reduced and resolved references on selected mission subcases: long-line
launch, sag, slack pickup, abrupt stop, asymmetric pull and support loss. Measure
peak endpoint/receiver/harness force, body pose/speed, stopping distance, impulse,
current and capture outcome, alongside cable shape/velocity. Include stiffness,
density and damping ranges rather than only the recent soft fixture.

**Done:** a discrepancy/decision table says where reduced physics is adequate,
where more detail is mandatory, and where evidence remains inconclusive. Preserve
the failed old nodal velocity criterion. If waves materially affect a decision,
they stay on the critical path; small displacements alone do not excuse them.
**R mapping:** R09–R12, R28, R29.

### N09 — Qualified distributed 3D cable with moving material and guides

For the required regimes, select a spatial method using bounded comparisons of
the existing nodal/variational candidates and, only if justified, a higher-order
or adaptive alternative. Integrate finite payout/retrieval, slack, geometry,
termination and guide contact with the selected runtime. Reconcile lumped versus
distributed mass; assess bending/torsion/self-contact for actual routes.

**Done:** 1D/2D limiting cases, curved equilibrium, bidirectional transport,
slack/re-tension, reversal/capacity/contact cases, independent reference checks,
mesh/time/event/energy gates and practical mission runtime. New detailed state
must reproduce appropriate reduced limits. This is where the final distributed
3D requirement is met; N08 does not waive it or silently close failed R gates.
**R mapping:** R01–R05, R09–R13.

### N10 — Complete physical drivetrain, power and thermal fault paths

Close gaps in backlash/compliance, quadrant-dependent motor/gear losses,
clutch/limiter/brake slip and delays, independent holding, bus capacitance,
regeneration/dump/BMS/contactors and temperature-dependent duty. Reuse validated
laws; add detail only where the selected assembly requires it.

**Done:** positive/negative speed and torque cases, zero-command versus power-
disconnection distinction, rated/peak/thermal limits, brake fade/wear and failed
actuator cases, no unowned heat or electrical energy. Apply faults to mechanics.
**R mapping:** R06–R08, R18, R27.

### N11 — Detailed body, harness, structure and environment join

Use configurable articulated segments, joints, actual provisional component
positions and elastic routed straps with sliding/contact where relevant. Include
wall/ground/obstacle reactions, receiver/mount compliance and wind/temperature.
Compare pickup positions, fit and posture without treating the old yoke as fixed.

**Done:** transformed force/moment and joint constraints, strap load-sharing
and contact refinement, clearance/intersection checks, structural load screens,
mass/inertia consistency, and independent mirrored/rotated cases. Report pressure
as an unvalidated mechanical output, not an injury threshold or human-use claim.
**R mapping:** R17–R21, R30, R32.

### N12 — Measured-signal controls and actual fault responses

Join hand commands, sampling, delays, sensor/estimator state, mode sequencing,
brake release/transfer, asymmetry and disturbance control. Explicitly model noisy,
biased, stale and missing observations; keep the common-mode blind spot visible
until a proposed redundancy/diagnostic actually addresses it.

**Done:** no undeclared exact-state feedback, fresh-process restart in every
phase, failed-preload inhibition, stable nominal mission tracking and measured
physical stop/recovery/failure outcomes under sensor and command faults.
**R mapping:** R22–R24, R27.

### N13 — Full-fidelity single- and dual-line missions

Repeat the complete mission with N09–N12, then both lines sharing one body,
harness, battery and environment. Include unequal launch/capture timing, unequal
length/angle, one miss, one retained line, slack one-side and intentional asymmetry.

**Done:** no artificial equal load split, no duplicate battery capacity or body
mass, event/restart/time/mesh checks and credible actual geometry. Earlier N07
remains a reduced integration witness, not the evidence for this milestone.
**R mapping:** R25, R26, R29, R37 incremental.

### N14 — Operational envelope, compound faults and endurance

Run the declared useful line/travel/speed/duty, worst-case 120 kg person plus
calculated equipment, parameter extrema and seeded uncertainty samples. Include
line/support/attachment loss, jam, depleted/full battery, communication failure,
hot/worn brake, asymmetric actuation and credible combinations. Extend holds and
repeat cycles far beyond the historical short-motion windows.

**Done:** preregistered scenario manifest with no missing cases; converged
important peaks/events, thermal accumulation/cooldown, distributions and failure
regions. Simulation sampling is not an empirical success probability. Refine
critical boundary cases instead of spending blindly on thousands of easy cases.
**R mapping:** R16, R24, R27, R28.

### N15 — Whole-design feasibility and design choice revisited with dynamics

Feed N13/N14 demands into gearbox, brake, battery, cable, structure, harness,
storage and cost selection. Check continuous versus peak torque, dynamic energy,
inertia, bearing/shaft fits, manufacturability, tolerances and packaging together.
Compare mass/cost/performance tradeoffs; use sensitivity to prioritize unknowns.

**Done:** at least one conditional design meets the declared simulation envelope,
or a reproducible no-feasible-design finding with minimum required tradeoffs.
Every unresolved part rating/quote is visible. A changed candidate must repeat
affected mission tests; old passing motion cannot qualify new geometry or parts.
**R mapping:** R18, R21, R30–R32.

### N16 — Independent integrated verification and runtime seal

Audit one shared clock, state ownership, mass/momentum/angular momentum/energy,
event continuity, restarts, dimensional limits, frame covariance and independent
solver/reference agreement. Discover all applicable tests and run source-frozen
full regressions. Profile actual full missions and compare optimizations at the
same settings, including load/save/postprocessing time.

**Done:** traceable pass/fail coverage, no hidden skipped cases or stale manifest,
retained failures, repeatable performance and documented validity envelope. A
successful numerical solve is separately labelled from successful device behaviour.
**R mapping:** R12, R13, R29.

### N17 — Usable solver-backed 3D explorer and reproducible release

Finish the incremental viewer: editable dimensions/parts/fit/scenarios, actual
state-driven geometry, loads/units/events, support visibility, comparisons and
uncertainty. Input edits regenerate geometry, initialization and simulation;
stale results are invalidated. Package tested environments and one-command runs.

**Done:** UI/solver parity tests, invalid-input tests, replay spot checks against
saved numbers, usable narrow/wide views, fresh-environment reproduction, offline
documentation and exported reports. An animation never runs after a solver
failure as if it were a valid trajectory. A fresh venv is not a clean-OS test.
**R mapping:** R30, R37–R39.

### N18 — Measurement-ready software completion and external handoff

Bind the existing measurement protocols/importers to the final states and outputs.
Prepare parameter-identifiability analysis, calibration and held-out pipelines
with explicitly synthetic diagnostic records. Include bad-data, clock, unit,
leakage and uncertainty tests. Produce a ranked missing-evidence list and exact
vendor questions/drawing requirements; do not send messages or order parts.

**Done:** all currently accessible computer work above is accounted for, a
provisional full-system release exists, and every remaining blocking claim names
the specific unavailable observation/document, required format and why public
sources or parameter bounds cannot substitute. This is the intended autonomous
stopping point, not empirical R40 completion.
**R mapping:** R33, R34 intake tooling, R35/R36 software, R39, R40 pre-audit.

### N19 — Acquire and qualify missing real evidence — external dependency

The user or a qualified provider supplies exact bought-item identification,
required assembly geometry and applicable bench/supplier measurements. Start
with off-body, contained component/surrogate evidence, not a person supporting
themselves with an unvalidated mechanism. This roadmap is not a physical test
authorization or detailed hazardous operating procedure.

**Done:** provenance, configuration, instrumentation, uncertainty, timebase and
calibration/held-out grouping pass the existing import quality gates. Public
data already accessible to the assistant is gathered before asking the user.
**R mapping:** R34.

### N20 — Calibrate and establish identifiability — computer work after N19

Fit only the designated calibration partition, preserve correlated uncertainty,
test parameter distinguishability and retain alternative explanations.
**Done:** frozen calibrated model plus parameter/structural uncertainty; no
claims of uniquely measured parameters from an underdetermined fit.
**R mapping:** R35.

### N21 — Held-out physical validation and discrepancy repair

Compare untouched real cases against preregistered outputs and error budgets.
Retain failed channels/configurations. Data used to repair the model becomes
development data; request new untouched evidence where needed.
**Done:** physical validity envelope supported by held-out measurements, or a
specific unresolved discrepancy and new evidence requirement. Not blanket safety.
**R mapping:** R36; may loop through N19/N20 and affected integration milestones.

### N22 — Final R40 acceptance and calibrated release

Review every original obligation against the integrated, calibrated simulator.
Refresh the viewer, scenarios, tests and reproducible package with verified
parameters. List unsupported environments/behaviours rather than universal claims.
**Done:** all requested claims are supported or explicitly negotiated as outside
scope; the final detailed 3D simulation's numerical and empirical envelopes are
clear. Hardware approval/human-use certification is a separate endeavour.
**R mapping:** R37–R40 final acceptance.

## 6. Execution rules after “go ahead”

1. Work through N01–N18 without requesting approval at each internal checkpoint.
   Do not stop merely because a commit passed or a nominal case failed. Diagnose,
   change unbought candidates within scope, rerun the affected tests and continue.
2. At each N checkpoint: commit code/docs/evidence, report what changed, tests,
   scenario outcomes, runtime, remaining uncertainties and next milestone.
   Intermediate updates keep the user informed; they do not demand supervision.
3. Every solver investigation begins with a falsifiable question, a small test,
   a decision it could change and a cost ceiling. Start with the existing
   10-minute/case and 30-minute/investigation exploratory budgets. Exceeding them
   triggers a documented cost/benefit and method review, not automatic endless
   refinement. Justified longer mission/regression campaigns get explicit budgets
   and resumable state. Budgets are reviews, not excuses to mark a failure passed.
4. Freeze thresholds before runs; retain old failures. A failed design and a
   defective solver are different outcomes. Use an independent calculation to
   discriminate them before changing a model or controller.
5. Missing dimensions use explicit provisional ranges and sensitivity studies.
   Never retrofit data into old trajectories, assume zero losses/costs, or claim
   a catalogue maximum is a measured assembly limit. Exact dimensions can be
   entered later without source edits.
6. Only one main integration path and one independent reference path remain
   active. Park other variants with their evidence. New fidelity must answer
   a named engineering question; no unrelated general-purpose solver project.
7. Stop for user input only when a needed action is outside current capability
   or authority, evidence is genuinely inaccessible, or a constraint conflict
   requires changing a fixed user requirement. Explain what was tried, what
   remains possible and the smallest specific action needed. Numerical difficulty
   alone is not a human-only blocker. Conversely, do not promise mathematics
   guarantees every design or algorithm will succeed.
8. No buying, supplier messages, fabrication, physical launch/load tests or human
   trials are authorized by “go ahead” on this software plan. Prepare requests
   and collect public information; ask only when external action is necessary.

Expected path: N01–N03 feasibility and coherence; N04–N07 an actual continuous
engineering mission; N08–N13 required fidelity and full integration; N14–N18
qualification, design tradeoffs, interface and evidence-ready handoff. N19 is
the expected external boundary. If relevant data already exists and is accessible,
use it and continue into N20/N21 rather than artificially waiting at N19.

This is substantial multi-checkpoint engineering work, not one final patch.
An hours-to-finish estimate before N02/N04 would be guesswork. Measure actual
throughput there, forecast remaining work by milestone, and update the forecast
after each integration seal. The endpoint is evidence, not elapsed time.
