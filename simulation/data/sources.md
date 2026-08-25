# Simulation Data Source Register

Access date for web sources: 2026-07-19.

| ID | Source | Type | Used for | Limitations |
| --- | --- | --- | --- | --- |
| `SRC-USER-140KV` | User statement, 2026-07-16 | Owner-provided identity | Confirms both purchased 63100 motors are 140KV | Shaft option and SKU not supplied |
| `SRC-PARTS` | [`docs/parts.md`](../../docs/parts.md) | Project record | Bought component list and provisional planned items | Several exact variants remain unknown |
| `SRC-MOTOR-PAGE` | [Flipsky 63100 product page](https://flipsky.net/products/63100-motor-190kv-5000w) | Manufacturer product page | KV variants, page maximums, size/mass, speed guidance | Headline maximums are not complete continuous-duty maps |
| `SRC-MOTOR-CURVE` | [Flipsky 63100 140KV 48V curve, Rev 01](https://cdn.shopify.com/s/files/1/0011/4039/1996/files/63100-140KV-48V.pdf?v=1735636721) | Manufacturer test curve | 48V speed/current/torque/efficiency points, resistance, torque constant | Names 10 mm D-shaft SKU; rapid test; not a thermal steady-state curve |
| `SRC-ESC-DUAL-PAGE` | [Flipsky Dual 75100 product page](https://flipsky.net/collections/v75-series/products/dual-75100-with-aluminum-pcb) | Manufacturer product page | Candidate ESC identification and provisional limits | User calls owned board “Dual 75100 Pro”; candidate identity must be confirmed |
| `SRC-VIDEO` | [JLaservideo reference video](https://www.youtube.com/watch?v=8ouS7G6k04A) | Edited demonstration video | Inspiration, observed architecture, tests, and failures | Not controlled, instrumented, or independently validated |
| `SRC-GEMINI-VIDEO` | User-supplied Gemini timestamp analysis of `SRC-VIDEO`, 2026-07-16 | Secondary machine analysis | Timestamp index and claimed chronology | Cross-checked where possible; corrections recorded in video report |
| `SRC-VIDEO-SUMMARY` | [Illustrated contemporary summary](https://www.koc.com.tw/archives/508540) | Secondary article with video stills | Visual cross-check of launcher, 3:1 gearbox, line label, routing, and tests | Translation/editorial summary; not primary test data |
| `SRC-VIDEO-REPORT` | [`docs/video-analysis.md`](../../docs/video-analysis.md) | Project synthesis | Design implications and open decisions | Inspiration only; not component qualification |
| `SRC-STAGE-00` | [`docs/stage-00.md`](../../docs/stage-00.md) | Project specification | Toy-model inputs and acceptance criteria | Synthetic values, not hardware-predictive |
| `SRC-STAGE-03` | [`docs/stage-03.md`](../../docs/stage-03.md) | Verified simulation result | Stage 3 equations, assumptions, limits, numerical checks, and open hardware gate | Positive-motoring model with provisional ESC/battery/inductance inputs |
| `SRC-USER-120KG` | User requirement, 2026-07-19 | Design requirement | Model must include a worst-case person mass of 120 kg | Equipment mass, motion targets, load cases, and validated safety factors remain separate inputs |
| `SRC-STAGE-04A` | [`docs/stage-04a.md`](../../docs/stage-04a.md) | Verified simulation result | Parameter-driven sizing screen and provisional 120 kg load cases | Algebraic screen only; not a product or safety qualification |
| `SRC-ANCHOR-A0` | [`docs/anchor-track-a0.md`](../../docs/anchor-track-a0.md) | Project specification | Remote command, launch, tether payout, contact/capture, and handoff state | Numeric launcher/contact inputs remain unresolved |
| `SRC-ANCHOR-A1` | [`docs/anchor-track-a1.md`](../../docs/anchor-track-a1.md) | Synthetic project simulation | One-dimensional prescribed-force launch, recoil, reduced tether payout, rotating open-clutch inertia and energy ledger | Not hardware-predictive; excludes aerodynamics and contact/capture |
| `SRC-STAGE-06` | [`docs/stage-06.md`](../../docs/stage-06.md) | Synthetic project simulation | Two-cable planar geometry, tension-only reachability, anchor reactions, symmetry, pendulum and ballistic reductions | Point mass only; ideal length actuators; no harness/body rotation or contact |
| `SRC-ANCHOR-A2` | [`docs/anchor-track-a2.md`](../../docs/anchor-track-a2.md) | Synthetic project simulation | Two-dimensional projectile trajectory, finite geometric target/obstacle events, reduced tether drag/sag/payout and recoil | Development model only; no attachment/contact law, projectile attitude or flexible-rope waves |
| `SRC-ANCHOR-A3` | [`docs/anchor-track-a3.md`](../../docs/anchor-track-a3.md) | Synthetic project simulation | Engineered-receiver impact, positive keeper timing, bounce/release, prescribed proof state and post-impact output/slack handoff | All receiver/brake properties are provisional; arbitrary-wall capture and structural qualification remain unresolved |
| `SRC-STANDARD-AIR` | 1.225 kg/m³ nominal sea-level standard-atmosphere density | Engineering reference value | A2 baseline aerodynamic screening | Exact temperature, pressure, altitude, humidity and wind remain scenario inputs; final values require site conditions |

## Source-use rule

Manufacturer claims are recorded with their conditions and are not automatically
treated as safe operating limits. Secondary reports can identify questions or
candidate values, but influential final-model inputs require exact-model data or
explicit uncertainty ranges.
