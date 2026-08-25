# Integration Gate I2-2B — dynamic supported wall transition

## Outcome

I2-2B passes its development gate: **16 of 16 model acceptance checks** and
**12 of 12 focused regression tests** pass. The simulation begins from the
exact sealed I2-1 state, moves the 160 kg design body to the wall under applied
forces, transfers its vertical load from the ground to the two cables, applies
both spring brakes, and remains motionless against the compliant wall pad.

This is a simulation milestone, not a build or human-use authorization. The
model is explicitly marked `hardware_predictive: false`, never releases the
support boundary, and never attempts ascent.

## The sequence in plain language

The initial I2-1 checkpoint is a stationary, structurally braced proof state
with approximately 303 N in each line. I2-2B then performs the following
continuous sequence without resetting the clock or body state:

1. At 0.250 s, each holding brake starts releasing while both positive drive
   clutches remain locked. The clutch is deliberately *not* opened: opening it
   would disconnect the motor from the line during active tension control.
2. At 0.600 s, closed-loop control reduces each line from the proof load toward
   the 75 N low-tension approach band.
3. At 10.635 s, the actual measured state—not a timer alone—has settled enough
   to begin transferring the structural-brace reaction to a finite ground
   contact.
4. At 13.630 s, brace load is zero, ground support is valid, and both lines are
   in the allowed low-tension range. A bounded external locomotion force starts
   moving the body toward the wall. Body position is integrated from the force
   balance; no position trajectory is imposed.
5. The approach is capped at 0.350 m/s, then at 0.050 m/s inside the last
   0.30 m, and 0.020 m/s inside the last 0.05 m. Cable paid length is updated at
   every Runge–Kutta substage so the capstan and moving endpoints stay paired.
6. At 39.515 s, a unilateral compliant wall pad has exceeded the 10 N contact
   threshold continuously for 0.200 s. Only then does load transfer begin.
7. Line tension ramps toward the geometry-dependent value needed to carry the
   complete vertical load. The transition cannot complete until actual line
   load, wall contact, ground unloading, capstan motion, body motion and pose
   all satisfy their gates.
8. At 47.230 s, both motors continue holding tension while the spring brakes
   ramp on for 0.350 s. Motor torque is removed only after the brakes are
   engaged. The system then completes a one-second brake-held observation and
   remains in that supported state to the end of the 60 s run.

The inherited absolute clock advances from `8.3352 s` to `68.3352 s`.

## Nominal result

| Quantity | Result | Gate or interpretation |
|---|---:|---|
| Final left/right line tension | 801.127 / 801.127 N | Equals recomputed 801.127 N full-support target |
| Peak line tension | 801.205 N | Only 0.078 N above final target |
| Maximum line-tracking error | 60.0 N | At the intentional command transition; within gate |
| Maximum left/right mismatch | 0.000000069 N | Symmetric result |
| Final ground normal | 0.000 N | Ground is available but unloaded |
| Final wall normal | 163.308 N | Wall provides the remaining horizontal reaction |
| Peak wall normal | 190.517 N | 21.9% declared contact utilization |
| Final / peak wall penetration | 5.444 / 6.300 mm | Finite 30 kN/m, 2 kN·s/m pad |
| Maximum ground utilization | 79.528% | Below the declared 80% combined gate, but close |
| Maximum body speed | 0.350 m/s | Equals the general approach cap |
| Final COM speed | 1.20e-13 m/s | Settled |
| Final angular speed | 1.87e-12 rad/s | Settled |
| Peak phase current | 23.449 A | No electrical or mechanical limiter trip |
| Peak motor / ESC temperature | 25.38 / 25.65 °C | This short idealized run is not a thermal endurance result |

The 79.528% ground-contact result leaves only 0.472 percentage points to the
development gate. That is a valid pass for this declared toy boundary, but not
useful real-hardware margin. I2-2C must either reduce the approach demand or
replace provisional ground/contact parameters with measured, uncertainty-aware
values before treating the transition as hardware-predictive.

## Physics and numerical checks

The moving body is a continuous 26-state articulated 3D model. Forces from
gravity, both cable directions, brace, ground, wall, joints and the bounded
locomotion driver are evaluated in the dynamics. Both generalized capstan axes,
motor electrical states, battery state and thermal states remain coupled to the
motion.

| Invariant or refinement check | Maximum result |
|---|---:|
| Exact I2-1 checkpoint import error | 0.000e+00 |
| Articulated joint position closure | 9.358e-14 m |
| Articulated joint velocity closure | 8.352e-13 m/s |
| Cable transport / endpoint residual | 4.381e-12 |
| Linear-momentum residual | 7.555e-13 N·s |
| Angular-momentum residual | 1.206e-11 N·m·s |
| Mechanical-energy ledger residual | 0.01241 J |
| 1.0 ms vs 0.5 ms final-position difference | 2.351e-08 m |
| 1.0 ms vs 0.5 ms peak-tension difference | 0.1296 N |
| Approach-start-to-contact duration difference | 3.553e-15 s |

The absolute wall-contact timestamps differ by 0.485 s under refinement. The
same 0.485 s shift occurs at approach start because the earlier hybrid
low-tension-capture gate crosses on a different controller sample. Once the
approach begins, its contact duration agrees to floating-point precision. The
acceptance check therefore uses this phase-relative duration and records the
absolute shift rather than hiding it.

## Fault and stress matrix

Every injected fault is detected, enters a coordinated stopped state, keeps a
declared support path, and avoids support release or unsupported ascent.

| Injection | Detected result | Stop time from I2-2B start |
|---|---|---:|
| Support feedback disappears | `SUPPORT_FEEDBACK_LOSS` | 3.000 s |
| Right capstan encoder freezes | `RIGHT_ENCODER_DISAGREEMENT` | 15.130 s |
| Right keeper feedback disappears | `RIGHT_KEEPER_FEEDBACK_LOSS` | 11.000 s |
| Wall sensor remains low during real contact | `WALL_CONTACT_SENSOR_DISAGREEMENT` | 40.320 s |
| Remote heartbeat disappears | `REMOTE_TIMEOUT` | 10.250 s |
| Motion command exceeds declared range | `COMMAND_RANGE_REJECTED` | 2.000 s |
| Right tension sensor is biased low | `LINE_TENSION_MISMATCH` | 22.560 s |

This matrix checks the controller response in the model. It does not establish
sensor diagnostic coverage, fault independence, brake certification or safe
human outcomes in physical hardware.

## Problems found during the segment and their resolutions

1. The A5B receiver used a 5 µs impact/contact step and a very stiff keeper.
   Reusing it directly at the 1 ms slow-motion step falsely created slack.
   I2-2B now imports the exact sealed projectile poses as explicit rigid keeper
   constraints and recomputes their reactions at every force evaluation.
2. Wall damping was initially active before contact, allowing a wall seven
   metres away to influence the body. The wall law is now strictly unilateral:
   it produces no normal force without positive penetration.
3. A timer could initially declare the transfer complete without proving that
   the cable carried the load. Completion now requires actual tension, wall
   contact, ground-normal, body-motion and capstan-motion gates.
4. Removing motor torque as the brake began allowed the line to unload. Motor
   control now remains active through the 0.350 s brake ramp and hands off only
   after the brake is engaged and motion is near zero.
5. The first near-wall controller produced a 247 N tracking surge and 88.2%
   ground utilization. Symmetric approach tension correction reduced the
   accepted run to 60 N maximum tracking error and 79.528% ground utilization.
6. Updating paid cable length outside the Runge–Kutta substages created a false
   522 J energy residual. Stage-consistent cable transport and boundary work
   reduce the residual to 0.01241 J.

## Exact model boundary: what we have and what we do not

We now have a continuous, force-driven 3D transition with an articulated body,
two motorized cable axes, finite ground and wall reactions, retained receiver
attachments, drive/brake sequencing, state continuity, conservation ledgers,
fault stops and refinement evidence.

We do **not** yet have measured physical hardware data for the cable, wall pad,
shoe/ground contact, gearbox efficiency or inertias; distributed cable mass,
sag, waves, guides or whip; anatomical pressure and injury criteria; feet and
gait dynamics; a manufactured chassis or fairlead route; an actual harness
model with strap routing and body pressure; structural flex/fatigue; verified
brake and clutch parts; redundant safety architecture; or arbitrary-wall hook
attachment. The retained projectile/receiver is still the preinstalled
engineered-receiver concept, not validated attachment to an arbitrary wall.

The generalized `J_eq = 0.33 kg·m²` remains a controller coordinate, not a
measured decomposition of motor, gearbox, capstan and brake inertia. Therefore
the simulation does not claim physical drivetrain angular-momentum closure.

## Decision and next gate

I2-2B is ready to close as a **simulation-development pass**. The next segment
should be **I2-2C: first wall-supported ascent with support retained**. It should
start from the sealed I2-2B checkpoint, raise the body only a short declared
distance, retain wall contact, model changing cable geometry continuously, and
abort into a supported brake hold under all injected faults. It must not yet
release wall support or claim free climbing.

Before the later full-design 3D gate, the model must replace every editable
placeholder with entered or measured component dimensions and properties,
including exact motor/gearbox/brake/capstan inertias, harness geometry and strap
routing, cable and termination data, body dimensions, wall interface geometry,
battery, structure and sensor placement. Distributed cable and contact-pressure
models must also be integrated. The simulation inputs remain parameterized so
those measurements can be supplied when the hardware is available.

## Reproduce

```powershell
python simulation/scripts/run_integration_i2_supported_transition.py --run-id candidate_supported_transition_3d
python -m unittest simulation.tests.test_integration_i2_supported_transition_3d -v
```

Canonical artifacts are in
`simulation/results/integration_i2_supported_transition/candidate_supported_transition_3d/`.
