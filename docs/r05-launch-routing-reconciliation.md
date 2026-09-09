# R05/R14 routing reconciliation — integration prerequisite

Status: executable analytical screen and proposed topology only; not a completed R05
joined runtime or an R14 launch-to-motion simulation.

## The two existing tracks do not have the same open drivetrain

The A1 input declares 0.00018 kg m² of rotating capstan/output clutch half at
30 mm radius during launch, while the E04 disconnected supported model retains
0.06 kg m² output-equivalent inertia. Fully connected E04 inertia is 0.33 kg m².
These are provisional values, not interchangeable descriptions of one rotor.

For a no-slip cable at speed v, equivalent translating mass is J/r² and
rotor kinetic energy is J(v/r)²/2. The A1 toy force law supplies 78.75 J
(350 N peak, linearly decreasing over 0.45 m). With its 0.45 kg projectile:

| Payout inertia kg m² | Equivalent mass kg | Rotor energy at 10 m/s J | Ideal speed from 78.75 J m/s |
|---|---:|---:|---:|
| 0.00018 | 0.200 | 10.0 | 15.566 |
| 0.06 | 66.667 | 3333.3 | 1.532 |
| 0.33 | 366.667 | 18333.3 | 0.655 |

These ideal speed upper bounds exclude moving rope, recoil, drag, gravity and
losses. They are not arrival predictions. The exact actual retained inertia
must follow the clutch placement; importing the E04 open state into A1 would
fundamentally change launch behaviour. Changing inertia when changing phases
without transferring angular momentum/energy is prohibited.

## Proposed topology to investigate, not a selected manufactured assembly

Keep a low-inertia traction rotor permanently on the cable path, with the
positive deployment disconnect between that rotor and the reduction train.
Keep low-tension storage distinct from the loaded traction rotor. During
launch, only the physical output clutch half/traction rotor and any unavoidable
tail mechanism rotate. During load transfer, synchronization and engagement
must occur explicitly before a holding-path proof permits supported motion.

The upstream service/holding brake alone cannot hold a load when this output
disconnect or the gearbox fails. The existing E04 brake response therefore
cannot be advertised as this topology's output-disconnect protection.
Investigate a separate load-side holding path or change the architecture;
include its rotating inertia, release drag, application work and mass. A
guardrail that simply rejects a fault is an exposed failure, not protection.

The flaked store needs a real tail-traction/takeup path for retrieval. Forty
newtons of assumed tail tension must have a reaction and power destination.
Do not silently remove wraps, rethread the rope or reset stored length between
flight and retrieval. Automatic storage orderly enough for repeated deployment
is not established by a single initially flaked line.

## Required next executable checks

1. Machine-readable topology owns each physical inertia exactly once, with
   ratio-referred inertia used only for the connected reduction.
2. Lower-bound launch energy/speed screen with independent analytical tests,
   followed by actual flight/payout simulation for viable candidates.
3. Tail transport/power and finite inventory across payout, stop and retrieval.
4. Explicit synchronization/engagement, no rotor-speed or energy reset.
5. Output-disconnect, gearbox-break, brake failure and power-loss load paths.
6. Keep incompatible candidates visible; do not select cost or mass from an
   unspecified custom part. Geometry, ratings and costs remain R31/R32 inputs.

## Computer-side screen checkpoint

`r05_routing.py` now traces explicit physical rotors through switched gear
links, referring each inertia once. It rejects duplicate identities, missing
endpoints, cycles/parallel paths and invalid inputs. Direction-reversing ratios
retain the correct squared inertia and absolute ideal brake capacity. This is
a kinematic/energy bound, not switching or clutch dynamics.

The campaign preserves **135 launch screens and 27 holding-path screens**.
Tail force, guide drag and released brake drag consume actual work in the
screen. For example, an unchanged 40 N tail load over 8 m costs 320 J before
projectile/rotor energy: it cannot be reconciled with the 78.75 J A1 toy input.
Tail-force changeover therefore needs its own mechanism/state, not a new
constant selected independently in each track.

**26 focused tests pass**, exact declared test-ID coverage, unchanged source,
zero failures/errors/skips. This includes 1,000 seeded independent physical-
versus-referred energy comparisons and the existing reel/drive component tests.
Evidence: `simulation/results/r05-routing-v1/` and `r05-routing-tests-v1/`.
The tests do not complete the six joined-dynamics obligations above.

```powershell
.venv-reports/Scripts/python.exe simulation/scripts/run_r05_routing.py --output simulation/results/my-routing-screen
```

## Market-source caution, checked 9 September 2026

The Kendrion KS 10106A00-0001 example is a **holding** brake with emergency-stop
limits, not evidence of unlimited service braking: the page specifies 3.3 Nm
static torque, 70 J maximum energy per emergency stop and 35 kJ total work.
It is not substituted for the separate E04 service-brake reference.
[Manufacturer product data](https://www.kendrion.com/en/productfinder/group/product/brakes/ks-10106a00-0001).

Nominal torque, maximum rotational speed, permitted dynamic energy and repeated
service duty are different constraints. None alone proves application suitability.
