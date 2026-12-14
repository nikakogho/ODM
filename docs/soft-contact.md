# Softer contacts held when each row was adjusted separately

**All four virtual points stayed loaded for four seconds after a 2 mm shift in either direction.** This required a changed starting geometry in the comparison. The 60 kg model with 25 kg of gear came closest to the limit. Its weaker row carried 12.24% of the wall load against a 10% minimum.

[Dashboard](http://127.0.0.1:8765/#overview) | [Original displacements](start-shift.md) | [Results](../project/soft-contact.json) | [Source](../scripts/soft_contact.py)

## What changed

The original upper points lost contact immediately at 2 mm away for both 60 kg cases. Reducing stiffness alone would still leave a gap. In the new model we halved stiffness from 7.5 to 3.75 N/mm per point and doubled each row's initial compression. This matched the four original forces without changing the prepared body, line lengths, damping, load caps or initial contact heights. Each row moved along the initial wall normal, then stayed fixed relative to the body for every shift. We made this adjustment separately for each simulated start.

| Wearer | Gear | Extra lower / upper compression at balance | Minimum row share at 2 mm away | Lowest point force at 2 mm away | Largest compression across shifts |
| --- | --- | --- | --- | --- | --- |
| 60 kg | 30 kg | 4.06 / 1.77 mm | 20.15% | 5.79 N | 10.12 mm |
| 60 kg | 25 kg B | 4.05 / 1.43 mm | 12.24% | 3.20 N | 10.11 mm |
| 120 kg | 30 kg | 5.39 / 4.72 mm | 44.99% | 27.88 N | 12.78 mm |
| 120 kg | 25 kg B | 5.92 / 3.70 mm | 35.42% | 20.24 N | 13.84 mm |

At 60 kg with the [allocated 25 kg load](light-gear.md), a **2.2 mm** shift away would already fail the share check at the start. Subtracting 3.75 times 2.2 from each initial point force leaves about 2.45 N per upper point and 22.16 N per lower point. The upper share is 9.94%. This is an arithmetic check at the initial instant only.

## How we checked

- The [original four-second test](start-shift.md) supplies the controls. For the softer model, we checked zero and both 2 mm shifts at 1 and 0.5 ms steps, giving 24 runs. Each started from an already settled state. The 25 kg A allocation was excluded.
- All 24 runs completed the original hold and settling checks. The two step sizes agreed to within 0.00013 N on minimum point force and 0.0004 percentage points on minimum share. Peak utilization stayed below 39%. The wall power discrepancy stayed below 1e-9 W.
- These results describe four separately calibrated virtual starts. They do not establish a universal setting, a procedure to reach balance or the performance of a physical harness. No climb, turn or landing is included. The [shared adjustment comparison](shared-depth.md) tests a single shape across the four starts.

## Reproduce

Use the inputs from [the earlier comparison](start-shift.md#reproduce) and fresh output paths. The tests read public summaries and include a separate pitched-body calculation with nonzero damping.

```sh
python -B -m scripts.soft_contact --reference tmp/check-wide --allocated tmp/check-allocated --output tmp/check-soft-contact.json
python -B -m unittest scripts.test_soft_contact scripts.test_start_shift
```
