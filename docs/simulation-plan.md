# ODM Simulation Roadmap

## Purpose

Build a simulation-only model of the dual-winch ODM concept described in
`parts.md`. We will begin with a model simple enough to solve by hand and add
one new piece of physics at a time. We do not advance merely because a result
looks plausible. We advance only when the model passes its checks and the user
explicitly approves the next stage.

The eventual target is a traceable 3D engineering simulation containing the
electrical, drivetrain, cable, rigid/flexible-body, controller, contact, and
thermal effects that materially affect the chosen scenario. It is not a game
animation and it is not a real-world test or safety certification.

## Two synchronized simulation tracks

The project now has two parallel tracks:

- **Track R — retraction and carried-body system:** motors, battery, ESC,
  gearboxes, drums, cables, controller, human body, harness, and retraction.
- **Track A — remote anchor deployment:** a hand command initiates launch of a
  tethered attachment device; the tether pays out from its storage path; the
  projectile travels to a target surface; and an explicit contact/capture model
  determines whether an attachment state exists.

Early Track-R scenarios may still begin with an ideal fixed anchor so their
mechanics remain independently verifiable. This no longer means deployment is
out of scope: Track A develops beside them from 1D through 3D. The tracks share
their interface definitions immediately, first run as one coupled dynamic model
at Integration Gate I1, and become one full 3D simulation at Gate I2.

"Attachment" must never be represented as an unexplained success flag in a
hardware-predictive run. Target material/layers, projectile and attachment
geometry, incidence angle, contact/capture law, tether load path, post-capture
capacity, and failure modes must be inputs or explicitly unresolved.

The two purchased motors are confirmed as Flipsky 63100 **140KV** units. All
unpurchased hardware and all geometry—including battery voltage, gearbox ratio,
drums, cable, anchors, frame, braking, harness, and attachment/routing points—are
open design variables. Values such as 6S and 20:1 in the original parts list are
candidates to compare, not commitments.

A simulation can be verified against equations and validated against published
data. Without tests on the exact assembled hardware, it cannot prove that the
real device will behave exactly like the model. Where exact data do not exist,
we will use an explicit range and propagate the uncertainty; we will not hide a
guess behind a precise-looking number.

Every physical dimension and component property is a replaceable scenario or
component-ledger input. Missing values remain `null`/unresolved. Adding exact
measurements later must require changing data, not equations or source code.

## Development gate versus hardware-prediction gate

Each stage has two distinct gates:

1. **Development gate:** the equations, software, limiting cases, numerical
   checks, and explanation are correct for the declared inputs. Passing this
   gate allows the next model layer to be developed with provisional inputs.
2. **Hardware-prediction gate:** every influential owned/selected component,
   dimension, material law, limit, uncertainty, and operating condition is
   exact or adequately bounded. A stage cannot make real-hardware claims while
   this gate is open.

This separation lets simulation development continue before the hardware is on
hand without allowing provisional values to masquerade as a finished design.

## The progression contract

Every stage follows the same sequence:

1. **Question:** Write the single question the stage is intended to answer.
2. **Assumptions:** List what exists in the model and what is deliberately
   absent.
3. **Inputs:** Give every value a unit, source, confidence grade, and uncertainty.
4. **Equations:** Derive the governing equations and sign conventions in plain
   language before coding them.
5. **Implementation:** Implement the smallest model that answers the question.
6. **Verification:** Compare it with a hand solution, known limiting case, or an
   independent reference.
7. **Numerical checks:** Repeat at smaller time steps/tighter tolerances and
   audit energy, momentum, and constraints.
8. **Results:** Save plots, machine-readable results, and a plain-language
   explanation of what the model does and does not establish.
9. **Approval gate:** Answer all questions and wait for the user's explicit
   development approval before starting the next stage. Report the independent
   hardware-prediction gate at the same time.

A stage fails its gate if it has unexplained energy creation, unit ambiguity,
negative cable tension, unstable results under a smaller time step, an
untraceable input, or a result the user does not yet understand.

## Data rules

The component ledger will contain these fields for every parameter:

| Field | Meaning |
| --- | --- |
| Component and exact variant | Part number, revision, motor KV, shaft option, firmware, etc. |
| Parameter and symbol | For example phase resistance `R` or drum core radius `r_0` |
| Value and SI unit | Original units are retained alongside the SI conversion |
| Operating condition | Voltage, temperature, speed, state of charge, winding layer, etc. |
| Source | Manufacturer curve/datasheet, engineering reference, CAD, or explicit assumption |
| Confidence | A: exact independent test data; B: exact-model manufacturer data; C: related/reference data; D: toy assumption |
| Uncertainty | Bound or probability distribution, not false precision |
| Use | Which equation and stage consume the value |

Grade-D values are fine in a labelled toy model. A final result may not be
described as hardware-predictive while an influential input remains Grade D.

The current parts list is not yet enough for a hardware model. In particular:

- Flipsky currently lists 63100 variants at 140, 170, and 190 KV, so “63100”
  does not uniquely define the motor.
- The exact Dual 75100 Pro hardware revision and firmware are required. Current,
  burst current, and absolute maximum current are different limits.
- Any 20:1 gearbox candidate is missing efficiency versus load/speed, maximum
  input speed, backlash, inertia, and continuous/peak torque data.
- Drum core radius, flange radius, width, inertia, cable diameter, and winding
  pattern are required because effective radius changes as cable accumulates.
- Cable construction, mass per length, axial stiffness, damping, minimum bend
  radius, and strength data are required.
- If a 6S pack remains a candidate, it needs a cell model, topology, capacity,
  resistance versus state of charge and temperature, discharge limits, and
  charge/regen limits; other voltages remain open for comparison.
- Payload mass alone is insufficient in 3D; mass distribution, inertia, harness
  attachment locations, joint model, anchor geometry, and aerodynamic area are
  needed.

Manufacturer headline maximums will be treated as limits to investigate, not as
simultaneously sustainable operating points.

## Model ladder

### Stage 0 — Freeze the question and create the ledger

**Question:** What exact event are we simulating, and which outputs decide
whether it worked?

Define the coordinate system, initial state, fixed-anchor geometry, payload,
line lengths, commanded action, duration, and outputs. Create the data ledger,
source register, unit conventions, and uncertainty conventions. Keep unknown
hardware fields explicitly unknown.

**Deliverable:** one scenario specification and one component-data file.

**Gate:** every input is sourced or visibly marked as a toy assumption; no
unknown silently receives a value.

### Stage 1 — Toy 1D point mass with prescribed cable tension

**Question:** Given a known upward cable tension, how does a mass move vertically?

Model one point mass, one vertical line, and uniform gravity. The line is
massless and the actuator supplies a prescribed non-negative tension. There is
no motor, gearbox, drum, battery, drag, elasticity, controller, second cable, or
rotation yet.

With upward position `y`, the equation is:

```text
m y_ddot = T(t) - m g
```

Proposed transparent test case:

```text
m = 10.000 kg
g = 9.80665 m/s^2
y(0) = 0 m
v(0) = 0 m/s
T = 120.000 N for 2.000 s
```

The hand solution is constant acceleration `2.19335 m/s^2`, giving
`v(2) = 4.38670 m/s` and `y(2) = 4.38670 m`. These are synthetic teaching
values, not claims about the hardware.

**Deliverable:** position, velocity, acceleration, tension, and energy/work
plots; a unit test against the hand solution; a second equilibrium case with
`T = mg`; and a time-step convergence result.

**Gate:** the numerical and hand solutions agree to the selected solver
tolerance, the work-energy balance closes, and every sign and graph can be
explained in plain language.

### Stage 2 — 1D ideal winch and gearbox

**Question:** How do motor torque and speed become line force and line speed?

Add a fixed-radius drum, ideal gear ratio, configurable gearbox efficiency, and
motor/drum rotational inertia. Keep motor torque prescribed so electrical
effects are still absent.

Core consistency relations for the motor-driven retraction direction, using a
clearly documented gear-ratio convention, include:

```text
line force ~ gearbox efficiency * gear ratio * motor torque / drum radius
line speed = drum radius * drum angular speed
motor speed = gear ratio * drum angular speed
```

Back-driving and regeneration reverse the power flow and require the appropriate
direction-dependent efficiency model; they must not reuse the motoring equation
blindly.

**Deliverable:** force-speed curves and comparisons across drum radius, gear
ratio, efficiency, and reflected inertia.

**Gate:** input mechanical power equals useful output power plus declared
losses; zero-loss and zero-inertia limits reduce to the Stage 1 solution.

### Stage 3 — 1D motor, VESC, and battery

**Question:** Can the electrical system actually produce the requested torque
over the requested speed and time?

Add an averaged BLDC/FOC model: torque constant, back EMF, winding resistance
and inductance, current loop, bus-voltage limit, current saturation, motor-speed
limit, inverter loss, battery open-circuit voltage, internal resistance, and
state of charge. Use the exact motor KV variant and exact ESC revision. Torque
constant inferred from KV is only a provisional check until reconciled with an
exact-model motor curve and the manufacturer's measurement convention.

**Deliverable:** current, voltage, electrical/mechanical power, motor speed,
torque, battery sag, state of charge, and all saturation flags.

**Gate:** the model reproduces credible points from the exact motor curve,
respects all operating limits, and closes the electrical-to-mechanical energy
balance within declared losses.

### Stage 4 — 1D real drivetrain, drum, and cable

**Question:** How do changing spool geometry and non-ideal mechanics alter line
force and motion?

Stage 4 begins with **Stage 4A, a parameterized sizing screen**. It consumes
replaceable requirements and component data, including maximum person mass,
carried system mass, active-line count, motion target, load multiplier, motor,
ESC, battery, gearbox, drum, and cable properties. The baseline requirement is
a person mass of up to 120 kg; carried equipment mass is added separately. Both
normal two-line operation and single-line load cases are mandatory.

Stage 4A searches or screens candidate parameters but does not select a safe
product. A provisional candidate may pass its declared algebraic envelopes
while the hardware-prediction gate remains open.

**Stage 4B architecture correction:** the Stage 4A high-tension storage drum is
retained only as a comparison case. The baseline carried forward separates a
constant-radius, high-tension traction capstan from a low-tension storage spool.
A launch disconnect prevents payout from back-driving the gearbox; a
spring-applied brake provides powered-system hold; and a physically independent
backup rope/fall-arrester path remains mandatory. The attachment baseline is a
known engineered receiver with positive latch and proof state, not an arbitrary
wall surface. Detailed Stage 4 dynamics must therefore include traction slip,
tail tension, storage dynamics, clutch/brake transitions and the independent
protection boundary.

**Stage 4C dynamic component screen:** the selected development load path is
motor → load-disconnecting torque limiter → spring-applied brake → 16:1
planetary gearbox → bistable output tooth clutch → separately supported
constant-radius capstan → low-tension storage. An event-driven 1D model now
resolves slack pickup, capstan slip, clutch interlock, brake timing, limiter
trip, output inertia and storage radius. Its four cases pass the declared
development checks, including an intentionally detected no-lift failure under
low friction. Exact order codes and empirical component/rope data remain open.

Add layer-by-layer effective drum radius, drum inertia, cable mass, unilateral
tension (a cable pulls but never pushes), axial elasticity and damping,
gearbox efficiency maps, friction, and backlash. Slack-to-taut transitions must
be treated as events, not as negative tension.

**Deliverable:** first, a parameter-to-requirement sizing table with explicit
failures and unresolved data; then line length, effective radius, stretch,
tension, layer state, slack/taut state, drivetrain losses, and peak transient
loads.

**Gate:** known static-extension and simple oscillation cases are matched;
layer transitions conserve length; tension is never compressive; event peaks
converge as the time step is refined.

### Stage 5 — 1D controller, thermal state, and fault cases

**Question:** Can a controller track a line command without exceeding the
electrical, mechanical, or thermal envelope?

Add position/speed/tension control, current limiting, anti-windup, command
ramps, sampling and latency, motor/ESC/battery lumped thermal models, and
regeneration. Exercise normal retraction plus slack pickup, snag, command loss,
sensor error, one-channel shutdown, over-speed, over-current, and full-battery
regen cases.

**Deliverable:** command tracking, limit/fault timeline, temperatures, peak
jerk, peak tension, regen voltage/current, and safe-state behavior in the
simulation.

**Gate:** all limit activations are visible and deterministic, controller
behavior remains stable over the declared operating region, and failure cases
do not silently switch to an impossible actuator state.

### Stage 6 — 2D point mass with two independent cables

**Question:** How do two line directions and two winches determine planar
motion?

Move to horizontal/vertical motion with two fixed anchors. Each cable has its
own length, direction, slack/taut state, winch, and tension. Add gravity and
optionally simple aerodynamic drag. Begin with a point mass so geometry is easy
to inspect.

**Deliverable:** planar trajectory, both tensions, both anchor reactions,
energy, and diagrams of the force vectors at selected times.

**Gate:** symmetric inputs produce symmetric motion; disabling one line reduces
to a known pendulum/ballistic case; projected 1D cases reproduce earlier-stage
results; results converge with time step.

### Stage 7 — 2D articulated body and provisional harness load path

**Question:** What rotation and attachment loads appear when cable forces do not
act through the centre of mass?

Replace the point with an articulated anthropometric body. Add segment masses,
centres of mass and inertias; joint locations and limits; and provisional
harness pickup points relative to anatomical landmarks. The harness is still a
reduced load path at this stage, not merely a force applied at the whole-body
centre of mass.

**Deliverable:** body-segment translation/rotation, angular rates, pickup-point
loads, joint loads, body acceleration and jerk, and sensitivity to moving each
harness pickup point.

**Gate:** centre-of-mass attachments reduce to Stage 6; torque and angular
momentum balances close; free-fall and pendulum benchmarks agree with known
solutions.

**Development status:** approved and re-audited. The executable model
uses two exact-jointed rigid assemblies and an editable upper/lower reduced
harness load split. It reproduces the Stage 6 COM limit, exposes pickup-location
sensitivity, closes whole-body linear/angular momentum, force, moment, and
energy ledgers, and saves joint and pickup loads. See `docs/stage-07.md` and
`docs/current-stage-audit.md`.

### Stage 8A — 3D mechanics kernel

**Question:** Does the complete six-degree-of-freedom geometry introduce roll,
pitch, yaw, twisting, or load imbalance that a planar model misses?

First move only the verified Stage 7 mechanics into a transparent 3D
multibody kernel: two rigid bodies, quaternion orientations, an exact
translational ball-joint constraint, provisional rotational joint law, full 3D
anchor and reduced-harness coordinates, unilateral cables, gravity and ideal
independent line-length commands. Preserve the earlier 2D limiting cases and
make the generic two-cable 3D force-plane limitation explicit.

**Deliverable:** reproducible 3D mechanics scenarios, constraint and
quaternion diagnostics, 3D linear/angular momentum and energy ledgers, and
coordinate-rotation, mirror, free-fall, torque-free, line-cut and time-step
checks.

**Gate:** constrained planar cases reproduce Stage 7; coordinate transforms and
left/right/out-of-plane mirrors pass; joint constraints remain bounded; energy,
momentum and harness force/moment closure remain within declared tolerances.

**Development status:** approved. All 17 Stage 8A checks pass. The model also
explicitly rejects a generic non-coplanar two-cable equilibrium. See
`docs/stage-08a.md`.

### Stage 8B — coupled 3D dual-winch system

**Question:** Do the real command, electrical, drivetrain, brake, clutch,
limiter and thermal states materially change the Stage 8A 3D result?

Reconnect the verified Stage 5 and I1 subsystems to the Stage 8A body/cable
state. Each line gets its own motor/ESC/controller/drivetrain state and uses the
same cable length, velocity and tension as the 3D mechanics; no ideal line
command may overwrite an actuator limit or fault state. Use measured or bounded
component data when available and preserve the earlier 1D/2D limiting cases.

**Deliverable:** reproducible 3D scenarios plus synchronized plots of motion,
line loads, electrical state, thermal state, body loads, and contact events.

**Gate:** constrained 3D cases reproduce the 1D and 2D reference results;
coordinate-frame transformations and left/right symmetry pass automated tests;
energy and constraint errors remain within declared tolerances.

**Development status:** approved on 13 August 2026. The executable model
couples two independent sampled actuator channels to the Stage 8A cable
length/rate/tension state, uses one shared battery, applies coordinated fault
stops, preserves coordinate and mirror symmetries, and passes all 15 Stage 8B
checks. The I1 8.836 m point-mass handoff cannot yet be mapped to the current
approximately 4.4 m reduced-harness paths without a false reset, so exact
deployment-to-harness length continuity remains explicit for A5/I2. See
`docs/stage-08b.md`.

### Stage 9 — 3D harness geometry, fit, routing, and body interface

**Question:** How do harness position, adjustment, routing, and body contact
change body motion and local loads?

Replace provisional pickup points with an explicit harness subsystem. Record the
harness model/size and adjustment state; webbing paths; dorsal, sternal, waist,
leg-loop, shoulder, and any custom attachment coordinates; bridle/pulley/guide
geometry; connector offsets; and the transform from harness coordinates to body
anatomical landmarks. Model webbing elasticity, one-way/sliding behavior where
present, contact/friction with body segments or clothing, load sharing between
straps, and fit uncertainty. Represent the human with sufficient articulated
segments to capture torso, pelvis, head, and limb motion relevant to the load
case.

**Deliverable:** a 3D body-and-harness scene with visible coordinate frames and
measured dimensions; per-strap tension, attachment forces and moments, contact
areas/pressures where supported, body-segment loads, joint motion, and sweeps of
harness size, fit, pickup location, cable routing, and body pose.

**Gate:** moving or rotating the harness produces the expected moment changes;
left/right mirrored geometry is symmetric; strap lengths and closed routing
loops remain consistent; total harness reactions equal the cable loads; results
converge with contact/strap discretization; and no injury or comfort claim is
made without separately validated biomechanical criteria.

#### Stage 9A — parameterized static geometry (approved and complete)

The exact sealed I2-2C pose is now wrapped in two editable harness frames with
24 explicit landmarks, nine routes, person-shaped geometry proxies and two
derived cable connectors. The default nodes recover the prior four body-local
load coordinates exactly. The 55/45 connector construction preserves both net
force and moment, while 90/110% fit and 50 mm placement perturbations prove
that JSON input changes propagate without code edits. All 17 checks, 14 focused
tests and 81 broad fit/placement cases pass; the repository regression at the
Stage 9A seal was 305/305. No clock or runtime field advances, all dimensions remain
provisional Grade D inputs, and strap/contact mechanics remain Stage 9B. See
`docs/stage-09a.md`.

#### Stage 9B-0 — strap/contact component benchmarks (approved and complete)

Four zero-body-motion reference problems now validate a unilateral
Kelvin-Voigt webbing element, parallel slack/stiffness load sharing, the
friction-wrap stick/slip inequality and circular compliant membrane contact.
All 17 gates, 19 focused tests and the current 324/324 full repository suite
pass; the full suite took 1619.873 s. The 256-element contact mesh has
`2.79e-6` relative resultant error and second-order refinement; dynamic strap
energy residual is `7.29e-11 J`. A direct two-tension interpretation of the
Stage 9A virtual connector is explicitly rejected because it leaves a 7.39%
force residual. Stage 9B-1 must choose explicit routed wraps/contact or another
connector topology. See `docs/stage-09b0.md`.

### Stage 10 — 3D flexible cable, guides, and drum contact

**Question:** Do cable wave propagation, bending, guides, winding, and contact
materially change the predicted peak loads or motion?

Upgrade only the cable/contact portions that sensitivity analysis shows matter.
A candidate is Project Chrono's ANCF cable element, which supports cable mass,
large displacement, axial/bending stiffness, density, and damping. It does not
automatically make the model correct: element size, contact, material laws, and
the element's lack of torsional stiffness must be assessed for this cable.
Full helical winding contact may be modeled only in short, high-resolution
sub-scenarios; a validated reduced spool model is likely more practical for
whole-event simulations.

**Deliverable:** mesh/time-step convergence, comparison with the Stage 8/9
reduced cable, and a documented decision about which flexible effects must be
retained.

**Gate:** the flexible model passes published/reference cable benchmarks and
its added complexity produces converged, explainable differences.

### Stage 11 — 3D environment, contacts, controller, and fault campaign

**Question:** Do environment, contact, sensing, control delays, and credible
failures change the loads or outcome materially?

Add aerodynamic forces and wind, anchor compliance, chassis flexibility where
material, ground and obstacle contact, sensor noise/bias/dropout, command and
communication latency, controller saturation, one-channel faults, power loss,
cable snag/cut/slack pickup, brake/holding behavior, and regenerative-energy
limits. Run each fault from explicitly defined system states rather than from an
unspecified animation.

**Deliverable:** synchronized 3D motion, contact/anchor/harness loads,
electrical and thermal traces, controller/fault timelines, and comparisons with
the no-fault reference.

**Gate:** every fault has a deterministic trigger and simulated response;
contacts and impulses converge; no subsystem silently violates its limits; and
the expected earlier-stage cases remain recoverable when effects are disabled.

### Stage 12 — Integrated 3D digital twin and uncertainty campaign

**Question:** Across credible inputs and faults, what outcome ranges and dominant
risks does the best-supported model predict?

Integrate the validated 3D mechanics, both remote launchers and attachment
devices, both electromechanical winches, controller, battery, thermal states,
flexible/reduced cables, payload, anchors, environment, and contacts on one
continuous launch-to-attachment-to-retraction timeline. Run parameter sweeps and Monte Carlo/structured uncertainty cases
for influential measurements rather than publishing one falsely exact run.

Required final outputs include:

- 3D position/orientation and body-segment motion where modeled;
- velocity, acceleration, angular rate, and jerk;
- both line lengths, speeds, tensions, stretch, and slack events;
- both anchor reaction forces and harness/attachment loads;
- exact harness pose relative to anatomical landmarks, strap lengths and
  tensions, connector/bridle/guide loads, attachment moments, and supported
  body-interface contact measures;
- motor speed/torque/current/temperature and gearbox/drum states;
- ESC current/voltage/temperature, battery voltage/current/state of charge,
  and regenerative-energy state;
- contact forces/impulses and aerodynamic loads;
- remote command, launcher force/energy, projectile pose, tether payout,
  impact/capture state, wall-interface state, and launcher/body recoil;
- energy flow and losses across the full system;
- limit/fault flags, numerical error measures, and uncertainty intervals.

**Final gate:** all influential inputs are traceable and uncertainty-bounded;
all subsystem and dimensional-reduction tests pass; numerical convergence is
demonstrated; an independent solver or calculation cross-checks critical peak
loads; harness placement and fit uncertainty are included; limitations are
explicit; and the user understands and approves the final interpretation.

## Track A — remote anchor deployment ladder

Track A is developed in parallel with the numbered retraction stages. The word
"hook" is only a project nickname: the exact attachment principle remains a
design input. The simulation may compare hook/catch, clamp, penetrating,
magnetic, adhesive, or other candidate interfaces only after each has a defined
target material, capture law, and post-capture load model.

### A0 — deployment specification and shared interface

**Question:** What is launched, from where, toward what target, under which hand
command, and what state must be handed to the winch after attachment?

Define projectile/attachment mass and dimensions, launcher pose, energy-source
input curve, remote trigger timing, tether route, initial stored/wound state,
target distance/orientation/material, allowed miss region, attachment success
criteria, launcher/body recoil path, and abort/fault states. Unknown exact values
remain null.

**Gate:** coordinate frames, sign conventions, energy boundary, remote-command
states, and the deployment-to-retraction state vector are explicit.

### A1 — 1D prescribed launch and tether payout

**Question:** Given a prescribed launcher force-versus-position or
force-versus-time curve, how do projectile speed and tether payout evolve?

Model one translation axis, projectile mass, gravity projected onto that axis,
launcher force, launcher recoil, tether mass leaving storage, spool/guide
inertia, payout resistance, and the remote trigger event. There is no invented
attachment yet; the output is arrival speed or failure to reach the target.

**Gate:** momentum and energy accounting close; zero-tether and zero-drag cases
match hand solutions; changing every dimension/input updates the result without
code changes.

### A2 — 2D tethered projectile and target intersection

**Question:** What trajectory, tether shape, incidence angle, and recoil result
from gravity, drag, launcher pose, and payout dynamics?

Add horizontal/vertical motion, projectile orientation only if required,
aerodynamic force, distributed or validated reduced tether drag/sag, guides,
body/launcher recoil, finite target geometry, miss detection, and obstacle
intersection. Target contact still does not imply capture.

**Gate:** vacuum/no-tether limits match analytic ballistics; planar symmetry and
mesh/time-step convergence pass; target intersection is geometric and
reproducible.

### A3 — 2D contact, capture, and post-capture proof state

**Question:** Does the specified attachment mechanism capture the specified wall
construction at the simulated impact state, and what load state exists
immediately afterward?

Add wall layers/material laws, attachment geometry, contact impulse, bounce,
slide/rotation, capture/release conditions, local damage where supported, and a
post-capture load/failure model. Until validated material/contact data exist,
capture probability or capacity remains a bounded assumption rather than a
claim.

**Gate:** contact and capture events converge; failed shots remain failures;
reaction impulse balances; and the saved post-capture state contains all data
needed to initialize retraction.

### Integration Gate I1 — first coupled deployment-to-retraction model

**This is the latest point at which the tracks may remain dynamically
separate.** I1 occurs when Track R Stage 4 and Track A A3 pass their development
gates.

At I1, the same cable, drum, guides, launcher exit, and attachment endpoint must
be shared by both models. Deployment pays cable out from the actual simulated
storage state; capture changes the endpoint constraint; slack pickup transfers
into the controller/rewind model; and the deployment endpoint becomes the exact
initial state of retraction. No manual reset of cable length, velocity, tension,
spool angle, battery state, or body/launcher recoil is allowed.

### A4 — 2D remote-control sequence and deployment faults

Add hand-command latency, interlocks, staged arming/trigger/abort states,
misfire, partial launch, tether snag, premature capture, no capture, accidental
retraction command, sensor error, and repeated-shot/reset logic. Couple these
states to Track R Stage 5 controller, braking, thermal, and power models.

**Development status:** complete and awaiting approval. The executable model
uses two independent launch-channel supervisors and a separate rewind
authorization gate. Ten nominal/fault cases pass; no launch command energizes a
rewind drive, and the actual I1 dynamics begin only after both stationary,
qualified A3 handoffs exist. See `docs/anchor-track-a4.md`.

### A5 — 3D projectile, launcher, tether, body, and target

Add full 3D projectile translation/rotation, launcher pose on or relative to the
body, two independent launch sides, tether torsion/bending where material,
3D guides and spool exit geometry, launcher recoil moments, wind, target surface
orientation, and off-axis contact.

**Gate:** constrained flight cases reproduce A1/A2; left/right mirror and
coordinate-rotation cases match; simultaneous contact events are order
independent; all receiver width, height, incidence and alignment inputs are
outcome-active; time-step refinement converges. Contact may only be labelled a
candidate classification at this stage.

**Development status:** corrected reduced-flight model complete and awaiting
approval. The executable A5 model places two independent A1 muzzle-exit
handoffs, body-mounted guides, rigid projectile attitudes, reduced tension-only
tethers, recoil moments, wind and oriented receiver planes on one 3D flight
timeline. It records the actual contact state but deliberately sets
`i2_handoff_ready = false`; its A3 response is detached and is not used as a
continuous handoff. See `docs/anchor-track-a5.md`.

### A5B - continuous 3D contact and shared-state closure

A5B is mandatory before I2. It closes the issues exposed by the A5 red team:

- integrate receiver contact, keeper and body reactions on the A5 event clock;
- replace the track-specific 3 mm reduced line and Stage 4C 5 mm line with one
  canonical cable component using axial rigidity `EA` and length-dependent
  stiffness;
- replace the reduced supported recoil body with the actual Stage 8B
  multibody/harness state;
- carry paid length, stretch, tension, endpoint pose, projectile attitude/spin,
  guide state, capstan/rotor angle and speed, brake, clutch, motor, battery and
  controller state into a machine-readable continuity snapshot;
- produce the attachment proof through the common low-speed drivetrain before
  lifting, rather than using A3's prescribed proof boundary;
- model or explicitly bound finite-line hard-stop/breakaway loads, and add
  launch dispersion, wind, body-pose and receiver-tolerance sweeps.

**Reduced-state gate:** every declared handoff field is reconstructed in a
runnable I2 state and field-by-field identical after zero-duration export;
the simultaneous launch closes linear/angular momentum; current hook/body
motion, raw tension rate, capture-point slip, force/torque residuals and a full
one-second stability window pass declared limits;
proof is generated through the same cable and drivetrain and saved under the
spring-applied holding brake; the canonical cable identity and constitutive law
are shared by this deployment/retraction boundary; symmetric simultaneous
contacts remain symmetric. A5B does **not** claim a closed total-energy ledger
or a closed whole-sequence momentum ledger. Rotor/mount reaction accounting,
matched ledger quadrature and distributed-cable dynamics are mandatory
I2/final-model gates.

**Development status:** continuous state-closure implementation passes its
strict reduced gate. A5B now uses the Stage 8 articulated body/harness kernel,
one canonical 5 mm cable with `EA/L`, continuous vector receiver contact,
an explicit forward capture point, a rounded-shoulder passive cup/keeper with a
capped closure-referenced compliant pivot, free output rotors/catch brakes,
common Stage 5 drive axes and
a motor-generated, spring-brake-held 300 N-per-line operational connection
check. It exports, reconstructs and revalidates the declared reduced I2 state.
The current 8 m wall
geometry also exposes about 3.8 kN of unavoidable forward pull when line tension
is high enough to balance 160 kg vertically. Therefore the snapshot retains an
active braced-test-fixture force-and-moment boundary and does not authorize I2
motion. This boundary is not a model of unrestrained human feet. See
`docs/anchor-track-a5b.md`.

### Integration Gate I2 — full 3D reunion

I2 state initialization may begin when Track R Stage 8B and Track A A5B pass.
Motion may begin only after choosing and modeling support continuation, revised
receiver geometry, or forward wall traversal. From this point forward,
deployment, attachment, slack pickup, retraction, body motion, harness motion,
electrical/thermal state, environment, and faults run on one continuous 3D
timeline. Track R Stages 9–12 and Track A attachment refinements are then one
model rather than separate tracks.

#### I2-0 - braced zero-motion initialization (complete)

The frozen A5B snapshot is imported into explicit runtime state and exported at
zero duration with no field differences. Both spring-applied holding brakes and
the braced support remain active, receiver seating is recomputed, and motion
authorization remains false. The independent final audit found no P0/P1 issue
with beginning I2 at this boundary. This is initialization only, not motion.

#### I2-1 - braced hold continuation (complete and approved)

Advance the imported state on the I2 clock while retaining the support and
holding brakes and commanding zero motion. Add the drivetrain mount/rotor
reaction terms that A5B explicitly defers, preserve every cable/harness/contact
state without reset, and require force/moment, momentum and energy residuals to
converge under timestep refinement. No support release, lifting or wall
traversal is permitted in I2-1.

**Development result:** all 16 declared acceptance checks and all 15 focused
regression tests pass. The field-exact A5B state advances for two seconds on a
single 52-state RK4 clock with support, brakes and receiver keepers retained.
Body COM excursion is `0.000123538 mm`, maximum projectile excursion is
`0.000069047 mm`, tension span is `0.003513 N`, and paid length and capstan
rotation remain exactly zero. Braced-fixture horizontal/moment utilization is
`69.70% / 27.22%`, below the 80% development gates. Force, moment, physical
momentum, mechanical energy, electrical and thermal ledgers close and the
half-step run independently passes the same physical gates and agrees at the
declared endpoint tolerances. Five support-at-import/support-during-hold/brake/
command/keeper fault cases block; the initial support fault blocks before any
RHS evaluation. The dynamics layer emits only an unsealed candidate checkpoint;
the runner seals `PASSED` only after every coarse, fine and fault gate is true,
and a negative test proves a failed gate cannot seal. See
`docs/integration-gate-i2.md`.

#### I2-2A - static motion-geometry decision (approved and complete)

Compare continued braced/ground contact, revised receiver height/range, and
forward/upward wall traversal. Only a selected and fully modeled option may
define the first nonzero motion command or support-release sequence.

**Development result:** the exact I2-1 pose was evaluated as a no-motion 3D
wrench problem against four explicit boundaries: finite foot/ground contact,
a structural brace, designed wall contact, and no support. The current
300 N-per-line proof needs a ground centre of pressure about `0.506 m` ahead of
the COM projection and cannot be relabeled as feet-only support. Full vertical
support at the current receivers requires `2.080 kN` per line and creates
`3.842 kN` forward pull; it is feasible only with a new roughly `6 kN`-class
structural brace under the provisional 1.5x screen. A 3843-point closer/higher
receiver sweep cuts that force by over 99% at its extreme boundary but none of
the front-wall cases gives unsupported force-and-moment equilibrium. A
`75 N`-per-line, ground-supported approach followed by designed wall contact
passes all declared static stations through a 2 m ascent and is selected for
I2-2B. I2-2A has no time integrator, issues no motor command and authorizes no
support release. See `docs/integration-gate-i2-2a.md`.

#### I2-2B - controlled support-retaining transition (approved and complete)

Start from the sealed I2-1 state and dynamically model tension reduction,
low-tension ground-supported approach, wall-contact acquisition and load
transfer. The first nonzero command may occur only inside this continuous
fault-gated model. Ground/wall support remains active; lift or unrestrained
support release is not implied by the I2-2A static result.

**Development result:** the exact I2-1 state advances continuously through
proof-tension reduction, finite ground-supported approach, unilateral wall
contact and full two-line load transfer to an approximately 801 N-per-line
brake-held state. All 16 gates and seven injected faults pass. The narrow
79.528% ground-utilization result is development evidence, not physical-design
margin. See `docs/integration-gate-i2-2b.md`.

#### I2-2C - short wall-supported ascent (approved and complete)

Import every sealed I2-2B runtime field and perform a bounded 0.50 m
force-driven vertical rise. Disable the inherited ground-balance boundary;
retain compliant wall contact, both receivers and both drive clutches; then
settle and apply both spring brakes. No free ascent or support release is
authorized.

**Development result:** all 20 acceptance checks, seven injected faults, four
bounded rise/wall-pad perturbations and half-step refinement pass. Final rise is
0.4971 m with 59.86 mm explicitly gated transient overshoot, zero ground
reaction, 814.88 N peak line tension and 195.89 N peak wall force. The model is
not hardware-predictive and still omits explicit harness, distributed cable,
measured drivetrain and structure. See `docs/integration-gate-i2-2c.md`.

### A6 — detailed 3D attachment and target uncertainty

Refine only the selected attachment candidates with measured geometry,
rate-dependent contact/material data, wall-layer uncertainty, local failure,
post-capture fatigue/load cycling, and repeatability. A final simulation must
show no-capture, marginal-capture, and failure cases as explicitly as nominal
capture cases.

## Definition of the final detailed 3D model

"Everything considered" cannot mean that every physical effect in the universe
is modeled. It means that no relevant subsystem is silently omitted. Before the
final model is accepted, a scope matrix must explicitly mark each of these as
modeled, bounded as an uncertainty, demonstrated negligible, or out of scope:

- 3D articulated body geometry, mass distribution, joints, and body pose;
- harness model, size, adjustment, exact 3D placement, routing, strap mechanics,
  connector geometry, body contact, and attachment load distribution;
- both anchors, both cables, guides, pulleys, terminations, elasticity, damping,
  slack, mass, drag, contact, and failure modes;
- both motors, gearboxes, drums, brakes/holding devices, chassis, and mount
  compliance with measured geometry and mass properties;
- battery, BMS, wiring, connectors, ESC channels, sensors, controller, latency,
  electrical loss, regeneration, and thermal state;
- gravity, air/wind, ground/obstacle/contact geometry, anchor compliance, and
  every deliberately selected normal and fault scenario;
- solver tolerances, coordinate transforms, conservation/constraint errors,
  mesh/time-step convergence, parameter uncertainty, and validation evidence.

The final result is a detailed engineering simulation with an auditable scope,
not a claim of safety certification or a substitute for physical validation.

## Proposed software architecture

Start with a transparent Python scientific model rather than a 3D engine:

- NumPy/SciPy for equations and integration;
- Pint (or an equivalent boundary layer) for unit checking;
- Pydantic plus YAML for validated component/scenario data;
- pytest for analytic, regression, conservation, and reduction tests;
- Matplotlib/Pandas for plots and tabular results.

The equations should live in tested modules, not only in notebooks. A notebook
may explain or explore a run but cannot be the sole source of the model.

Project Chrono is the provisional high-fidelity 3D mechanics candidate because
it supports multibody dynamics, contact, FEA, and ANCF cable elements. The final
solver choice is itself gated: before committing, a small benchmark must show
that it can reproduce the verified 1D/2D cases, expose the required constraint
and energy diagnostics, and run at usable cost. Blender or another renderer may
visualize exported results but must not be the physics source of truth.

Suggested repository layout once implementation begins:

```text
simulation/
  README.md
  data/
    components.yaml
    sources.md
  scenarios/
    stage_01_toy_1d.json
  src/odm_sim/
  tests/
  results/
    stage_01/<run-id>/
```

Every saved run should record the code version, data-file hash, solver and
version, scenario, tolerances/time step, timestamp, and random seed where used.

## What happens next

Retraction Stages 0–6 have development approval. Stage 5 added the explicit
200 Hz supervisory state machine and Stage 6 added two independent planar
tension-only cables. Hardware prediction and human use remain explicitly gated.

Track A0–A4 and Integration Gate I1 have development approval. A4 added two
independent hand-command channels,
release-before-arm, heartbeat supervision, rewind authorization, asymmetric
failure and physical-reset logic around the approved A2/A3/I1 states. Stage 7
is approved and re-audited; it adds the articulated 2D body and provisional
harness load path. Stage 8A and Stage 8B are approved. Track A A5 is a corrected
reduced 3D flight/classification layer awaiting approval. Its red-team findings
inserted mandatory A5B continuous-contact and shared-state closure before
Integration Gate I2; I2 cannot begin directly from A5. A5B, I2-0 and the
approved I2-1 braced continuation are complete. I2-2A, I2-2B and I2-2C are
approved and complete. I2-2C retains wall support,
explicitly removes the inherited ground-force boundary and seals only after
nominal, fault, perturbation, conservation and timestep-refinement checks.
Stage 9A is also complete: its adaptable static human/harness geometry exactly
preserves the sealed reduced force/moment interface. Stage 9B-0 component laws
are complete and expose the infeasible direct two-branch mapping. Stage 9B-1 is
also complete: an explicit bilateral rigid pelvic yoke and eight routed
tension-only branches pass the static 3D wrench, contact, friction, clearance,
mesh, 27-case adaptation and nine-case independent cable-load gates; the full
repository regression passes 345/345 tests. Because each cable eye moved about 204 mm,
all previous motion is now explicitly stale. Stage 9B-2 static hardware detail
and Stage 9B-3 changed-geometry motion reintegration come next, followed by
detailed attachment uncertainty, distributed cable/guide physics,
environment/fault expansion and the final continuous 3D digital twin. See
`docs/remaining-work-roadmap.md`.

## Initial primary references

- [Flipsky 63100 motor variants and published specifications](https://flipsky.net/products/63100-motor-190kv-5000w)
- [Flipsky 75100 Pro published specifications](https://flipsky.net/collections/v75-series/products/75100-pro-with-aluminum-pcb)
- [Flipsky comparison of 75100/75200 variants](https://flipsky.net/blogs/vesc-tool/the-differences-between-flipsky-75100-series-esc)
- [Project Chrono FEA cable-element documentation](https://api.projectchrono.org/manual_fea_elements.html)
