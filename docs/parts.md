# ODM Gear Project

Use the [project desk](../README.md) and [verified inventory](cost-review.md) for current decisions. The [team build and budget reset](team-build-plan-2026-10-23.md) records earlier assumptions.
The [remaining R programme](r-through-r39-execution.md) is historical context,
not the automatic next task.
The [engineering-model reset, E01–E07](engineering-model-reset.md) is retained
as reduced-model evidence, not completion of the full distributed 3D programme.
The detailed capstan research is parked, not qualified. Historical stage
records below remain valid only within their stated model boundaries.

## Overview
A wearable mechatronics system using a dual-motor cable-winding mechanism for rapid line deployment and high-torque retraction. Powered by BLDC motors, planetary gearboxes, and VESC controllers.

## Current Components

All purchased items are optional. Reuse depends on compatibility, evidence and the additional cost of each option.

* 2x Flipsky 63100 140KV BLDC motors: Purchased drivers for the cable drums.
* Flipsky Dual 75100 with aluminium PCB. The purchase record does not confirm the earlier “Pro” designation. Physical label, revision and firmware remain unverified.
* Flipsky VX1 Pro wireless remote: Handheld throttle and braking.
* Flipsky Bluetooth module: Telemetry and tuning.

## Current simulation candidates — not bought

**Historical candidate families, not one selected bill of materials.** The
list below records earlier capstan/16:1 planning. The current distributed,
rotating-inventory reference instead uses a **25:1 gearbox and variable-radius
winding drum**; its torque, inertia, dimensions and 40 kg carried mass are
provisional inputs. The capstan study is parked, not silently joined to that
drum model. See [current status](current-simulation-status.md) and the
[16 September market screen](r31-market-screen-2026-09-16.md) for the present
verification boundary. Neither architecture has a final approved parts list.

* 14S2P high-power-cell battery screening pack: the old 6S note was not a
  design decision; 14S is the Stage 5 voltage candidate and remains replaceable.
* 2x 16:1 standard planetary gearboxes with custom motor adapters: the old 20:1
  note is replaced by the current parameterized screen.
* Separately supported 30 mm-radius traction capstans plus low-tension storage:
  loaded winding and bulk storage are different functions.
* Straight supported jackshaft cartridges with a load-disconnecting limiter,
  spring-applied brake, positive launch clutch and state switches.
* Battery protection, contactor/precharge, fusing, high-current conductors,
  independent capstan encoders, load cells and thermal sensing.
* A flaked-rope deployment store and low-drag launch guide for Track A1; the
  exact projectile, launcher and wall attachment remain open inputs.
* Custom chassis/guards after the straight bench cartridge is verified; folded
  packaging remains a later 3D trade study.
* One provisional 5 mm HMPE cable component shared by Stage 4C and A5B. Its
  current `EA = 2.5 MN`, damping and bend limits are simulation inputs pending
  measured coupon, termination and capstan tests; it is not personnel-lifting
  certification.
* A passive flared receiver cup with replaceable polyurethane-lined guide pads,
  rounded projectile shoulder, spring retaining yoke/keeper and output catch
  brake at each preinstalled engineered receiver. The reduced model applies
  forces at an explicit forward capture point and includes a capped compliant
  pivot referenced to the keeper-closure pose. Candidate pad stiffness,
  damping, friction moment, keeper overlap and travel stop need fixture tests.
  This is not arbitrary-wall attachment, and exact fabrication remains open.

## Design Status

Only items in **Current Components** are recorded as bought. Their
exact variants and measured properties must still be recorded where relevant.
All items in **Current simulation candidates — not bought** are provisional:
the project is free to
change, replace, or omit them after simulation. This includes battery voltage
and topology, gearbox ratio, drum geometry, cable, chassis, anchors, line
routing, harness type and attachment locations, user controls, and safety
systems.

Reference builds and videos are inspiration sources, not design requirements or
validation evidence.

The current A5B wall geometry creates a large forward force and pitch moment as
tension rises. Its I2 snapshot therefore keeps a provisional braced-test-fixture
force-and-moment boundary active after a motor-generated, spring-brake-held
300 N-per-line operational connection check. This is not an unrestrained-human
feet model. I2 may not silently switch to the old overhead Stage 8B anchors or
release that support; receiver height/range, wall traversal and
body/ground/wall contact remain editable design decisions.

A5B currently treats the cable as a massless axial `EA/L` element. The 5 mm
component density remains metadata only. Distributed cable mass, sag, waves,
whip and guide contact must be added before the final real-data 3D gate.

I2-1 uses provisional Grade D capstan mount points at upper-body-local
`[-0.25, -0.2925, 0] m` and `[+0.25, -0.2925, 0] m`. Both candidate shaft axes
are upper-body-local `[1, 0, 0]`, with `[0, -1, 0]` as the positive retrieval
radial direction. These conventions are tested for mirrored geometry, surface
speed sign and arbitrary 3D torque rotation, but the zero-motion canonical run
does not validate packaging. They remain editable inputs until exact frame,
fairlead, gearbox, bearing and motor geometry is entered.

For reaction accounting, the complete high-line resultant is applied once at
the reduced fairlead. Internal capstan load torque is `(T_high - T_tail) R`,
and rotor, motor and brake torques have equal-and-opposite housing reactions.
No extra static `T_high R` body torque is added. The Stage 5 output-referred
`J_eq = 0.33 kg m^2` is not a measured physical rotor inertia and is excluded
from the physical body/projectile momentum claim. Component inertias and gear
ratios are required inputs before moving-drivetrain angular momentum can be
validated.

I2-2A now distinguishes three support concepts that must not be conflated.
Ordinary feet are modeled with a finite friction cone and support polygon; the
current 300 N-per-line proof fails the support-polygon screen even though its
friction value alone looks acceptable. A structural brace is a new external
load path requiring roughly a 6 kN horizontal rating for the current
full-weight geometry. A wall contact is a separate, still-unbought interface
with editable standoff and contact-patch dimensions. The selected next
simulation uses 75 N-per-line low-tension ground approach followed by wall
contact; this is a model decision, not a purchased-part decision or permission
to move hardware.

I2-2B dynamically executes that selected path from the exact sealed I2-1 state.
The 160 kg model releases the holding brakes while retaining both positive
clutches, reduces tension, transfers the fixture reaction to finite ground
contact, approaches under a bounded external force, confirms unilateral wall
contact, transfers the full vertical load to two approximately 801 N lines and
returns to a brake-held state. All 16 model checks and 12 focused tests pass;
all seven injected faults stop without releasing the declared support boundary.
Peak ground utilization is 79.528%, only 0.472 percentage points below the
development gate, so this is not adequate physical-design margin. The rigid
receiver keeper constraint, 30 kN/m wall-pad stiffness, 2 kN s/m wall damping,
ground properties and locomotion-force boundary are editable simulation inputs,
not selected or bought components.

I2-2C now advances the exact repaired I2-2B runtime through a 0.50 m
force-driven wall-supported ascent. It explicitly disables the inherited
ground-balance force, retains both receivers and clutches, settles to a
spring-brake hold, and passes 20/20 development gates, seven injected faults,
four bounded perturbations and half-step refinement. The nominal trajectory
reaches 0.4971 m final rise with a separately gated 59.86 mm transient
overshoot, zero ground reaction, 814.88 N peak line tension and 195.89 N peak
wall force. This is still non-hardware-predictive. See
`docs/integration-gate-i2-2c.md`.

Stage 9A now imports the exact sealed I2-2C state without advancing it and adds
an adaptable, inspectable 3D person/harness geometry. Two editable fit frames,
24 landmarks, nine visible routes and two derived connectors exactly preserve
the reduced cable force and moment boundary; all 17 development checks, 14
focused tests and 81 broad fit/placement cases pass. The person-shaped geometry remains attached to the existing
two dynamic rigid bodies, and all current dimensions are provisional Grade D
inputs. At the Stage 9A seal, the complete repository regression passed
305/305 tests. See
`docs/stage-09a.md`.

Stage 9B is divided into component-law benchmarks and a routed static harness.
Distributed cable behaviour, detailed attachment, structure and measured
drivetrain inertias also remain required before the final parameter-complete 3D
model. The complete remaining sequence is in
`docs/remaining-work-roadmap.md`.

Stage 9B-0 now validates the individual unilateral webbing, parallel
load-sharing, friction-wrap and circular-contact laws without advancing the
Stage 9A runtime. All 17 gates and 19 focused tests pass. A critical topology
screen also shows that the virtual Stage 9A upper/lower points cannot be treated
as a direct two-strap bridle: the best nonnegative equilibrium leaves a 7.39%
force residual. Stage 9B-1 must therefore select an explicit routed
wrap/contact or alternative connector topology rather than prescribing the old
55/45 reduction. The enlarged repository suite passes 324/324 tests in
1619.873 s. See `docs/stage-09b0.md`.

Stage 9B-1 now replaces the impossible direct-bridle interpretation with an
explicit bilateral pelvic yoke and eight routed tension-only branches. It
passes 17/17 static development gates, 21/21 focused tests, 345/345 full
repository tests, 27/27 fit/halfspan/friction cases and 9/9 independent
cable-load cases. The inherited connector points are approximately
65.5 mm inside the provisional body proxies; moving the physical cable eyes by
about 204 mm resolves that geometry problem but invalidates all prior motion.
The nominal branch range is 129.4–549.2 N and the minimum modeled friction
margin is 1.463x. These are static Grade-D simulation results, not yoke strength,
harness suitability or human-safety evidence. See `docs/stage-09b1.md`.

Stage 9B-2 now replaces the massless yoke envelope with an explicit but still
unbought hardware candidate: two welded 25x25x2 mm S355J2H square-tube side
frames, removable front/rear four-M8 flange crossbars, double-shear 12 mm cable
pins and 20 mm webbing bars. All 16 development gates and 23 focused tests pass,
including 27 load cases, 27 section/plate tolerance cases and 27
fit/halfspan/position-clearance cases. The worst tolerance/load screen uses
37.8% of the provisional member-yield allowance, 30.5% of the weld allowance,
and 0.528 mm elastic displacement. The conservative steel baseline is heavy at
approximately 9.54 kg, and the minimum interface-clearance envelope is only
16.0 mm against a 15.0 mm gate. Exact joint details, selected cable/webbing
terminations, weld fatigue, physical test evidence and weight optimization
remain open. See `docs/stage-09b2.md`.

Stage 9B-3 now reconstructs the pre-ascent supported state with the physical
355 mm-halfspan cable eyes and the explicit 9.537 kg yoke distribution. The
yoke replaces mass inside the existing 40 kg equipment allocation, so the
worst-case boundary remains a 120 kg person plus 40 kg system, not 169.5 kg.
After a declared four-second supported settling interval, the 0.50 m motion
completes with 804.5 N peak tension, 24.26 A peak phase current and no ground or
support release. Its seven-fault and five-case geometry/mass/inertia sensitivity
campaign passes all 15 development gates; the focused tests pass 18/18 and the
complete historical regression passes 386/386. The physical pickup roughly
doubles peak modeled body angular speed
relative to the stale virtual-connector comparison, demonstrating why the old
motion could not be reused. This remains a rigid-yoke reduced simulation, not
dynamic strap/contact validation or a human-use result. See
`docs/stage-09b3.md`.

The next main-track gate is Stage 10A, the flexible-cable benchmark. It must
validate distributed axial waves, sag and pendulum behavior before a flexible
cable replaces the current massless axial line in the moving 3D system.

Stage 10A now passes its independent distributed-cable benchmark. The current
candidate inputs imply a `12.91 km/s` axial wave speed, but `EA`, linear density,
damping and bending rigidity remain provisional until coupon measurements. The
kernel is tension-only, mass-distributed and numerically converged; it has not
yet been routed through guides, terminations or capstan/storage contact and has
not yet replaced the Stage 9B-3 moving-line law. See `docs/stage-10a.md`.

Stage 10B now passes the guide, termination, traction-capstan and storage-drum
gate. The loaded constant-radius capstan is explicitly separate from the
40 N-tail helical storage spool. Eighteen model gates, 35 focused tests and all
450 repository tests pass. The reduced moving comparison reaches 0.4970 m with
803.2 N peak line tension and 24.24 A peak phase current while retaining wall
support and both receivers. All cable, friction, termination, guide and spool
values remain provisional unbought inputs. Full distributed cable states are
not yet inside the moving 26-state integrator. See `docs/stage-10b.md`.

Parallel attachment Stage A6 now imports the field-exact A5B contact geometry
and evaluates an editable wider target, nonlinear damped Hertz contact,
layered wall compliance, keeper timing, pull retention and provisional cycling.
All 19 gates, 36 focused tests and 486 repository tests pass. The nominal proxy
peaks at 3.61 kN and 17.2 mm total series penetration, but none of the candidate
target, wall-layer, keeper or material values is bought or measured. The broad
4,096-case uncertainty box retains only 25.61%, demonstrating explicit miss
regions but not estimating a real success probability. See `docs/stage-a6.md`.

Stage 11A now hash-binds the Stage 10B supported-motion and A6 contact outputs
and evaluates vector wind, provisional temperature scaling, finite wall/mount/
lateral modes and external ground/wall/obstacle contacts. All 19 model gates,
35 focused tests and 521 repository tests pass. The 18 m/s gust overlay reaches
4.35 mm lateral displacement; the hot mount reaches 3.31 mm deflection; a moved
obstacle produces a detected 149.9 mm bounding-envelope collision. These are
unmeasured reduced overlays, not selected structure or site validation, and do
not yet feed back into the moving 26-state model. See `docs/stage-11a.md`.

Stage 11B now passes 23 model gates, 55 focused tests and the complete 576-test
repository regression. It replays the full supported ascent through sensor and
supervisory fault logic, importing sealed capstan, retention and environment
values. The 29 named cases include ten explicit hazardous outcomes; detecting
them does not prove successful physical recovery. A slow common bias in both
tension sensors is a tested blind spot. All 128 small-noise nominal replays
avoid false alarms, and 4,096 wider sensor traces expose both triggered and
untriggered regions. Physical stopping after these new fault commands remains
unintegrated. See `docs/stage-11b.md`.

Stage 10, A6 and 11 now have bounded development checkpoints and a consolidated
review with plots in `docs/stage-10-a6-11-review.md`. The next segment is Stage
12A: one continuously coupled launch/contact/retrieval/fault timeline. Exact
inputs and held-out empirical validation remain Stage 12B, followed by the
final auditable 3D interface in Stage 12C.

Stage 12A-1 now passes the explicit timeline/reference gate: 20 model gates,
51 focused tests, and the full 627-test regression. The supported solver can
save/reload body, line, drive, controller, battery, thermal and accounting state
without changing any of the 21,040 numeric values in its saved reference trace.
New physics remains disabled. An inherited brake-energy boundary error was
exposed in the legacy power-loss case; the next gate is its correction and
explicit coupling interfaces, before adding the remaining detailed physics.
See `docs/stage-12a1.md` for the diagnosis and full Stage 12A integration path.

Stage 12A-2 corrects those reduced energy boundaries and supplies instance-owned
force/energy ports. Its 20 campaign gates and 670-test regression pass, including
43 focused tests and 3,000 seeded component states. The new default is 0.5 ms:
the 1 ms drive-command-loss case failed the fixed interface-energy tolerance,
so its failed result is retained and 0.25 ms refinement is checked. The
supported reference still has about 61 mm overshoot, and it is still not a
continuous launch-to-stop or hardware-validated model. Distributed moving
cable/guide/termination coupling is next (12A-3). See `docs/stage-12a2.md`.
