# Reference Video Engineering Analysis

See the [direct frame and caption review](reference-weight.md) for the corrected drive identification, harness changes, integrated trials and R1 comparison. The earlier study below includes secondary observations.

## Scope and evidence quality

Reference: [JLaservideo, “I Built Real ODM Gear! - Attack On Titan”](https://www.youtube.com/watch?v=8ouS7G6k04A),
published 19 August 2023, duration 18:29.

This report combines:

1. the original YouTube page and video-derived stills;
2. a timestamped Gemini video analysis supplied by the user;
3. a [contemporary illustrated summary](https://www.koc.com.tw/archives/508540);
4. engineering inference, always labelled as inference.

The video is an inspiration source. It is edited entertainment footage, not a
datasheet, controlled experiment, or safety validation.

## Executive finding

The video demonstrates a wearable, powered **dragging/climbing/lifting aid** on
prepared wooden targets. It does not demonstrate general three-dimensional
flight, reliable anchoring to arbitrary structures, closed-loop steering, or a
controlled free-space landing.

Its most useful contribution to this project is not a component choice. It is a
set of failure cases:

- launcher acceleration can trigger the anchor mechanism before impact;
- step-like motor commands can break winch hardware;
- routing line force behind the body creates a large pitching moment;
- a nominally strong line does not protect the anchor, structure, spool,
  gearbox, harness, or wearer from shock load;
- manual raw-throttle control competes with the wearer’s need to brace and
  balance;
- prepared wooden anchor targets and foot contact materially assist the shown
  climbs.

These observations strengthen the staged simulation plan: start after attachment
to a known fixed anchor, model the force path before appearance, and control
line tension rather than treating the motors as unrestricted speed sources.

## Timestamped technical sequence

| Time | Video observation or claim | Confidence | Simulation relevance |
| --- | --- | --- | --- |
| [01:07](https://www.youtube.com/watch?v=8ouS7G6k04A&t=67) | A high-flow/quick-dump CO2 valve replaces a lower-flow approach. | Video-analysis report; high | Launcher pressure and valve flow would be a separate pneumatic model. It is outside the initial winch simulation. |
| [01:45](https://www.youtube.com/watch?v=8ouS7G6k04A&t=105) | A breakaway trailing-line arrangement is used to stabilize a dart in flight and change the loaded attachment orientation after impact. | Video-analysis report; medium-high | Deployment aerodynamics and the load-bearing anchor are separate modes with a discontinuous transition. |
| [02:30](https://www.youtube.com/watch?v=8ouS7G6k04A&t=150) | Kevlar line is described as 2,000 lb and is doubled/reverse-twisted. | Video plus visible label; high | The visible label distinguishes 2,000 lb minimum breaking strength from 400 lb working-load limit. Terminations and unequal sharing still need derating. |
| [03:37](https://www.youtube.com/watch?v=8ouS7G6k04A&t=217) | A miniaturized impact/powder-actuated spike driver is used as the anchor head. | Video-analysis report and still; high | Anchor capacity is substrate- and installation-dependent; it cannot be represented by a universal “attached” Boolean in a later anchor model. |
| [04:14](https://www.youtube.com/watch?v=8ouS7G6k04A&t=254) | The launcher is changed to two darts per hip, four total, with paired darts sharing a loop. | Video-analysis report; high | Redundancy does not guarantee equal dynamic load sharing. Each anchor and loop segment would require its own state and capacity. |
| [04:34](https://www.youtube.com/watch?v=8ouS7G6k04A&t=274) | A metal spring/striker arrangement triggers paired CO2 chambers. | Video-analysis report; medium-high | Relevant only if launcher simulation is later authorized. |
| [05:01](https://www.youtube.com/watch?v=8ouS7G6k04A&t=301) | Anchor charges fire prematurely under launch acceleration. | Video-analysis report; high | Shows that launch inertial loads can activate an impact mechanism; deployment and attachment cannot be assumed independent. |
| [05:57](https://www.youtube.com/watch?v=8ouS7G6k04A&t=357s) | Two new motors appear in the comparison graphic marked Flipsky 80100 130KV. The next close-up shows two motors on a waist frame. | Frames checked 18 December 2026 | The owned 63100 140KV pair differs. Final installed motor identity is unconfirmed. |
| [06:18](https://www.youtube.com/watch?v=8ouS7G6k04A&t=378s) | The first reel test is abrupt. A bent drive assembly is shown. | Frame and captions checked 18 December 2026 | The first failed part and exact cause are unresolved. |
| [06:22](https://www.youtube.com/watch?v=8ouS7G6k04A&t=382s) | The gearbox graphic specifies 3:1. A planetary reducer is visible at 11:08. | Frames checked 18 December 2026 | The graphic does not verify final gearing or performance under load. |
| [07:06](https://www.youtube.com/watch?v=8ouS7G6k04A&t=426s) | He attributes the forward pitch to the pull behind his centre of mass. | Frames and captions checked 18 December 2026 | Keep exit positions and wearer mass distribution separate. |
| [07:44](https://www.youtube.com/watch?v=8ouS7G6k04A&t=464s) | He rejects foot straps because bending the leg loses tension. He illustrates a forward redirect at 7:50 and hangs with knees bent at 7:57. | Frames and captions checked 18 December 2026 | The body geometry changes during movement. The illustrated centre is unmeasured. |
| [10:45](https://www.youtube.com/watch?v=8ouS7G6k04A&t=645) | Multiple aiming lasers and a rangefinder are added. | Video-analysis report; medium-high | Aiming aids do not establish anchor capacity or reliable attachment. Not part of the initial model. |
| [11:07](https://www.youtube.com/watch?v=8ouS7G6k04A&t=667) | Approximately 60 ft of line and a 35 ft test distance are claimed. | Video-analysis report; medium-high | Spool capacity and changing effective radius matter. Exact usable loaded length remains unknown. |
| [12:46](https://www.youtube.com/watch?v=8ouS7G6k04A&t=766) | The wearer attempts to use the moving line for physical balance. | Video-analysis report; high | Human-in-the-loop commands, bracing, and hand clearance are coupled; raw handheld throttles are a weak control interface for this task. |
| [13:06](https://www.youtube.com/watch?v=8ouS7G6k04A&t=786) | Heat is mentioned, and an attachment/portion of the prepared wall fails. | Video-analysis report; medium-high | Thermal state and anchor/support capacity are independent constraints. “Motor can pull” does not mean the load path can carry the force. |
| [15:27](https://www.youtube.com/watch?v=8ouS7G6k04A&t=927) | The wearer braces a hand against the interior wall. | Frame checked 13 December 2026 | An ideal torso pad does not capture hand bracing. |
| [16:32](https://www.youtube.com/watch?v=8ouS7G6k04A&t=992) and [16:38](https://www.youtube.com/watch?v=8ouS7G6k04A&t=998) | The wearer's boot meets the exterior wall below the opening. | Frames checked 13 December 2026. These replace the earlier 14:24 pointer for exterior contact. | Keep wall interaction in scope. The images cannot quantify forces, height or repeatability. |

## Reference-build inventory

| Subsystem | What can be established | What remains unknown |
| --- | --- | --- |
| Motors | Flipsky 80100 130KV visible in the new-motor comparison at 5:57. | Final installed model, resistance, torque curve and thermal limits. |
| Gearboxes | The 6:22 graphic states 3:1. A planetary reducer is visible at 11:08. | Installed ratio, efficiency, backlash, inertia, torque rating and durability. |
| Drums | Custom lateral spools. | Core/flange radii, width, inertia, winding quality, and layer count. |
| Line | Emma Kites braided yellow Kevlar label at 2:30, MBS 2,000 lb and WLL 400 lb. The presenter describes doubling the line. | Exact installed length, diameter, stiffness, termination, bend losses and tension sharing. |
| Launcher | CO2 barrel/quick-dump valve; paired dart launchers. | Pressure history, projectile mass/speed, recoil, reliability, and containment. |
| Anchor | Impact/powder-actuated spike mechanism demonstrated in prepared wood. | Capacity for any other substrate, edge effects, cyclic/dynamic capacity, and reliable proof-load state. |
| Frame | Rigid bilateral rear/hip assembly. | Material, joints, mass properties, fatigue capacity, and certified load paths. |
| Harness | Climbing-style waist and leg harness is visible. | Exact model/rating, permitted loading directions, fit, load distribution, and injury thresholds. |
| Line routing | Rear winches with added pulleys bringing the external line of action toward the front/centre of the pelvis. | Pulley ratings, friction, bearing losses, rope bend radius, and frame reactions. |
| Electrical | Batteries, ESCs, wiring, and wireless/manual control are present or implied. | Exact voltage, capacity, current limits, ESC type, control law, telemetry, thermal protection, and loss data. |
| Braking/holding | Static holding occurs during some shots. | Whether it is active motor torque, regenerative braking, gearbox friction, or a mechanical brake. |

### Crucial line-rating correction

The visible label reads approximately:

```text
60'/16 m braided line
MBS: 2000 lb
WLL: 400 lb
Yellow Kevlar
```

Converted, 2,000 lbf is about 8.90 kN minimum breaking strength and 400 lbf is
about 1.78 kN working-load limit. The latter is the relevant labelled working
limit before considering knots/terminations, bending, wear, shock, temperature,
or unequal sharing. Doubling two strands does not justify blindly doubling the
allowable system load.

We are **not selecting this line**. Cable material and construction remain open
design variables.

## Mechanical interpretation

The external load path after the pulley modification is approximately:

```text
structure/anchor
  → line
  → body-mounted redirect pulley
  → drum
  → gearbox and motor mounts
  → frame
  → harness
  → pelvis/torso
```

The redirect pulley changes the external line of action seen by the wearer, but
it applies its own vector-sum reaction to the frame. A visually well-placed line
exit is therefore not enough; the entire frame and harness reaction field must
be included.

The initial rear exit creates a moment approximately described by
`M = r × T`, where `r` is the vector from body centre of mass to the effective
line-force application point. Moving the point closer to the centre of mass
reduces that moment for one posture and line direction. It does not guarantee
low moment for every body orientation or for unequal left/right tensions.

## Lessons we will carry into simulation

1. **Harness geometry is a design variable.** We will compare central ventral,
   bilateral pelvic, dorsal, and bridle/routed attachment concepts in 2D/3D.
2. **Control the physical quantity that matters.** Raw throttle or equal drum
   speed is inadequate. Later stages should use line-length/speed sensing plus
   tension feedback and a coupled supervisor. Equal tension is one possible
   command, not a universal rule for steering.
3. **Slack pickup is an event.** A low-stretch line can generate a large
   transient when it becomes taut. Cable stiffness must be measured/sourced,
   not approximated as “zero stretch.”
4. **Separate peak and continuous capability.** Lift, acceleration, hold, and
   regeneration exercise different motor/ESC/battery/gearbox limits.
5. **Passive holding deserves evaluation.** A rated brake or other passive
   load-holding element may reduce zero-speed current and provide a defined
   state on power loss. No choice is frozen yet.
6. **Anchor capacity is its own subsystem.** The initial winch model starts with
   a pre-attached, ideal fixed anchor. Later anchor models need substrate,
   direction, edge distance, damage, and uncertainty.
7. **Human contact matters.** Wall/foot contact materially changes the shown
   ascent. A future reproduction must not label contact-assisted climbing as
   free-space winch motion.

## Decisions we will not copy from the video

- powder-actuated projectiles;
- prepared-wood-only anchors;
- rear-waist line exits without comparison;
- raw independent handheld throttles;
- lack of visible tension sensing;
- active motor holding as an assumed braking solution;
- a gearbox ratio selected from appearance or precedent;
- cable selection from breaking strength alone.

## Open harness/layout candidates

| Candidate | Possible benefit | Main concern to simulate |
| --- | --- | --- |
| Central ventral/pelvic point | Line of action can pass near whole-body centre of mass in a neutral seated posture. | Concentrated pelvic load, front-line interference, posture-dependent pitch. |
| Bilateral left/right pelvic points | Natural pairing with two lines and potential roll/yaw authority. | Unequal tension can torque the pelvis/torso; bridge/frame load sharing. |
| Dorsal/upper-back point | Keeps line away from hands/front equipment. | Strong face-forward pitch and chest/shoulder loading for many pull directions. |
| Floating bridle/yoke routed toward instantaneous load direction | Can reduce moment across a wider direction range. | Added travel, pinch/entanglement, pulley reactions, complexity, and failure modes. |

Selection metrics will include peak harness-point force, pelvic/spinal moment,
body angular acceleration, jerk, line clearance, frame reactions, entanglement
risk, and behavior after one-line loss. No harness location is frozen in Stage 0.

## Gear-ratio insight, not a design selection

The video’s 3:1 label is useful because it emphasizes line speed. Our earlier
20:1 idea emphasizes force. At no load:

```text
line speed = 2 π × drum radius × motor RPM / (60 × ratio)
```

For illustration only, a 25 mm effective drum radius and the published 140KV
motor-curve no-load point of 6,500 RPM at 48 V produce approximately:

| Ratio | Ideal no-load line speed |
| --- | ---: |
| 3:1 | 5.67 m/s |
| 20:1 | 0.85 m/s |

At 6S nominal voltage using ideal 140KV scaling, the same illustration gives
about 2.71 m/s versus 0.41 m/s. These are **not loaded predictions**: voltage
sag, motor torque, current limits, efficiency, drum layers, and controller
limits are omitted. They show why gearbox ratio, battery voltage, and drum
radius must be selected together rather than inherited from either the video or
the original parts list.

## Corrections to the supplied Gemini analysis

- “2,000 lb Kevlar” is a breaking-strength label, not the labelled working
  limit; the visible WLL is 400 lb.
- The gearbox ratio is visible as 3:1, so it is not wholly unknown.
- The video shows that direct drive failed for **that build and command**, not
  that every direct-drive 63100 design is impossible.
- Low-stretch Kevlar is not infinitely stiff. We need an axial stiffness/strain
  curve for the selected line.
- Routing through the centre of mass minimizes one moment for one geometry; it
  is not universally “slightly above the centre of mass.”
- Equal speed can create unequal tension, and equal tension may prevent desired
  steering. The later controller must be geometry-aware and tension-aware.
- The observed heat cannot be assigned specifically to our motor or Dual 75100
  without exact hardware and telemetry.

