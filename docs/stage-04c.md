# Stage 4C — Real-component clutch, brake and limiter dynamics

## Decision

The proposed Stage 4B mechanism is physically realizable as an assembly of
ordinary industrial component classes. Stage 4C therefore carries this
load-path order forward:

```text
Flipsky 63100 motor
        │
        ▼
load-disconnecting torque limiter ── trip switch
        │
spring-applied / electrically released brake ── release monitor
        │
16:1 planetary gearbox
        │
bistable positive tooth clutch ── open/closed sensor
        │
separately supported constant-radius traction capstan
        │
40 N controlled tail ── low-tension level-wind storage spool
```

The ordering is intentional:

- The **torque limiter** disconnects motor drive after a sustained overload. It
  is not a holding brake.
- The **spring-applied brake** is downstream of that limiter, on the gearbox
  input. It can therefore stop and hold the gearbox/capstan even after the
  limiter opens or electrical power disappears.
- The **gearbox** changes speed and torque. Its output shaft is not used as a
  capstan bearing; a separate bearing cartridge takes radial line load.
- The **bistable clutch** is on the gearbox output. It disconnects the capstan
  for projectile payout without back-driving the gearbox and remains in its
  commanded state without continuous coil power.
- The **storage spool** sees the controlled low-tension tail, not the suspended
  load. Its changing radius does not change lifting torque.

This is more complex and heavier than a motor-plus-gearbox sketch, but every
function has a real counterpart and a separately testable fault state.

## Current component-class screen

These are reference rating classes, not the default purchase list, purchase
approvals or exact order codes. The premium Neugart/Mayr/Mönninghoff stack is a
useful published envelope; the cost-target candidate must meet the same
modeled interfaces and loads with qualified Chinese standard/custom parts.

| Function | Reference component class | Modeled point | Why it is plausible | Still required |
| --- | --- | ---: | --- | --- |
| Motor | Owned Flipsky 63100, 140 KV | 100 A current ceiling | Manufacturer publishes 8 mm round, 10 mm D, and 10 mm round variants, so a matching adapter is possible | Measure which two motors are actually owned |
| Gearbox | Neugart PLE080-class, 16:1, two-stage | 102 N m continuous; 192 N m maximum; 92% efficiency | The product family publishes ratio 16 and the screened torque range | Exact order code, adapter, continuous input-speed point, emergency-stop duty |
| Launch disconnect | Mönninghoff Type 556 M1 size-23-class bistable tooth clutch | 250 N m retraction benchmark only | Positive, slip-free locked state; changes state with a pulse; holds state without power | Its approximately 1,000 rpm speed rating limits 30 mm-radius payout to 3.14 m/s, so it is not selected for launch; A1 must set the actual open-side speed requirement |
| Hold/stop | Mayr ROBA-servostop Classic size-90-class | 9.8 N m input; 144.3 N m output-equivalent | Spring-applied fail-safe brake; manufacturer lists emergency-stop suitability | Exact design, hub bore, switching times, friction work, wear/air-gap monitoring and stop count |
| Overload disconnect | Mayr EAS-compact size-01-class | 6.5 N m input setting; 95.7 N m output-equivalent | Load-separating positive limiter; 5–50 N m size range | Exact variant, trip tolerance, switch latency, ratcheting versus synchronous reset and containment |

The nominal input-side motor demand is below the 6.5 N m limiter setting. The
limiter is deliberately below the gearbox continuous-output screen after ratio
and efficiency are applied. A snag causes it to trip; the brake then arrests
the disconnected gearbox/capstan load path.

### Packaging and launch correction after independent review

The reference parts are not tiny. The PLE080 two-stage family is approximately
80 mm housing diameter and 150.5 mm long with a 20 mm × 40 mm output shaft. The
9.8 N m brake class is 90 mm outside diameter and 39.3 mm long. The 250 N m
tooth-clutch class is approximately 114 mm diameter and 85 mm long. Adding the
100 mm motor body, limiter, couplings, external capstan bearings and guards
makes a straight coaxial module roughly half a metre long before packaging
detail. Two such straight modules would be physically buildable as a bench
prototype but poor wearable packaging.

The folded two-shaft arrangement is no longer the baseline. It hid a second
independently supported clutch rotor and large belt forces. At the modeled
144.3 N m transient, a 30/40/50 mm belt pitch radius requires at least
4.81/3.61/2.89 kN tight-minus-slack belt force before preload.

The inexpensive bench baseline is therefore a **straight, bearing-supported
coaxial cartridge**:

```text
motor — flexible coupling — 12–15 mm supported input jackshaft
                         — limiter — power-off brake — gearbox
                         — supported clutch input half || clutch output half
                         — separately supported capstan
```

The jackshaft resolves the 8/10 mm motor-shaft mismatch with limiters and brakes
whose useful bores begin around 10–13 mm. The capstan bearings still isolate the
gearbox from rope side-load. Folding remains a later 3D trade study after belt,
bearing, deflection, guard and housing calculations.

For a later mass/volume reduction, a Chinese transmission shop could feasibly
machine a custom face-dog or sliding-dog clutch on the supported capstan shaft.
At a 40 mm dog pitch radius, the modeled 144.3 N m transient corresponds to
about 3.61 kN total tangential dog force before its design factor. That is a
normal machined-steel load scale, but it does **not** validate a custom clutch.
The RFQ would need tooth count and pressure faces, 42CrMo/4140-class material,
heat treatment/hardness, root fillets, axial actuator force/stroke, mechanical
detents, engagement chamfers, position sensing, fatigue calculation, tolerance
stack, FEA and proof/fatigue test requirements. Until those exist, the larger
commercial clutch remains the conservative simulation envelope.

The requested “slip clutch” function is deliberately split. A friction clutch
that continuously slips during a snag turns fault energy into uncontrolled
heat and may keep pulling. The baseline uses a positive, load-disconnecting
ball-detent limiter for overload and a separate positive tooth clutch for
launch disconnect. Slip exists at the capstan only as a modeled abnormal
traction state.

Launch and retraction now have distinct tail systems. Retraction provisionally
uses 40 N. Launch sweeps only 0.5–5 N; otherwise 40 N over 25 m consumes 1,000 J
before projectile drag or rope acceleration. The cheap first prototype uses a
manually flaked rope bag plus a releasable pinch/tail-tensioner rather than a
high-speed motorized level-wind spool. At 10 m/s a 20 mm spool core would reach
about 4,775 rpm. Automatic storage remains a later candidate.

The Stage 4C value of 0.33 kg m² is explicitly the connected retraction-side
inertia. Track A1 must split motor/gearbox-side, clutch-half, capstan and storage
inertias while the clutch is open.

Finally, the input limiter protects only against motor-created overload. It
cannot intercept a shock entering through the rope and capstan. Stage 5 adds an
external backdrive/shock boundary case. The working drivetrain is restricted
to its 3.5 kN operational tension cutout; it is not credited as the 6 kN
fall-arrest path. The independent protection model receives that load. If a
future design requires the drivetrain itself to survive the full 6.865 kN line
operating limit with a 1.5 factor, the output clutch/shaft rating must be at
least `6,865 × 0.03 × 1.5 ≈ 309 N m`, so the 250 N m reference is insufficient.

## Dynamic simulation

The model is event-driven and uses a 0.2 ms base step. It includes a unilateral
line, provisional line stiffness/damping, 30 mm capstan radius, six loaded
wraps, 40 N tail tension, finite output-referred inertia, clutch interlock,
brake release/application ramps, limiter trip delay, storage radius and an
energy ledger.

The moving mass is 160 kg: 120 kg person plus a deliberately conservative 40 kg
system allowance.

| Case | Important event/result | Peak tension | Peak input current | End state |
| --- | --- | ---: | ---: | --- |
| Nominal pickup/ascent | Taut at 1.138 s; lift-off at 1.2852 s | 1.820 kN | 53.35 A | 0.720 m upward; no slip |
| Low-friction contamination | `μ = 0.08` caps traction at 816 N | 0.816 kN | 49.74 A | 0.571 m capstan slip; no lift |
| Power loss at 3.0 s | Brake begins after 60 ms and the capstan stops at 3.0604 s | 1.967 kN | 53.35 A before loss | Essentially zero final velocity |
| Hard snag at 3.0 s | Limiter trips at 3.1572 s; stopped at 3.2812 s | 3.499 kN | 91.78 A | Limiter open; brake applied |

The snag produces 144.3 N m peak transmitted output torque. That is above the
102 N m continuous gearbox screen, but below the 192 N m published maximum and
below the clutch's 166.7 N m factored working screen. This only supports a
transient feasibility argument; the gearbox and brake manufacturers must still
approve the exact emergency-stop energy, repetition and duty cycle.

The contaminated case is an important failure result. With six wraps and 40 N
tail force, the capstan equation gives:

```text
traction capacity = tail force × exp(μ × wrap angle)
                  = 40 × exp(0.08 × 12π)
                  ≈ 816 N
```

That is below the 1,569 N static weight. At the provisional nominal `μ = 0.12`,
the capacity is about 3.69 kN. The mechanism cannot be frozen around that
single assumed number: rope/material choice, groove geometry and required wrap
count must eventually be selected from wet, dirty, worn and temperature-swept
tests with a declared margin.

All 13 development checks pass, including the expected low-friction failure,
moving-clutch engagement rejection, power-loss stop, snag trip, torque ratings,
time-step convergence and an energy residual below 2% in every case. This is a
simulation-development pass, not a hardware-prediction pass.

## Critique of the old Chinese-manufacturing note

The old note is a reasonable supplier-search reminder but not yet an RFQ.

1. **AliExpress and Alibaba are discovery channels, not evidence of capability.**
   A seller may be a reseller. Request the legal factory identity, quality
   system, manufacturing/process list, inspection equipment, similar delivered
   products, sample lead time and traceable inspection records. A Chinese
   manufacturer such as Newstart publicly advertises planetary-gearbox ODM and
   different motor interfaces, which establishes that this sort of adaptation
   is manufacturable—not that any particular supplier or product is approved.
2. **The 8.00 mm × 30.00 mm shaft is not a settled constraint.** Flipsky sells
   63100 motors with 8 mm round, 10 mm D and 10 mm round shafts. Thirty
   millimetres may match the 8 mm variant, but the two owned motors must be
   identified and measured before any drawing is released.
3. **“44 mm BCD” and “10 mm pilot” are ambiguous.** The RFQ must state whether
   each value belongs to the motor face, gearbox input adapter, brake, limiter
   or an intermediate cartridge. It also needs hole count, hole diameter/thread,
   clocking, pilot male/female sense, tolerance class and allowable runout.
4. **Customizing a standard motor adapter is preferable to commissioning an
   unknown custom gear train.** Keep the vendor's validated gears, bearings,
   case, lubrication and output shaft where possible. Custom-manufacture the
   motor adapter plate, clamp hub/intermediate shaft, capstan cartridge and
   chassis interfaces around them.
5. **An output-shaft PDF arriving after purchase is too late.** Approved 2D PDF
   drawings and STEP models for every mating interface must be a pre-order
   deliverable. The capstan cartridge is designed from those frozen interfaces,
   then both suppliers sign the same interface-control drawing.

## Gearbox / adapter RFQ package

Send one controlled package with a revision number, units and datum scheme.
The initial inquiry should ask for a standard 16:1 gearbox with a custom motor
adapter, not provide four isolated dimensions.

### Application data

- two identical axes; motor is Flipsky 63100 140 KV;
- attach the exact motor label photographs and measurement report;
- motor shaft variant, diameter, usable engagement length, flat/key geometry,
  axial location, shaft runout and shoulder radius;
- motor-face hole count, thread/clearance, bolt circle, clocking, pilot diameter,
  pilot depth and male/female direction;
- 16:1 target ratio and permitted ratio tolerance;
- input speed range and continuous/peak speed-time histogram;
- continuous output demand, normal transient demand, 144.3 N m modeled stop
  transient, required emergency-stop count and rest/cooling interval;
- input/output rotation direction, ambient/gearbox temperature, orientation,
  shock/vibration and enclosure requirements;
- capstan supported in external bearings: specify gearbox output radial, axial
  and tilting loads at its coupling rather than passing rope side-load through
  the gearbox.

### Vendor data required before order

- exact model and full order code;
- rated continuous, cyclic, maximum and emergency-stop torque for ratio 16;
- permitted input speed versus duty, efficiency/loss map versus speed/torque,
  backlash, torsional stiffness, input/output inertia and breakaway torque;
- output radial/axial/tilting-load limits and bearing life calculation;
- lubrication, seals, temperature range, ingress protection and service life;
- input clamp/hub limits, shaft-material requirements and permitted motor-shaft
  tolerance/runout;
- dimensioned PDF and STEP for motor, gearbox input and gearbox output interfaces;
- mass, centre of gravity and material/heat-treatment specifications for custom
  items;
- inspection plan with concentricity, coaxiality, axial runout, backlash, ratio,
  no-load torque/noise and serialized final inspection results;
- confirmation that the quoted ratings apply with the proposed motor adapter,
  orientation, duty cycle, brake and limiter arrangement;
- sample quantity, production minimum, tooling ownership, revision control,
  lead times and nonconformance/rework procedure.

### Incoming sample tests

The first two units are engineering samples. Before their data can replace the
provisional model inputs, bench testing must check dimensional interfaces,
ratio/backlash, no-load drag, loaded efficiency, thermal rise, torque-limiter
trip distribution, brake release/application timing, brake stop energy,
clutch engagement interlock and repeated full sequence. The capstan/rope coupon
rig is separate and must measure traction and wear across the declared
environmental conditions.

## Files

- [Parameterized scenario](../simulation/scenarios/stage_04c_traction_dynamics.json)
- [Simulation model](../simulation/src/odm_sim/stage04_dynamics.py)
- [Runner](../simulation/scripts/run_stage_04_dynamics.py)
- [Generated report](../simulation/results/stage_04c/candidate_real_components/report.md)
- [Machine summary](../simulation/results/stage_04c/candidate_real_components/summary.json)
- [Full time history](../simulation/results/stage_04c/candidate_real_components/time_history.csv)
- [Event table](../simulation/results/stage_04c/candidate_real_components/events.csv)

## Primary data anchors

- [Flipsky 63100 motor](https://flipsky.net/products/63100-motor-190kv-5000w)
- [Neugart PLE gearbox family](https://www.neugart.com/en-us/gearboxes/economy-gearboxes/ple)
- [Mönninghoff Type 556 bistable tooth clutch](https://moenninghoff.com/en-GB/products/clutches/electromagnetic-tooth-clutches/typ-556)
- [Mayr ROBA-servostop Classic](https://www.mayr.com/en/products/safety-brakes/industrial-brakes/roba-servostop-classic~40610)
- [Mayr EAS-compact](https://www.mayr.com/en/products/torque-limiters/eas-compact~478)
- [Newstart Motion ODM statement](https://www.servogearbox.com/)

## Next gate

Stage 4C was approved as a retraction-model development pass. Stage 5 adds the sampled controller,
electrical bus and regen behavior, thermal states and broader fault injection.
The launcher/attachment track remains parallel and must join this exact cable,
storage and clutch state at Integration Gate I1 after its 1D–2D attachment
stages pass.
