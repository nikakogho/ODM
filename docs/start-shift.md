# A small shift can unload the upper contacts

**Keep the four-point climb as a comparison from a balanced start.** At 60 kg, a 2 mm shift away from the virtual wall immediately unloaded both upper points under all three gear assumptions. At 120 kg, all three held. Reducing gear alone did not fix the lighter wearer's result.

[Dashboard](http://127.0.0.1:8765/#overview) | [Results](../project/start-shift.json) | [Simulation](../scripts/start_shift.py)

## What changed

We moved an already balanced virtual body toward or away from the wall and let it settle again. The lines started at the same paid lengths. Each case ran for four seconds or until the first failed state. Both integration steps agreed on every outcome. Of 54 distinct cases, 43 held at both steps.

| Wearer | Gear | Gear on lower segment | Upper compression before shift | 2 mm away | 4 mm away | 4 mm closer |
| --- | --- | --- | --- | --- | --- | --- |
| 60 kg | 30 kg | 6 kg | 1.77 mm | Lost | Lost | Low at 70 ms |
| 60 kg | 25 kg A | 5 kg | 1.51 mm | Lost | Lost | Low at 61.5 ms |
| 60 kg | 25 kg B | 6.19 kg | 1.43 mm | Lost | Lost | Low at 59.5 ms |
| 120 kg | 30 kg | 6 kg | 4.72 mm | Held | Held | Held |
| 120 kg | 25 kg A | 5 kg | 3.92 mm | Held | Lost | Held |
| 120 kg | 25 kg B | 6.19 kg | 3.70 mm | Held | Lost | Held |

All six starts held at zero, at 0.5 and 1 mm in either direction and at 2 mm closer. **Lost** means both upper points carried zero force from the first evaluation. Their initial compression was smaller than the displacement. **Low** means all points still carried force when the weaker row fell below 10% of total wall force. Times above use the first failing accepted state at the finer step. The coarser step differed by at most 0.5 ms.

The two failure modes matter. Checking only the instant after the shift would miss the loss of load share as the body moves back. Next, test whether softer virtual contacts at matched initial force can absorb the 2 mm shift and report the extra compression required. That comparison must retain the unshifted hold.

## Scope and checks

- Reconstruct the original [30 kg](wide-contact.md) and [25 kg](light-gear.md) starts. Check the input, preparation and trajectory hashes and match both segment states, the paid lengths and all four starting loads. A scales both gear allowances together. B assigns the harness, line and roller allowance to the lower segment.
- Translate both segments equally along the wall normal. Retain orientation, residual velocity, local contact points and the rest of the prepared state. The two points per row share the original row response equally. Each has 7.5 N/mm of stiffness. The reported depths belong to the two row centres.
- Check all four point forces and both row totals at every accepted state and each of the four Runge-Kutta stages. Require positive point force, at least 10% per row, no saturation and a ready final state. Record the first violation including stages. Stop at the first failing accepted state. Every failure here also appeared at an accepted state. Peak utilization was below 56% and the maximum wall power discrepancy was below 1e-9 W.
- Repeat with preparation steps of 1 and 0.5 ms. A complete run checks 20,001 or 40,001 evaluations including the endpoint. A separate 13 evaluations support the initialization audit. These are hold tests only. There is no ascent or descent.
- The [earlier two-point test](loaded-study.md) started from a different pose. This test leaves open how the body first reaches a balanced start. The samples do not define a continuous tolerance, a physical adjustment specification or a validated fit. Only two wearer masses and a smooth virtual wall were tested.

The [softer contact comparison](soft-contact.md) kept the original starting forces by doubling compression. A [single adjustment for both rows](shared-depth.md) then let us compare the same shape at different depths.

## Reproduce

Generate the archived inputs using the [lighter gear instructions](light-gear.md#reproduce) including the earlier four-point runs. Use a fresh output path. The tests read only public summaries.

```sh
python -B -m scripts.start_shift --reference tmp/check-wide --proportional tmp/check-light-gear --allocated tmp/check-allocated --output tmp/check-start-shift.json
python -B -m unittest scripts.test_start_shift desk.test_server
```
