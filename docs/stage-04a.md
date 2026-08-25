# Stage 4A — Parameterized 120 kg Sizing Screen

> **Superseded as a candidate architecture by Stage 4B.** The variable-radius
> drum remains a useful comparison and failure detector, but its synthetic
> passing values are not the design carried forward. See
> [Stage 4B](stage-04b.md).

## Gate status

**All 11 development checks pass. Hardware prediction and user approval remain
open. Detailed Stage 4 dynamics have not started.**

## Why this stage exists

Every mass, dimension, component property, limit, and requirement is now loaded
from data. Exact measurements can replace provisional values later without
changing the equations or program.

The [exact-input template](../simulation/data/exact-input-template.json) includes
the motors, ESC, selectable battery/gearbox/drum/cable, body, harness, launcher,
attachment device, wall interface, and environment. Unknown values remain
`null` rather than receiving invisible defaults.

## Requirement used for the current screen

The maximum person mass is `120 kg`. A provisional `15 kg` carried-system
allowance makes the evaluated moving mass `135 kg`.

Three deliberately separate load cases are present:

| Case | Active lines | Acceleration | Speed | Provisional transient multiplier |
| --- | ---: | ---: | ---: | ---: |
| Normal ascent | 2 | 0.5 m/s2 | 0.5 m/s | 1.25 |
| Single-line hold | 1 | 0 | 0 | 1.0 |
| Single-line transient | 1 | 1.0 m/s2 | 0.2 m/s | 1.5 |

These values are requirements to question and revise. The multiplier is a
simulation load-case input, not a certified human-suspension safety factor.

## Provisional passing parameter set

The initial 20:1/12S candidate failed the single-line transient at a full drum:
it needed about `125 A` motor current and `142 N m` gearbox output torque against
provisional 100 A and 120 N m limits. That failure is the intended behavior of
the screen.

For continued model development, a synthetic 30:1, 18S candidate with a
provisional 160 N m gearbox envelope was substituted. It passes the currently
declared algebraic checks:

| Input | Provisional value |
| --- | ---: |
| Gear ratio | 30:1 |
| Gearbox worst-case motoring efficiency | 80% |
| Battery | synthetic 18S, 59.4–75.6 V OCV |
| Drum core / flange radius | 25 / 65 mm |
| Usable drum width | 120 mm |
| Cable | synthetic 4 mm, 2500 N working-load input |

In the most demanding single-line transient, force is `2188.35 N`. At the full
drum, the candidate requires `142.24 N m` gearbox output torque, `5.93 N m`
motor torque, and `83.82 A` motor current. At the empty drum, speed—not torque—is
the larger concern. This empty/full split is evaluated for every load case.

Approximate discrete-layer cable capacity is `76.34 m` per drum versus the
provisional `25 m` requirement.

## What “adapts” means

Automated tests confirm that changing only input data changes the result:

- changing gear ratio trades motor current against motor speed;
- changing person/system mass updates every line force and can turn a pass into
  a failure;
- changing drum radii changes both required torque and speed;
- changing cable diameter changes discrete-layer spool capacity;
- unresolved exact values remain visible and prevent hardware-predictive status.

All 44 automated tests across the project pass.

## What the pass does not mean

This algebraic screen does not establish a viable product, a certified cable or
gearbox, allowable human loads, thermal endurance, fatigue, braking redundancy,
anchor capacity, attachment reliability, or harness safety. Exact products and
validated load cases must replace the provisional values before purchasing
decisions or hardware predictions.

## Result bundle

- [Generated report](../simulation/results/stage_04/candidate_baseline/report.md)
- [Machine summary](../simulation/results/stage_04/candidate_baseline/summary.json)
- [Load-case table](../simulation/results/stage_04/candidate_baseline/load_case_screen.csv)
- [Parameterized scenario](../simulation/scenarios/stage_04_parameterized_sizing.json)
