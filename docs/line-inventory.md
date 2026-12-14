# How much line did we count?

**The budget counted 40 m. The movement model tracks 50 m.** Counting all 50 m at the archived 82 g/m adds 0.82 kg to the partial inventory. Both examples with a stated torque rating then exceed 25 kg before the remaining parts. Keep 25 kg as a sensitivity case. Use 30 kg for the next mass check, with a revised split between body segments.

[Budget dashboard](http://127.0.0.1:8765/#budget) | [Saved comparison](../project/line-inventory.json) | [Original estimates](geared-screen.md) | [Archived mass and price](../project/system-inputs.json)

## What the model actually uses

Each line has 25 m available. At every saved time in the 24 straight runs at [both requested speeds](slower-climb.md), paid length plus stored length equals that amount on each side. Stored length is computed from available length and paid length. This checks bookkeeping only. The largest paid length was under 3 m per side in these short climbs. They do not establish a required inventory or how much should move with the wearer.

We kept the full inventory on the wearer for this comparison, as in the earlier [40 m estimate](basket-limits.md). The simulator takes combined gear mass as an input. Changing a cost calculation does not automatically change those dynamics. The example rope and drives have never been substituted into the simulation.

## Weight and cost under the longer inventory assumption

One priced 150 ft length is 45.72 m, leaving a 4.28 m shortfall against 50 m. The illustration below charges two whole stock lengths at the archived price of $209.95 each. It counts only 50 m in the mass column. Other stock sizes, availability and current prices remain unverified. We have made no purchases.

| Example | Partial kg at 40 m | Partial kg at 50 m | Room under 30 kg | Listed new USD, two stock lengths | Including $416.29 spent |
| --- | ---: | ---: | ---: | ---: | ---: |
| Robokits | 24.63 | 25.45 | 4.55 kg | $1,133.65 | $1,549.94 |
| Xrobo | 24.71 | 25.53 | 4.47 kg | $1,132.38 | $1,548.67 |
| Robodo | 23.91 | 24.73 | 5.27 kg | $1,148.28 | $1,564.57 |

The Robodo example leaves 271 g under 25 kg and lacks a clear torque category. All rows use one M/L harness and the earlier placeholders for power and electronics. They exclude unresolved costs including compatible power and controls, interfaces, site equipment, protection and review. Installed weights, additional cash required and complete totals remain unknown.

## Why the mass split also matters

Using the [earlier allocation](light-gear.md), the harness (2.11 kg), rollers (0.8 kg allowance) and 50 m of line (4.10 kg) total **7.01 kg on the lower segment**. That exceeds the lower share in the 25 kg B simulation by 0.82 kg and the one in the 30 kg simulation by 1.01 kg. Even the larger overall allowance needs a different distribution under this assumption. The [revised comparison](lower-ascent.md) keeps 30 kg total and shifts 1.01 kg down, leaving 22.99 kg above. Actual placement and load transfer remain unknown.

## Reproduce

Use the two trajectory folders from the speed comparison. The tests use the public reports only.

```sh
python -B -m scripts.line_inventory --original tmp/check-fixed-climb --folder tmp/check-slower --output tmp/check-inventory.json
python -B -m unittest scripts.test_line_inventory
```
