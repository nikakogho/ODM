# Faster braking avoided touchdown in one virtual return

**The feet came within 1.25 mm of the floor.** In the [original interruption](floor-line.md), they touched down and the drive kept feeding out line until the simulated pull reached zero. In the faster case the model remained above the floor for the full three seconds. This leaves recovery after touchdown unanswered.

[Dashboard](http://127.0.0.1:8765/#overview) · [Paired results](../project/floor-ramp.json) · [Replay](../scripts/floor_ramp_cases.py) · [Checks](../scripts/floor_ramp.py)

## What changed

We restarted the same 120 kg middle drawing with 30 kg of assumed equipment at 20 seconds, during a near pause. We halved the time scale of the simulated braking request. Both requests start immediately and use the same curve, updated every 5 ms with the same 32 Nm ceiling per side. Only the faster request reached that ceiling, at 115 ms. The electrical supply remained available. The response is hypothetical and has no assigned hardware.

| First 138 ms from interruption | Original | Faster |
| --- | ---: | ---: |
| Starting clearance | 10.05 mm | 10.05 mm |
| First step with floor reaction | 126.75 ms | None |
| Payout speed when the original first reached the floor | 142 mm/s | 54 mm/s |
| Clearance at 138 ms | Under 0.001 mm | 2.10 mm |
| Pull per line at 138 ms | 0 N | 881 N |
| Highest pull per line in this interval | 743 N | 881 N |

**The higher peak pull is a tradeoff.** The original run stopped at 138 ms. The faster one continued and eventually peaked at 898 N per line. Its drive remained stationary from 184.5 ms onward while the body kept moving. The closest approach occurred at 770.25 ms. The largest drop of the centre of mass was 8.77 mm. Its displacement differs from the foot clearance change because the body rotates.

## What the checks establish

The 553 samples from the original match the earlier trace exactly. Both cases use the original line integrator, the same saved mechanical and electrical state and a 0.25 ms time step. All columns agree until the first change in commanded braking at 5 ms. The incoming body measurements match at that instant. The comparison uses actual shaft travel, accounts for brake work on both sides and excludes the terminal observation from work and impulse sums.

| Over each available record | Original | Faster |
| --- | ---: | ---: |
| Duration | 0.138 s | 3 s |
| Largest absolute body and line energy error | 0.01933 J | 0.00220 J |
| Within 0.003 J throughout | No | Yes |
| Drive energy error below 0.0000001 J | Yes | Yes |

The original failed its energy check after floor contact. The faster case met the numerical checks on one grid. Its small clearance has no allowance for geometry uncertainty, brake delay, size differences or model error. Neither case establishes real stopping performance. The result gives no landing force or basis for choosing equipment.

**Next decision.** At 21 seconds the [active return](../project/second-reading.json) has only 5.13 mm of clearance and is moving down. Test the same two responses there. If the faster case makes contact, check whether it keeps tension and how long the calculation remains valid. Check step sensitivity before relying on small predicted clearances.

## Reproduce

Use the [near-floor restart](floor-line.md#reproduce) or regenerate it in a fresh directory. Run from the project root. Local histories remain outside Git.

```sh
python -B -m scripts.floor_restart --folder tmp/check-ramp-state
python -B -m scripts.floor_ramp_cases --state tmp/check-ramp-state/state.json --folder tmp/check-ramp
python -B -m scripts.floor_ramp --folder tmp/check-ramp --output tmp/check-ramp/result.json
python -B -m unittest scripts.test_floor_ramp scripts.test_floor_line scripts.test_floor_interrupt
```
