# Why did the lighter tall model finish?

**The projected foot moved about 0.298 mm toward the wall, enough to change the result.** The lighter model kept a small positive wall force through the final second at both time steps. It still lost floor contact twice after first touchdown. The largest return force changed sharply with the simulation step.

[Independent audit](../project/nine-stock-return.json) | [Paired motion](../project/nine-stock-motion.json) | [Mass and moment comparison](nine-stock-moments.md) | [Calculation](../scripts/nine_stock_return.py) | [Tests](../scripts/test_nine_stock_return.py)

## The endpoint decision

Each comparison uses the tall 120 kg model. At 22 seconds the solver estimates the sole position from a loaded pose, then projects the final stance at reduced pull. All four loaded estimates have positive wall force. The original stops concern the **projected final stance**. Its rear-pivot alternative loses wall contact in all four records.

| Inventory | Step | Simulated position relative to flat contact | Estimated position relative to flat contact | Flat wall force at simulated position | Minimum wall force at 23–24 s |
| --- | ---: | ---: | ---: | ---: | ---: |
| 50 m | 0.25 ms | −0.0741 mm | −0.0329 mm | 0 N | Stopped at 22 s |
| 50 m | 0.50 ms | −0.0774 mm | −0.0362 mm | 0 N | Stopped at 22 s |
| 10 m | 0.25 ms | +0.2235 mm | +0.2645 mm | 1.6761 N | 1.6761 N |
| 10 m | 0.50 ms | +0.2202 mm | +0.2613 mm | 1.6516 N | 1.6515 N |

The [sole coordinate](../scripts/sole_slip.py) tracks the rear edge projected onto a flat foot, even during a front pivot. We reconstructed the first wall contact at 7.456162970 m from the [original posture](../project/posture-path.json). Subtract the tip's forward offset from the joint from the wall coordinate, then add the rear sole offset. The shift in lower mass centre cancels because the tip and joint translate together. The next wall row starts 3.905 mm farther forward.

The [virtual contact law](../scripts/pitch_balance.py) assigns zero force before contact and 7.5 N per mm of compression in the active row. The estimated location is about 0.041 mm ahead of the simulated location in every case. This raises the lighter estimates to 1.9840 and 1.9594 N but leaves the classification unchanged. All four estimated flat support points remain inside the sole and pass the [friction and joint checks](../scripts/nine_stance.py). These records explain the switch in classification. They cannot isolate the effect of mass from the accompanying changes to centre, inertia and motion.

## What completion leaves unresolved

| Step | Original floor losses | Lighter floor losses | First 50 ms impulse, lighter | Peak over entire return, lighter |
| --- | ---: | ---: | ---: | ---: |
| 0.25 ms | 6.50 + 47.75 ms | 6.25 + 48.50 ms | 2.536 N·s | 3,143 N |
| 0.50 ms | 6.00 + 48.00 ms | 5.00 + 48.50 ms | 2.538 N·s | 1,901 N |

Both lighter jobs touched first on the front edge. Their first 50 ms peaks were 1,125 and 762 N. The larger peaks in the table occurred later. The first impulse window misses the second separation. The direction of change in total floor loss also differs by time step.

Neither lighter job recorded a [drive or traction stop](../scripts/floor_return.py). Their maximum phase current was 21.76 A and their maximum tracking error was about 0.1095 mm. The earlier jobs did not retain complete return statistics, so there is no paired full-return drive comparison. The [priced power system](nine-drive-gap.md) remains a separate question.

**Next comparison.** Keep the same light model and compare integrated floor force across the whole landing, including both separations and final recontact, at matched time windows and a finer step. The saved peak alone is too sensitive to the time step to interpret as a physical load.

## Recheck

The audit reads four existing local recordings and checks their hashes against the paired report. It launches no solver jobs. Use a fresh output path.

```powershell
python -B -m scripts.nine_stock_return --output tmp/stock-return-repeat.json
python -B -m unittest scripts.test_nine_stock_return
```
