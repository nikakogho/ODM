# Computer-completable programme through R39

21 September continuation: the finite-receiver branch now preserves the
actual 120 kg person plus 40 kg equipment state through lift, attempted stop,
settling, finite brake application and powered unloading. The 1.5 s settling
criterion still fails after mesh/time refinement; four-point support has not
demonstrated a fix. Unloading transfers approximately 109.5 N m to the assumed
brake. A longer, independently audited guard window then permits ideal
isolation at 1.73 s and 20 ms of brake-only continuation. Missing observations
refuse isolation on the identical pre-switch physical trace. The complete
8/16-cell transfer comparison passes 14 checks, including cable shape,
material velocity and tension. See
[current status](current-simulation-status.md),
[unloading](r06-receiver-powered-unload.md), and the
[motor convention audit](r07-motor-convention-audit.md).
The [3D replay](r37-finite-receiver-replay.md) shows actual saved geometry;
the [brake catalogue audit](r31-brake-catalogue-audit.md) exposes a mass-budget
incompatibility in one off-the-shelf pairing and unverified actuation timing.
This is continuing R04/R06/R07/R12/R13/R20/R24 integration, not completion of
those parent gates. R40 remains open and computer work is not exhausted.

16 September update: R22.b.3 now passes the complete fresh two-cycle lifecycle,
exact split replay, four fresh-process checks and unchanged sources. Its bounded
receipt is [here](r22-joined-motion-lifecycle.md). Sparse full-motion mesh checks
and a 510-test regression also pass; directional cable/current and moving-body
port work are progressing separately. Parent R gates and the full R40 deliverable
remain open. The older entries below are historical receipts.

Newest continuation: R22.b.2 brake-handover supervisor restart passes nominal
and missing-observation cases, exact trajectory/state restoration and two fresh-
process checks. The missing-observation guard refuses disconnect through timeout;
461 source-frozen experimental tests pass. See
[R22.b.2 report](r22-brake-handover-supervisor-restart.md). R22.b.3 remains before
the planned return to residual spatial/cable integration; no parent gate closes.

Previous continuation: R22.b.1 startup-supervisor restart passes exact nominal and
weak-current comparisons at preload/dwell/release/hold boundaries, plus two fresh
interpreter checks. Original raw tuple/list historical comparisons remain failed
in their retained artifact; separate canonical reassessment passes without a
physics change. Final source-frozen regression: 456 tests pass. See
[R22.b.1 report](r22-startup-supervisor-restart.md). R22.b.2 and R22.b.3 remain
before returning to the named residual spatial/cable integration programme.

Latest 13 September 2026 continuation: exact residual tasks are now collected in
[remaining-execution-2026-09-13.md](remaining-execution-2026-09-13.md), preserving
all original R IDs. `c4c7672` verifies bounded powered-controller restart;
`d128788` verifies actual-state motor preload/brake release and insufficient-
current non-release. The final source-manifest audit passes 448 experimental
tests with unchanged sources. Reports: [R22.a](r22-powered-motion-restart.md),
[R24.a](r24-startup-preload.md). Next is R22.b operational-supervisor restart,
then residual spatial/cable integration. No parent R gate is closed and
computer-completable work remains before external measurements are the blocker.

Authorized 9 September 2026. Preserve the original R IDs and historical
component evidence. E07 is a reduced supported-motion release, not acceptance
of the integrated R programme. No physical tests, buying or vendor messages
are authorized by this simulation task.

## Execution and stopping rules

1. R24 initial repair: geometry-aware supported controller and counterexamples.
2. R01–R13 residual integration: reuse components, resolve routing and the
   missing moving mass/energy and drive/electrical interfaces. R13.03/.04's
   particular detailed solver stays parked unless a decision requires it.
3. R14–R23: continuous deployment/capture, environment, structure, body,
   harness and commands/sensing. R05 routing precedes the R14/R15 join.
4. R24 final acceptance, then R25–R29 full system campaigns and integration seal.
5. R30–R33 final parameter/provenance, feasibility and validation protocol.
   Inputs and feasibility screens inform earlier work, not only this final seal.
6. R37–R39 synchronized viewer, solver-backed explorer and reproducible release.
7. R34–R36 require qualified real evidence. Build their software contracts
   where useful, but do not fabricate data or declare physical validation.

Each checkpoint records its exact scope, tests, numerical/scenario failures,
assumptions, relevant visualization and commit. Partial substeps cannot close
the parent checkpoint. Failed cases remain in the evidence. No changed
thresholds after a run, prescribed body trajectories or equilibrium reset may
be used to manufacture acceptance.

## Provisional requirements, not user-confirmed specifications

Retain the previous engineering screening envelope: 120 kg person plus
separate equipment mass (40 kg reference); 16 m useful line; 0.5 m/s nominal
line speed. The current 0.5 m body-rise / ~0.15 m/s case is only a short-motion
regression. It cannot substitute for the complete duty campaign. The system
is scoped to engineered receivers, not arbitrary-wall attachment. Purchased
component identities in parts.md remain fixed; exact variants/data remain
open. All unbought parts and harness/routing positions remain candidates.

## Live checkpoint ledger

| Checkpoint | Status | Evidence |
|---|---|---|
| R24 initial repair | Verified for bounded supported cases; final R24 open | 4a53f3a implementation, 1,296-test regression, five motion cases, refinement and fault counterexamples; see r24-initial-control-repair.md |
| R05 routing screen | Analytical substep verified; parent open | 4f87a48; physical rotor graph exposes launch-inertia and static-tail incompatibilities; see r05-launch-routing-reconciliation.md |
| R05/R14 winding candidate | Variable-radius control-volume substep verified; parents open | Geometry, rotating rope inertia and signed material-energy port; two refined transfer cases and exact legacy-off final-state parity; see r05-winding-alternative.md |
| R06/R14 output brake | Fixed-fixture brake/automatic hold substep verified; parents open | Static 1600 N reaction fixture; continuous 100 N fault cases; retained timing/creep failures and separate repairs; 1,387-test full regression; see r06-output-brake-transfer.md |
| R01–R13 residual joined mechanics | Open | Historical passes retain only their original scope; routing screen is not dynamic integration |
| R07/R08 shared state | Fixed-housing electrical/gear substep verified; parents open | One motor rotor and shared midpoint power balance; retained roundoff failure and unchanged-gate repair; see r08-shared-electrical-gear.md |
| R07/R08/R14 actual-current transfer | Fixed-fixture common-stage substep verified; parents open | Current/mesh torque actually drives the winding benchmark; independent matrix exponential, exact restart, refined four-case isolation campaign and 1,407-test source-frozen regression; see r14-electrical-winding-join.md |
| R09 material-interface experiment | Unpromoted; parent open | 8bbabb7 / 083d68e / 6be4309: retained retrieval correction, translating-carrier mass/momentum tests and actual-current/clutch experiment; 13 focused tests; work/r09-interface-experiment.md; no enabled closed-cable world claim |
| R12 material runtime investigation | Fixed-outlet substep verified; parent open | db9bd15 / 78c8002 failures retained; local-coordinate repair gives exact complete-state backend agreement and 64/128-cell refinement within frozen limits; see r09-closed-material-and-runtime.md |
| R14 closed-material brake | Translating-carrier experimental substep verified; parent open | d20b7d3; coupled-mobility stop heat and momentum, static capacity/creep, disconnected gear, reference/compiled trajectory; 24 source-frozen focused tests; see r14-closed-material-brake.md |
| R14 closed-material environment | Continuous acceptance FAILED; investigation open | c7d6049; 2.30 J energy error and no quiet hold; true time/mesh diagnostics and collinear overlap retained; see r14-closed-environment-investigation.md |
| R11 self-contact | Fixed-material enabling component verified; parent open | 03e9a9e; potential gradient, force/moment, heat, mesh duplication and fixed-material dynamic refinement; 38 focused tests at that checkpoint; see r11-self-contact-enabling.md |
| R14/R15 continuous transfer | 1D fixed-fixture substep verified; parents open | ce04984; retained coarse failure, corrected lock constraint, timestep refinement, and late-engagement deadline failure; see r14-continuous-transfer-1d.md |
| R16–R23 integration | Open | No continuous deployment-to-loaded-body-motion claim |
| R06/R14 rotating hybrid lifecycle | Enabling component verified; parents open | 7d48550; static/slip transitions, event brackets and separate heat ledgers; 35 experimental tests; see r14-variational-hybrid.md |
| R19/R20 separate chassis and person | Enabling component verified; parents open | Independent 40 kg equipment and 120 kg rigid person, editable passive straps; 46 experimental tests, refined 0.2 s free fixture; no anatomical contact or ascent; see r20-separate-chassis-strap-fixture.md |
| R13/R19 rotating variational reference | Enabling component verified; parents open | Closed mass/energy/angular momentum, exact two-body joint, generalized static ports and actual-current join; 25 focused tests; no full lifecycle or harness claim; see r13-variational-rotating-winding.md |
| R14/R17 capture arrest and air | Experimental components verified; continuous gate open | Short capture-arrest candidate avoids previous overrun; 8 s no-air run does not achieve quiet hold; midpoint drag counterexample retained and quadrature repaired; 64 focused tests; see r17-air-and-capture-arrest.md |
| R14 pre-contact governor fixture | Bounded continuous 100 N fixture verified; parent open | 16/32-cell and half-step launch-to-hold lineages; retained contact and serialization failures; isolation and weak-brake counterexample; complete continuation schedules; see r14-runtime-and-approach-investigation.md |
| R24 final; R25–R29 | Open | Await complete model |
| R30/R32 | Open | E02 schema and earlier screens are partial inputs; no whole-design optimization acceptance |
| R30 winding/drive inputs | Shared parameter-mapping substep verified; parent open | Explicit JSON, derived reflected inertia, motor/drum geometric bounds, consistent standalone model constructors; see r30-winding-input-contract.md |
| R31 bought-component audit | Source-boundary substep documented; parent open | fce4ca8; motor shaft variants and transient ratings are not manufacturing inputs; see r31-bought-component-boundaries.md |
| R33 analysis tools | Enabling substep verified; final protocol open | 8797177 and 2a3ca57; uncertainty-aware comparison, identifiability, forged metadata rejection; see r33-validation-protocol-draft.md |
| R34–R36 | External evidence gates open | No invented physical data |
| R37 | Open | E07 viewer is reduced-state replay only |
| R38 solver-backed editor | Browser-verified reduced-model substep; parent open | 0a8267f; real edited-mass recalculation, invalid inputs, playback and narrow layout; see r38-supported-explorer.md |
| R39 reproducibility | Fresh-environment substep passed; parent open | 1,356 tests, zero failures/errors/skips, exact IDs and unchanged sources; pinned dependencies and preflight; see r39-reproducibility-preflight.md |
| R40 | Outside this acceptance request; open | Requires integrated and empirical evidence |

## Next unresolved engineering dependency

Current additions (superseding the historical counts below): 235 experimental
tests pass with exact source identity. The repaired four-cell implicit lifecycle
matches explicit and half-step runs through 0.5 s; the eight/sixteen-cell spatial
gate fails materially and an independent sixteen-cell solver run is pending.
The full-weight EA2.5 MN static/short-release reference requires 88.26 N m brake
reaction for the provisional drum; 10 N m slips, 100 N m holds the synthetic
equilibrium. The articulated branch has an explicit soft swing cone and versioned
parameter input. The twin branch now joins environmental loads, four friction
ports, two receiver states and complete restart, plus a short eight-run launch/
fault/refinement campaign. See `r13-supported-weight-equilibrium.md`,
`r19-soft-joint-cone.md`, `r26-four-port-hybrid.md` and
`r26-dual-ideal-receivers.md`. These do not close the parent R gates or erase
the failed spatial comparison. Computer-completable work remains.

Latest 2026-09-11 checkpoint: local mass assembly and structured solution pass
164 experimental tests and now improve full mechanical acceleration (not a
claimed lifecycle speedup). The articulated branch additionally joins cable
environment and ideal receiver events with complete source-bound restart;
174 experimental tests pass. See `r25-articulated-receiver-join.md` and
`r12-stiff-runtime-screen.md`. Continuous campaign outcomes remain separate
from these component checks; no parent gate is closed.

2026-09-11 additions: the articulated actual-current branch now has hybrid
friction, complete source-bound restart, ellipsoid/plane contact and an ideal
frictionless routed-strap subcase (156-test experimental regression). The
rigid-person lifecycle has explicit optional cable bending/dissipation and
conservative self-contact ports. Undamped and 6 Ns two/four-cell comparisons
remain failed; the 6 Ns tighter-tolerance check passes, but its 3-second run
still has no quiet hold. See `r11-constitutive-join.md`,
`r19-articulated-hybrid-join.md`, `r17-articulated-surface-contact.md`,
`r20-frictionless-routed-strap.md` and `r12-stiff-runtime-screen.md`.
No parent R gate is closed by these substeps; measurements are not yet the
only remaining dependency.

Latest additional evidence (2026-09-10): the error-controlled rotating fixture
passes a 1-second tolerance comparison at unchanged physical parameters;
the baseline 3-second continuation remains without quiet hold. See
`r12-error-controlled-rotating.md` and `r12-continuation-budget-review.md`.
The shared twin electrical/static-port and articulated component regression
passes 103 tests with unchanged sources in
`work/r26-shared-drive-regression-v2`. The articulated-person/winding strap
join adds five focused tests, documented in `r20-articulated-winding-join.md`.
These are bounded integration substeps, not closure of R12/R19/R20/R25/R26.

The original capstan/low-drag-store architecture has not been dynamically
sealed. The alternative winding-drum route now has a common rotating mass,
actual-current drive, hybrid brake/clutch events, an independent person body,
editable preliminary straps and an ideal receiver event component. These are
experiments, not promotion of a complete supported-body runtime.

Immediate next work is the continuous rotating launch/capture/load-transfer
fixture, with time/mesh comparisons and failure outcomes retained. Then close
environment/contact and body/harness model omissions, stiff/full-load/long-travel
runtime, complete lifecycle restart and command/fault feedback. Dual-line,
whole-system campaigns, parameter/provenance and final viewer/release integration
remain open. Do not substitute the passing 100 N / EA6000 N translating fixture
or a 0.2 s free harness fixture for those gates. R34's missing real measurements
are not the cause of these remaining software gaps.

## Further computer work (2026-09-11)

The source-frozen experimental suite now passes 207 tests after an adaptive
physical-heat repair. The articulated branch includes compiled/reference parity,
a short capture/miss/weak-receiver/isolation campaign, complete editable model
and scenario documents, source-bound scenario execution, and a uniform-gravity
equivalence check. See `r19-compiled-articulated-runtime.md`,
`r25-articulated-receiver-join.md` and `r30-articulated-input-contract.md`.

The stiff solver remains an unpromoted candidate. Its initial 20 ms matches an
independent explicit run; a longer run exposed a heat quadrature failure that
was retained and repaired, with fresh continuous verification pending. The
sixteen-cell explicit run is incomplete at its declared runtime budget and its
capture time does not agree with the eight-cell result. See
`r12-viscous-stiffness-investigation.md`.

An observation audit found elastic-only controller feedback despite nonzero
viscous traction. The diagnostic and force/heat tests are recorded in
`r24-cable-observation-audit.md`. A twin environment/shared-current force and
heat join is being verified (`r26-twin-environment-join.md`). These are real
software gaps being addressed, not reasons to request hardware measurements
prematurely. All previously open parent integration and empirical gates remain
open until their actual completion criteria pass.

## Full-weight dual release and observer ablation checkpoint

The source-frozen experimental suite reaches 282 passing tests in
`work/r13-full-weight-dual-regression-v1`. The full-weight articulated dual
fixture passes 2 ms hold/release and half-step checks with physical brake heat
and complete restarts. This is a short mechanism check, not a full-duty test.
The aligned four-second elastic-observer ablation exactly matches the
constitutive-observer physical endpoint; both enter hold at 2.917 s.

The vectorized spatial material-flux candidate matches its scalar backend and
passes a retained stiff periodic-wave refinement campaign. Coarse transverse
waves remain heavily numerically diffused. A separate sparse implicit trial's
first stiff benchmark exhausts its RHS budget; that failure is retained and
the candidate is not promoted. The spatial/outlet integration gate remains open.

## Increment-form flux and four-second refinement checkpoint

The exact-Jacobian-only sparse wave attempt also failed its original RHS budget.
Algebraic increment/stress-difference evaluation resolves this benchmark's
cancellation problem; the v4 campaign passes without relaxed limits, with
remaining spatial diffusion explicitly quantified. The fresh experimental
regression passes 293 tests with frozen sources in
`work/r12-increment-flux-regression-v1`.

The aligned four-second complete-state half-step gate and sampled-body hold
audit both pass; the original geometry and old spatial failures are unchanged.
The moving material-cut port now has independent flux/covariance tests and
documents the transported energy that a future storage join must receive.
It is not itself a complete guide or outlet constitutive model.

## Body-aware entry and first-order ALE current checkpoint

The opt-in body-motion/freshness guard prevents a quiet reel alone from entering
hold; it never automatically releases a latched brake when motion reappears.
The matched short pre-capture on/off runs have exactly equal physical states.
The 298-test checkpoint and its initial tuple/JSON comparison failure remain
retained.

Fixed-material flux endpoint recoil passes a fine-grid comparison against the
existing nodal cable only at the declared fine resolution; the coarse angular
failures remain retained. The first-order ALE reel/current join then passes
short bidirectional and powered/coasting/isolation cases. A discovered slack
retrieval energy source was repaired by separating numerical boundary transport
stabilization from radial tension, not adding physical damping. The full
experimental suite reaches 311 passing tests with frozen sources. See
`r13-ale-flux-reel.md`; no parent rotating-body/full-duty gate is closed.

## Winding, gravity and pre-attached support checkpoints

Subsequent checkpoints cover exact rigid and split-mode continuation, independent
clutch/brake event refinement, variable annulus radius/inertia, gravity and a
pre-attached compliant receiver with its own physical heat. The latest committed
full experimental suite is 336 passing tests. See `r13-flux-receiver-join.md`.

The 160 kg lumped-load, stiff-cable reference requires about 109.52 N m at its
69.60 mm filled-drum radius. A 100 N m run consistently slips; a separate 150 N m
run holds on 4/8/16 cells and both timesteps over 1 ms. This identifies a
geometry-dependent capacity requirement, not a selected commercial brake or a
human-use rating. Longer constrained implicit tests are being investigated in
`r13-implicit-flux-runtime.md`. Detailed moving-guide, rotating/articulated
transport, launch/capture and full-duty integration gates remain open.

## Subsequent current, event and transfer checkpoints

The fixed-mode stiff solver now evaluates increments without subtracting large
near-equal strains, keeps passive heat quadrature outside the nonlinear solve,
and carries complete source-bound hybrid continuation. Static projection at
capacity transitions was repaired. Connected-clutch current feedback and a
weak-clutch reversal have independent explicit comparisons. The distinct
checkpoints and their retained runtime/event failures are documented in
`r13-implicit-flux-runtime.md`, `r13-flux-internal-events.md`,
`r13-flux-connected-interval.md` and `r13-motor-hold-reference.md`.

The off-state electrical audit distinguishes active zero duty, explicit snubber
isolation and an averaged unpowered diode bridge. The diode component returns
stored current energy to its bus and stops at the declared overvoltage domain;
it is not yet the full mechanical model's power-loss topology. See
`r08-unpowered-bridge.md`; its complete regression passed 372 tests.

The zero-duty motor unloading policy fails to quiet the gearbox and correctly
leaves the clutch connected (`f413daa`). A parameter-derived smooth unloading
reference passes numerical comparisons, but an independent sensor replay
exposes a one-sample dwell overcount (`5a2f279`, 380-test regression). The
timestamp-based repair and rerun pass the exact-observation handover
(`6a64dea`); bounded-noise supervision is being integrated rather than inferred
from missing telemetry. See `r13-controlled-load-transfer.md`.

These are R06/R08/R13/R23 enabling results, **not** closure of full R13 or a
claim that only external data remains. The new flux branch still lacks the
resolved moving guide and rotating/articulated-body join. The older rotating
branch's spatial refinement failures remain failed. `r13-wound-inventory-audit.md`
reuses the already implemented exact finite helix to examine which storage
approximations must be retained or quantitatively bounded for that join.

The subsequent bounded-noise disconnect-supervisor campaign passes at two
controller timesteps by actually delaying the physical command. The inner motor
loop still reads exact state. The fresh source-frozen regression passes 394
tests in `work/r23-transfer-guard-regression-v1`; it includes the timestamp/error
guard and five finite-wound-inventory tests. The older offline replay failures
and common-mode false-zero counterexample remain retained. No parent gate or
real-world qualification is inferred from these component results.

## Powered moving-load and body-tracking checkpoint

`74f3a3f` retains the first powered-retrieval failure: controlling material reel
speed does not control the compliant supported body's speed. At 0.15 s the
body travels upward at 0.14457 m/s, outside the declared 0.09–0.11 m/s range,
while energy and numerical-refinement checks pass.

`f927ed4` checkpoints a derived compliant-load controller, its independent
linear-reference tests, 81 parameter-consistency cases and a failed constant-
Jacobian runtime experiment. The body-aware nonlinear campaign subsequently
passes at three numerical settings: 20.076 mm rise and 0.100291 m/s at 0.3 s.
The profile also changes to a gentler 0.2 s ramp; this is not a matched ablation.
See `r24-powered-body-tracking.md` for the physical and measurement boundaries.

The constant-Jacobian failure is repaired by allowing solver-requested refresh.
The short warm-hint replay agrees in complete physical state and uses 41.2%
fewer equation evaluations, but the concurrent wall-time measurement is nearly
unchanged. It remains unpromoted; see `r12-cached-interval-candidate.md`.

These are additional R12/R13/R24 component results. R13's rotating-body/guide
integration and old spatial failures, full motion-to-stop duty, noisy inner-loop
control and external physical validation remain open.

The final regression for this segment passes **406 tests**, no failures/errors/
skips, with unchanged source and witness inputs in
`work/r12-refreshable-jacobian-regression-v1`. The full body-retrieval campaign
and readable saved-state visualization are retained in
`work/r13-body-retrieval-campaign-v1` and `work/r24-retrieval-visual-v1`.

## Powered stopping and actual-state handover

`17d1d9c` adds the independent compliant-load stopping reference with a
411-test source-frozen regression. The follow-on guarded handover consumes the
actual stopped state and clock, not a reconstructed equilibrium. Its entry
and trajectory checks extend the regression to 419 passing tests in
`work/r24-handover-entry-regression-v2`.
The coupled numerical campaigns are tracked separately in
`r24-powered-stopping.md` and `r24-motion-brake-handover.md`. These short
translating-load substeps do not close R13 or the full R24/R25 duty envelope.

On 2026-09-11, `b500c70` checkpoints the complete three-setting powered-stop
campaign and both full sampled-trajectory comparisons, all passing at the
declared limits. The first continuous brake engagement then exposes a NumPy
time-scalar contract defect. `fcd8c86` retains the failure, repairs the internal
conversion and validates an explicit old-to-new event-policy handoff that
keeps the inner physical checkpoint unchanged. The original failure remains
independently reproducible without replacing current sources.

The final source-frozen regression passes **428 tests**, no failures/errors/
skips (`work/r12-event-scalar-regression-v1`). All three corrected continuous
handover cases also pass in `work/r24-motion-handover-v2`: exact state transfer,
quiet body, brake-only final modes, unloaded motor, electrical/energy envelopes
and numerical comparisons. The final observed horizon is approximately
0.778 s, not a full-travel/endurance result. The corresponding readable plot is
`work/r24-joined-stop-visual-v1/motion.png`.

Next integration gaps remain computer work: startup/brake release, the resolved
guide and rotating/articulated-body join, spatial accuracy, measured-signal
control and the complete launch-to-stop/fault envelope. No R13 parent seal or
hardware qualification is implied by this short continuous segment.
