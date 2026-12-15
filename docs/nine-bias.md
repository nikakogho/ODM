# A small error changed the simulated return

**The exact-position result is fragile.** The short 120 kg model finished with an exact reading. Subtracting 2 mm from its reported sole position triggered the simulation's low tension stop before the final pause. Adding 2 mm left its feet supporting about 87% of their initial load. Both time steps reproduced the difference.

[Dashboard](http://127.0.0.1:8765/#overview) | [Results](../project/nine-bias.json) | [Exact reading](nine-recovery.md)

## Same approach, different reading

We reran two cases from the start. At 22 seconds we added a signed error to the sole coordinate used by the [balance estimate](../scripts/nine_stance.py). We left the simulated body and its contact with the floor unchanged at that instant. The [audit](../scripts/nine_bias.py) checks the ascent, the 221 saved observations through 22 seconds, the contact events and the new target against a separate calculation.

| Virtual wearer | Reading error (mm) | Change in requested length (mm) | Lowest foot support in last second | At 24 seconds |
| --- | ---: | ---: | ---: | ---: |
| Tall 60 kg | -2 | +0.043 | 92.03% | 100.83% |
| Tall 60 kg | 0 | +0.000 | 91.64% | 99.99% |
| Tall 60 kg | +2 | +0.177 | 93.65% | 103.41% |
| Short 120 kg | -2 | +0.236 | Stopped | Stopped at 22.85175 s |
| Short 120 kg | 0 | +0.000 | 100.00% | 100.00% |
| Short 120 kg | +2 | -0.202 | 87.40% | 87.40% |

Percentages use the starting floor force for each case. The table uses the 0.25 ms step. Values over 100% mean the feet took more load than at the start. The stopped run has no final value. At both 0.5 and 0.25 ms its last recorded pull was below the model's lower bound of 0.434 N. The [return simulation](../scripts/floor_return.py) checks that bound at every step.

The tall 60 kg example used the original upper connection. The short 120 kg example used the near-wall connection and the earlier lift that avoided a previous loss of clearance. Both carried an assumed 30 kg. Body dimensions, timing, mass and layout differ across the two examples. Only comparisons within an example isolate the reading error. The earlier brief losses of contact remain.

## Why the sign matters

The [stationary search](../scripts/nine_bias_sweep.py) checked 57 offsets per observation from -12 to +16 mm, spaced 0.5 mm apart. It tried a flat sole and rotations up to four degrees about either edge. Both angular grids (0.01 and 0.005 degrees) and the two time steps gave the same classifications. These are sampled ranges for the estimated stance.

| Model and upper connection | Flat sole (mm) | Rear pivot (mm) |
| --- | ---: | ---: |
| Tall 60 kg, original | -4 to -1 | -0.5 to +14 |
| Tall 60 kg, near wall | -3 to +0.5 | +1 to +16 (search edge) |
| Short 120 kg, original | -3.5 to +0.5 | +1 to +6 |
| Short 120 kg, near wall with earlier lift | -2.5 to +1.5 | +2 to +8.5 |

Below each listed range only solutions without wall pressure appeared. Above it, where tested, the search found no solution. A sign-change search can miss roots. In both moving examples the negative and positive errors select different resting poses. A stationary solution exists even for the reading that stopped the moving simulation.

## Decision

Keep the exact reading as a comparison only. We have no measured sensor accuracy, acceptable error range or validated adjustment across the wearer range. Revisit the return with a different observation method once a layout clears the [arm checks](nine-branch.md). First, test whether keeping each wrist target fixed while moving the elbow can clear the blocked positions. A geometric alternative alone cannot establish a usable movement or human safety.

## Reproduce

Use the [earlier floor study](nine-floor.md) for the baseline folder. Choose fresh paths for the remaining outputs.

```powershell
$env:PYTHONPATH="tmp/pose-study"
python -B -m scripts.nine_bias_sweep --output tmp/sweep-repeat.json
python -B -m scripts.nine_bias_cases --folder tmp/bias-repeat
python -B -m scripts.nine_bias --baseline tmp/floor-repeat --folder tmp/bias-repeat --scan tmp/sweep-repeat.json --output tmp/combined-repeat.json
python -B -m unittest scripts.test_nine_bias
```
