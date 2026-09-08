# Remaining simulation work after Stage 9A

For current executable stopping points after `a6f7191`, use
[Remaining checkpoints R01–R40](remaining-checkpoints.md). The stage history
and technical background below remain historical context; R IDs are the
stable endpoint names for future "continue through" requests.

## Purpose

This file is the forward work breakdown from the current shared-state 3D model
to the final parameter-complete 3D simulation. Passing an intermediate gate is
evidence about that model boundary only. It is never authorization to build,
wear, launch, lift, or release support in reality.

The end state is not “a convincing animation.” It is one continuous,
force-driven, auditable simulation whose geometry and component properties are
explicit inputs, whose important numerical ledgers close, and whose uncertain
inputs produce outcome ranges rather than a single falsely precise answer.

## What the model already contains

- A 160 kg worst-case articulated 3D body represented by two exactly joined
  rigid assemblies and 26 continuously integrated body states.
- Two independent cable paths, captured projectiles/receivers, capstan axes,
  motor/ESC channels, clutches, holding brakes, mechanical limiters, one shared
  battery, and thermal/electrical states.
- The sealed deployment-to-capture and braced-to-wall-supported state lineage;
  absolute time and runtime fields are carried forward rather than recreated.
- Unilateral finite ground and wall contact, explicit force/moment application,
  receiver reactions, sampled control, fault detection, and brake-stop logic.
- Conservation, constraint, cable-transport, electrical, thermal, symmetry,
  fault, perturbation, and timestep checks appropriate to the present reduced
  model.
- A bounded short wall-supported ascent gate. Detailed I2-2C results are
  sealed with its acceptance run.
- A static parameterized 3D person/harness scene with explicit frames,
  landmarks and routes whose four load nodes reproduce the sealed cable forces
  and moments exactly. See `docs/stage-09a.md`.

## What is still simplified or absent

| Area | Present representation | Required final representation |
|---|---|---|
| Human | Two rigid assemblies and one joint | Editable articulated segments, dimensions, masses, inertias, pose, and joint properties |
| Harness | Reduced force pickup points | Exact harness size/adjustment, 3D strap paths, connectors, sliding, elasticity, body contact and load sharing |
| Cable | Massless axial `EA/L` line | Validated distributed mass, sag/waves, bending where relevant, guide and capstan contact, termination behavior |
| Attachment | Captured projectile with reduced keeper constraint | Selected attachment geometry, material/contact behavior, wall-layer uncertainty, miss/marginal/failure cases |
| Drivetrain | Parameterized motors, gearing, capstans, brakes and lumped inertia | Exact geometry plus measured or bounded maps, inertias, backlash/compliance, brake and limiter behavior |
| Structure | Reaction accounting without chassis/fastener stress | Frame, mounts, receiver structure and substrate compliance or bounded reduced equivalents |
| Electrical | Shared battery, limits, losses and thermal nodes | Exact cells/topology, BMS, conductors/connectors/fuses/contactors, latency and measured thermal/electrical maps |
| Environment | Gravity plus limited contact boundaries | Wind/drag, obstacle and ground geometry, temperature range and selected environmental cases |
| Validation | Analytic and cross-stage numerical checks | Bench/coupon/subsystem data calibration with held-out validation and uncertainty accounting |

## Parameter-complete input contract

Unknown hardware does not block software construction. Every unknown becomes a
validated input with units, source, confidence grade, allowed range and whether
it was measured, published, inferred, or provisional. The simulator must reject
missing fields required by the selected fidelity instead of silently choosing
hidden defaults.

Measurements needed later include:

- user segment dimensions/masses and pose range, plus total carried mass;
- harness make/model/size, adjustment lengths, strap widths/thicknesses,
  connector geometry, anatomical landmark transforms and candidate routing;
- receiver/attachment/wall geometry and material/contact test data;
- cable diameter, linear density, axial and bending response, damping,
  terminations, bend limits, friction and environmental condition;
- motor variant and winding, torque constant, resistance, inertia and
  temperature-dependent limits;
- gearbox ratio, efficiency maps in both directions, backlash, stiffness,
  rated/peak torque, input/output inertias and mounting drawings;
- capstan, bearing, shaft, brake, clutch and limiter geometry, mass properties,
  friction/torque curves and switching times;
- battery cells/topology, capacity, resistance/OCV maps, BMS and current limits;
- ESC hardware/firmware identity, current sensing, switching/control limits and
  command/telemetry latency;
- chassis, fastener and receiver/substrate stiffness/strength evidence where
  a reduced compliance model is used.

## Remaining gated sequence

### Stage 9A — editable 3D human and harness geometry (passed)

Build the input schema and visible reference frames first. Import exact body
dimensions and mass properties when available; until then use clearly labeled
provisional values and broad sweeps. Represent every harness attachment and
guide in harness, body-segment and world coordinates.

Pass only if transforms round-trip, closed routes have consistent length,
left/right mirrors agree, total harness reactions close to cable reactions,
and changing any declared dimension updates geometry without source edits.

**Result:** 17/17 development checks, 14 focused tests and 81 broad
fit/placement stress cases pass. This is a
zero-duration geometry/interface gate; all current dimensions are provisional
and no strap/contact or human-safety conclusion is present. The full repository
regression passes 305/305 tests.

### Stage 9B — strap mechanics, routing and body contact

Add discretized elastic webbing, connector/contact geometry, friction or
one-way sliding where selected, strap load sharing, and body/clothing contact.
Sweep fit, adjustment, body pose, pickup position and routing.

Pass only after strap/contact refinement converges, no route tunnels through a
body or component, forces and moments close, and local pressure outputs remain
descriptive rather than injury/safety claims without validated criteria.

#### Stage 9B-0 — component-law benchmarks (passed)

The unilateral elastic element, parallel slack/stiffness load sharing,
friction-wrap boundary and circular compliant-contact reference pass 17/17
gates, 19 focused tests and the 324/324 full repository regression without
body/runtime advance. The direct physical
two-branch interpretation of the old virtual 55/45 connector is rejected by a
7.39% best-equilibrium residual. See `docs/stage-09b0.md`.

#### Stage 9B-1 — routed static 3D harness (passed)

The selected simulation candidate is a bilateral rigid pelvic yoke with eight
tension-only routed branches. It passes 17/17 gates, 21/21 focused tests,
345/345 full repository tests, all 27 fit/halfspan/friction cases and nine
independent cable-load cases without advancing the body. The old virtual
connectors are 65.5 mm inside a provisional body proxy; the new cable eyes move
about 204 mm and therefore invalidate every older motion result. See
`docs/stage-09b1.md`.

#### Stage 9B-2 — static hardware detail and structural screen (passed)

Replace the massless rigid-yoke envelope with parameterized candidate sections,
materials, joints, fasteners, pins/bearings, cable terminations, webbing
terminations and manufacturing tolerances. Calculate member and joint reactions,
yield/buckling/fatigue screens, interface clearances and assembly constraints.
No body motion is authorized in this substage.

**Result:** a demountable welded/bolted S355J2H square-tube candidate passes
16/16 development checks and 23/23 focused tests, plus 27 load, 27 manufacturing
and 27 clearance cases. Its easily fabricated steel baseline is approximately
9.54 kg and retains only 1 mm of modeled interface-clearance margin over the
development gate, so neither the mass nor packaging is final. See
`docs/stage-09b2.md`.

#### Stage 9B-3 — changed-geometry motion reintegration (passed)

Rebuild the coupled body, harness, cable and winch boundary using the moved
cable-eye geometry. Begin with supported zero-motion and infinitesimal-step
reductions, then repeat convergence, energy, fault and motion checks. The old
motion checkpoint may be used only as a comparison load case, not as a valid
continuation state across the geometry change.

**Result:** the reconstructed physical-eye boundary preserves the 120 kg person
plus 40 kg equipment mass ledger, imports the 9.537 kg yoke distribution and
355 mm halfspan, and passes 15/15 development gates plus 18/18 focused tests.
The full historical regression passes 386/386 tests.
The nominal supported 0.50 m rise peaks at 804.5 N and 24.26 A. Seven fault
cases and five geometry/mass/inertia sensitivities retain wall support, avoid
ground support and end in their declared terminal states. Peak nominal body
angular speed rises from 0.00360 to 0.00843 rad/s relative to the stale virtual
connector comparison, confirming that the old motion was not reusable. See
`docs/stage-09b3.md`.

### Stage A6 — detailed attachment and target uncertainty, in parallel (passed)

Replace the reduced receiver constraint with candidate-specific geometry and
rate-dependent contact/material behavior. Model aim and wall-layer uncertainty,
no-capture, marginal capture, local damage proxy, keeper closure, cycling and
post-capture retention. Keep this track separate until both its output state
and Stage 9 harness interface are independently valid.

It must join the main timeline before Stage 11 fault campaigns; Stage 12 may
not start with a teleport or reset between launch, attachment and retraction.

**Result:** the field-exact A5B nominal contact is evaluated against an editable
target, nonlinear Hertz/damping contact, five-component series wall response,
keeper timing, pull retention and a provisional 10,000-cycle degradation rule.
All 19 gates, 36 focused tests and the 486/486 repository regression pass.
Thirteen named cases, 2,835 grid cases, 4,096 Halton samples, 27 material/rate
cases and seven detailed speed benchmarks expose six outcome classes. The
25.61% retained fraction is coverage of an artificial uncertainty box, not a
success probability. See `docs/stage-a6.md`.

### Stage 10A — flexible-cable benchmark (passed)

Implement a short distributed-cable model and validate it against analytic or
published axial-wave, sag, pendulum and bending cases. Run mesh and timestep
refinement and compare it with the current massless axial element.

**Result:** the tension-only distributed kernel passes 18/18 development gates,
29/29 focused tests and the 415/415 complete repository regression. Fixed-end
wave, catenary sag, elastic-pendulum, tension-plus-bending and pure-bending
reductions converge, while 3D action/reaction, rotation, translation, energy,
mass and unilateral-slack checks close. The properties remain provisional and
the kernel is not yet substituted into Stage 9B-3. See `docs/stage-10a.md`.

### Stage 10B — guides, terminations and capstan/drum interaction (passed)

Add the selected guide path, guide contact/friction, termination compliance and
the traction-capstan/storage interface. Use high-resolution helical winding
only in bounded submodels if a validated reduced drum law reproduces the
quantities that matter to the full event.

Stage 10 passes only when the reduced/high-fidelity difference is converged and
explained over slack pickup, launch, capture and loaded retrieval cases.

**Result:** 18/18 development gates, 35/35 focused tests and the 450/450 full
regression pass. A constant-radius loaded capstan is separated from the
low-tension helical storage spool; guide reactions, termination compliance,
fleet angle, capacity, payout energy, distributed impedance, unilateral slack
pickup and the supported-motion reduction are checked. The detailed slack
model exposes a 637.7 N wave peak that a quasistatic final value would miss.
The moving 26-state model still uses the accepted low-frequency reduction, not
distributed nodes. See `docs/stage-10b.md`.

### Stage 11A — environment, structure and contacts (passed)

Add selected wall/ground/obstacle geometry, substrate/receiver/chassis
compliance, wind/drag and environmental ranges. Structural FEA may be a coupled
submodel or validated reduced compliance; it must not be implied by a rigid
constraint.

**Result:** the hash-bound Stage 10B motion and A6 contact histories feed a
reduced environment/structure/contact overlay. Nineteen development gates,
35 focused tests and the 521/521 repository regression pass. Seven named
environment cases, 18 wind/temperature/stiffness cases, analytic SDOF and
restitution reductions, unilateral/friction contact and clear/collision scene
variants are exercised. Maximum gust lateral displacement is 4.35 mm and the
injected obstacle collision is detected. These overlay states do not yet feed
back into the inherited 26-state integrator. See `docs/stage-11a.md`.

### Stage 11B — sensing, controller and fault campaign (bounded replay passed)

Add sensor noise/bias/dropout, latency/jitter, saturation, one-channel and
common-power faults, brake/keeper/limiter failures, cable snag/cut/slack pickup,
regeneration limits and deliberately chosen recovery states. Each fault needs a
trigger, detector, response, terminal criterion and pass/fail reason.

**Result:** 23/23 model gates, 55/55 focused tests and the 576/576 full
repository regression pass. The 29 named cases include ten explicit hazardous
outcomes, 18 stop-command/assumed-feedback outcomes, and one nominal replay.
All 128 nominal noise seeds avoid false alarms at the declared noise levels;
4,096 sensor traces expose five observed detector/no-trip classes. The full
10.48-second ascent history is replayed. Baseline capstan, attachment and
environment values are imported from sealed upstream checkpoints.

This closes the bounded supervisory development gate. A6 and the main track
are joined by data and provenance here, not by continuous mechanics. The
original ambition of a physically integrated full fault campaign remains a
hard Stage 12A requirement: detector commands must affect evolving cable,
attachment, body, harness, electrical and thermal states. No physical stopping
result is claimed by the replay. See `docs/stage-11b.md` and the consolidated
`docs/stage-10-a6-11-review.md`.

### Stage 12A — one continuous integrated 3D timeline

Unite hand command, both launches, flight, target contact, keeper closure,
cable state, wall/body/harness contacts, both drivetrains and supported ascent
without resetting time, position, velocity, cable length, electrical state or
thermal state.

### Stage 12B — calibration, validation and uncertainty campaign

Calibrate only against traceable bench/coupon/subsystem data, then test against
held-out measurements. Run structured worst cases and Monte Carlo/interval
sweeps for influential uncertain inputs. Report distributions, sensitivity and
failure regions rather than only the nominal animation.

### Stage 12C — final auditable simulation and visualization

Deliver an interactive 3D view synchronized to traces and events, a complete
input/source manifest, scope matrix, solver/convergence report, validation
report, nominal and failure cases, and reproducible run commands. The physics
model remains the source of truth; the renderer only displays saved states.

## Cross-cutting checks that remain mandatory

At every stage, preserve and extend:

- exact checkpoint lineage, hashes, units and coordinate-frame definitions;
- analytic reductions to earlier 1D/2D/3D cases when the new effect is off;
- force, moment, momentum, energy and electrical/thermal accounting;
- joint, strap, cable, contact and state-machine constraint residuals;
- timestep, mesh/contact and parameter refinement;
- rotation, mirror and left/right symmetry tests;
- nominal, boundary, deliberately invalid, sensor and physical-fault cases;
- no `NaN`, hidden clamp, silent reset, prescribed-motion shortcut or
  renderer-to-physics feedback;
- a red-team review before sealing each major integration checkpoint.

## Stage 12A-1 — explicit timeline reference

The supported solver has been extracted into single-tick execution with full
JSON save/resume. Its 20 numerical gates and 51 focused tests pass: saved and
fresh legacy trajectories match exactly, eleven chained restart boundaries
preserve state, and three legacy fault responses remain identical. Full
regression/sealing evidence is recorded in `docs/stage-12a1.md`.

This is only the initial equivalence gate. The new cable, attachment,
environment and supervisory feedback remain disabled. It also exposes an
inherited energy-boundary error during braking, including a 25.7 J residual in
the power-loss case. Passing equivalence is not fault-physics validation.

## Stage 12A-2 — reduced energy ports

The new owned coupling layer separates body/cable and rotor/brake energy,
includes changing-length cable energy and damping, and corrects reduced
reverse-motion/friction accounting. It passes 20 numerical gates and the
670-test regression (43 new focused tests). The accepted default is 0.5 ms,
verified against 0.25 ms; the rejected 1 ms fault result remains visible.
The legacy off-switch still reproduces all 21,040 saved values exactly.
Battery-limited regeneration and disconnected-rotor dynamics are explicit
scope errors, not physically verified recoveries. See `docs/stage-12a2.md`.

## Immediate next gate: Stage 12A-3

Couple distributed cable, guides and terminations to the actual moving body,
capstan and attachment endpoints. Recover the verified reduced model with
these additions disabled; reconcile endpoint, tail and material/strain-energy
fluxes without double counting. Require convergence and stable substeps before
attachment/environment/supervisor feedback is introduced. The full six-part
Stage 12A integration path remains in `docs/stage-12a1.md`.

The first 12A-3 endpoint preflight now passes 51 targeted tests, including
7,000 seeded endpoint/distributed states. It exposes different slack-damping
laws in the reduced and distributed cable models; an explicit candidate cutoff
is tested but neither distributed option is enabled in the timeline. The
fixed-material moving-endpoint/slack-pickup benchmark now passes all seven
numerical gates and a 706-test full regression. The next implementation is
payout/material transport, followed by guide/termination/drive coupling.
An isolated conservative transport substep and moving-cut/steady-guide
balance now pass six campaign gates, including 10,000 random boundary steps.
This is not yet geometry-compatible elastic payout or a finite reel. See
[the transport checkpoint](stage-12a3-transport.md) for scope and next gates.
Finite material ownership now also has an isolated partition/restart layer:
10,000 cut changes and 200 restarts pass, with overpayout rejected. A further
5,000-case moving-cut check recovers the reduced elastic energy-rate limit.
See [finite storage](stage-12a3-storage.md). Physical reel dynamics and
geometry-compatible elastic payout remain open; these primitives are not
yet enabled in the person/drive timeline.

The next isolated core now couples taut 1D elastic force, material velocity
and geometry on a changing material domain. Nine moving-domain campaign
gates and five zero-payout cross-solver gates pass, including mesh/time
refinement and explicitly reported numerical energy loss. See
[the ALE cable checkpoint](stage-12a3-ale-cable.md). Restart support, finite
storage coupling, slack-capable 3D evolution and physical drive boundaries
still remain; this does not complete Stage 12A-3.

The [restartable two-span checkpoint](stage-12a3-joined-cable.md) now evolves
both a finite straight feed span and active span with a shared moving flux.
Eight campaign gates pass, including 160 exact JSON restarts, interface
continuity, global balances and refinement to a 15.02 micrometre position
error in the toy standing-wave case. A stationary split matches the single
grid exactly. This is not wound storage or a stationary guide; actual reel,
guide constraints, slack/3D and drive coupling remain open.

The [stationary guide boundary](stage-12a3-guide-boundary.md) now constrains
both span endpoints through incoming characteristics and accounts for vector
reaction and contact work. Eight driven-guide gates and seven ideal passive
guide gates pass. In the passive experiment, feed is solved from cable waves
and guide power is zero to rounding. This is still a massless point guide,
not finite-radius contact or a reel; its new dynamics are not yet promoted
into the restartable world or person timeline.
Stage 12A-3 is not complete. See
`docs/stage-12a3-assessment.md` for the uncertainty assessment and concrete gates.
See [the dynamic benchmark report](stage-12a3-dynamic-cable.md) for current
evidence and [the overall work estimate](overall-work-left.md) for the remaining
13 work packages (approximately 25–46 checkpoint-sized pieces at this assessment).

The overall integration requirement remains:

Preserve the state/input/time contract and supported reference. Enable the flexible
cable, A6 attachment, environment/structure and supervisory feedback one at a
time, repeating invariant and refinement checks. Then run continuous
launch-to-stop nominal and failed scenarios. Keep the observed 60.64 mm ascent
overshoot and common-mode sensor-bias blind spot visible as integration tasks.
Exact body, harness, yoke, connector, cable and target inputs remain replaceable.
