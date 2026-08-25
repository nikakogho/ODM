# Stage 5 — Sampled controller, electrical limits, regeneration and heat

## Decision awaiting approval

The Stage 5 development model passes all 13 declared checks. The controller
runs every 5 ms, actuators take time to change state, line tension is not
inferred from motor current, the battery can refuse regenerative energy, and
motor/ESC/battery temperatures change with calculated loss.

This is still a simulation-development pass, not proof of a human-carrying
machine. Most mechanical dimensions and all thermal networks are provisional.

## Editable inputs

The exact input file is `simulation/scenarios/stage_05_controller_thermal.json`.
Every value below is loaded from that file.

| Subsystem | Stage 5 baseline | Why it is here |
|---|---:|---|
| Moving mass | 160 kg | 120 kg person plus 40 kg provisional equipment allowance |
| Loaded capstan | 30 mm constant radius, six wraps | Keeps loaded torque independent of storage fill |
| Retraction tail | 40 N | Applies only while retracting, not during launch |
| Drive | owned Flipsky 63100 140KV, 16:1 reduction | Uses the bought motor and a selectable gearbox |
| Motor phase limit | +100 A / −60 A braking | Separates motor current from battery current |
| Battery screen | 14S2P P45B, 9 Ah, 58.8 V full | 14S respects the motor's published range |
| Pack limits | 90 A discharge, 9 A regeneration | Conservative selectable screen, not pack approval |
| Supervisor | 200 Hz | Makes sampling, timeouts and delayed reactions visible |
| Physics step | 0.5 ms | Ten mechanical steps per supervisor sample |
| Operating tension boundary | 3.5 kN | Development cutout, not a fall-arrest rating |

Flipsky publishes 4–14S and 100 A maximum for the 63100 family, so the former
16S screen contradicted the owned motor's range even though the ESC accepts
more voltage. The Dual 75100 listing publishes 14–84 V, 100 A continuous per
channel subject to cooling, encoder/Hall inputs and regenerative capability.
The exact owned ESC label, revision and firmware remain required.

The provisional P45B data use the manufacturer's 4.5 Ah typical capacity,
4.2 V charge voltage, 45 A continuous discharge, 13.5 A maximum charge and
15 mΩ DC impedance. Stage 5 chooses only 9 A pack regeneration because the
whole pack, BMS, interconnects and temperature—not just the cell—must accept
charging. VESC's setup documentation likewise says the battery regeneration
limit must not exceed the battery/BMS charge capability.

Sources:

- [Flipsky 63100 published motor range](https://flipsky.net/products/63100-motor-190kv-5000w)
- [Flipsky Dual 75100 published controller data](https://flipsky.net/collections/electronic-products/products/dual-75100-with-aluminum-pcb)
- [Molicel P45B product data sheet](https://www.molicel.com/wp-content/uploads/INR21700P45B_1.2_Product-Data-Sheet-of-INR-21700-P45B-80109.pdf)
- [VESC explanation of battery regeneration limits](https://www.vesc-project.com/node/180?page=1)

## Simulated mechanism

```text
14S battery → protection → Dual 75100 → 63100 motor
                                            │
                           load-disconnecting torque limiter
                                            │
                           spring-applied power-off brake
                                            │
                                      16:1 gearbox
                                            │
                          verified positive launch clutch
                                            │
                            supported 30 mm traction capstan
                                            │
                       rope elasticity/slack/traction capacity
                                            │
                                      160 kg payload
```

The inexpensive prototype layout is a straight coaxial, bearing-supported
cartridge. A 12–15 mm supported jackshaft adapts the measured 8/10 mm motor
shaft to commodity brake/limiter bores. The gearbox does not carry capstan rope
side-load. It is longer than a folded module but avoids an extra clutch rotor,
large belt tension, extra bearings and difficult alignment.

Industrial Neugart/Mayr/Mönninghoff parts remain rating references, not the
purchase list. The cost-target path is:

1. standard Chinese 16:1 planetary gearbox with vendor drawing and custom
   motor adapter;
2. commodity 24 V spring-applied brake with sample-tested torque, release
   switch, response time and stop energy;
3. stock ball-detent disconnecting limiter or a replaceable shear cartridge
   for early unmanned tests;
4. machined steel dog clutch on a supported shaft, with separate open and
   locked switches;
5. flaked-rope bag and releasable low-drag guide for launch, not a high-speed
   motorized level-wind spool.

The target—not a quotation—is USD 350–700 of new mechanical parts per axis and
USD 350–700 shared across the two-axis battery, protection, sensors and wiring.
Bought motors, ESC, remote and telemetry are excluded. Marketplace listings
find suppliers; qualification still requires drawings, a sample, inspection
and bench tests.

## Exact supervisor sequence

| Time/condition | State | Commanded action | Required physical evidence |
|---|---|---|---|
| 0–0.400 s | `DISARMED` | zero motor current; brake applied | hardwired enable healthy |
| 0.400–0.500 s | `CLUTCH_VERIFY` | request lock only below 0.50 rad/s | locked switch agrees |
| 0.500–0.650 s | `BRAKE_RELEASE` | energize release; zero motor current | release switch agrees |
| from 0.650 s | `TAKEUP` | ramp to 0.08 m/s | speed and load sensors plausible |
| payload above 10 mm | `ASCEND` | ramp to 0.20 m/s | all limits healthy |
| 8.000–10.000 s | `CONTROLLED_DESCENT` | ramp to −0.25 m/s | battery has regen headroom |
| after 10.000 s, until ≤0.01 m/s | `REGEN_STOP` | command zero speed | bus and pack limits valid |
| next 15 ms | `CURRENT_ZERO` | command exactly zero phase current | current physically decays |
| afterward | `HOLD` | apply spring brake | applied state is proven |

`CURRENT_ZERO` is a verification correction. Without it, brake and residual
motor torque briefly added to about 185 N·m at the gearbox. The decay interval
reduces the nominal peak to 144.3 N·m, below the provisional 192 N·m transient
screen.

The minimum sensor set is redundant in kind: motor Hall speed, independent
capstan encoder, line load cell, motor/ESC temperatures, pack voltage/current,
brake state, clutch open/locked state, limiter trip state, hardwired enable and
remote heartbeat. No single radio packet, software value, encoder or tension
sensor proves a safe mechanical state.

## Fault logic

| Trigger | Detection | Simulated response | Result |
|---|---|---|---|
| Remote packets stop at 5.000 s | 100 ms timeout | zero current; brake after 60 ms delay and 50 ms ramp | `REMOTE_TIMEOUT`; stopped |
| Capstan encoder freezes at 5.000 s | Hall disagreement >0.05 m/s for 50 ms | limit current, then fault stop and brake | `ENCODER_DISAGREEMENT`; stopped |
| Load cell freezes low at 4.800 s; snag at 5.000 s | tension cutout is blind | 6.5 N·m limiter trips after 10 ms overload; brake stops load path | limiter trip; 3.434 kN peak |
| Descent begins with full battery | above 58.2 V regen cutoff | refuse regeneration; mechanically brake | `REGEN_UNAVAILABLE`; 43.5 mm drop |
| Motor starts at 88 °C | linear 80–100 °C derate | current ceiling falls from 100 A to 60 A | cycle completes |

Brake application is not instantaneous and a snag does not delete velocity.
Motor current follows a 2 ms first-order loop; brake application uses a 60 ms
detection delay and 50 ms torque ramp. Gearbox motoring and backdrive
efficiencies are separate (0.92 and 0.85).

## Results

| Case | Peak tension | Peak phase current | Electrical/thermal result | Terminal state |
|---|---:|---:|---|---|
| Nominal ascent/descent/stop | 1.807 kN | 54.52 A | 124.24 J regenerated; motor 28.60 °C | `HOLD`, no fault |
| Remote loss | 1.973 kN | 54.52 A | detected fault stops capstan | `FAULT_STOP` |
| Frozen capstan encoder | 2.030 kN | 60.00 A | Hall comparison detects it | `FAULT_STOP` |
| Hidden snag | 3.434 kN | 93.54 A | limiter opens; brake takes 44.56 J | `FAULT_STOP` |
| Full battery | 2.856 kN | 54.52 A | 0 J regen; brake takes 38.61 J | `FAULT_STOP` |
| Preheated motor | 1.807 kN | 54.52 A | current ceiling derated to 60 A | `HOLD`, no fault |

Across all cases, bus voltage is 49.72–58.79 V, phase current stays at or below
100 A, operational tension stays within 3.5 kN, and output load-path torque is
below 192 N·m. Halving the physics step changes final position by 0.018 mm,
peak tension by 1.14 N and peak motor temperature by 0.00014 °C.

```powershell
python simulation/scripts/run_stage_05.py --run-id candidate_sampled_controller
python -m unittest discover -s simulation/tests -v
```

Complete CSV histories, events, hashes and solver settings are under
`simulation/results/stage_05/candidate_sampled_controller/`.

## Fresh-eye criticism and corrections

| Criticism | Why it mattered | Adopted correction |
|---|---|---|
| Reference clutch is about 1,000 rpm | at 30 mm radius that is only 3.14 m/s, not a provisional 10 m/s launch | it is a retraction reference only; A1 models it open and sets real open-side speed |
| 40 N tail had leaked into launch thinking | 40 N over 25 m consumes 1,000 J before drag or inertia | retraction keeps 40 N; launch sweeps 0.5–5 N using flaked rope |
| Folded belt sketch omitted hard parts | 144.3 N·m at 30/40/50 mm pitch radius means 4.81/3.61/2.89 kN belt-force difference | straight supported cartridge is baseline; folding waits for full bearing/belt/guard analysis |
| Input limiter was over-credited | rope-side shock reaches clutch/shaft/gearbox without first crossing it | external-backdrive screen is separate; limiter is never called fall protection |

## Deliberately failed external-shock screen

A 6.0 kN rope-side load at 30 mm radius is 180 N·m and bypasses the input
limiter. A 250 N·m clutch divided by a 1.5 factor provides only 166.7 N·m, so
that reference fails the boundary. If the drivetrain had to take the full
6.865 kN line operating limit with a 1.5 factor, the clutch/shaft screen is:

```text
6,864.655 N × 0.030 m × 1.5 = 308.9 N·m
```

The model instead assigns fall arrest to an independent path and restricts the
powered drivetrain to a 3.5 kN operational cutout. This is an architecture
boundary, not a safety claim.

## Approval gate and next step

Approve Stage 5 only if the state sequence, limits, six cases and failed
external-shock boundary are understandable and acceptable.

After approval, the next step is **Track A1**: one-dimensional projectile,
launch force/energy, recoil, tether mass, flaked-rope payout, 0.5–5 N launch
drag, split open-clutch inertias and guide/storage speed. After A1 is understood
we proceed to Retraction Stage 6, the two-line 2D point mass. This keeps the
launch track from falling too far behind before Integration Gate I1.
