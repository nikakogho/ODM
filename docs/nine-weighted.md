# The short 60 kg model climbed but could not finish the return

**Changing the weight made little difference.** Both versions rose about half a metre. At 22 seconds the simulated feet were sliding with almost no weight on them. The return calculation needs steady contact to work out how to transfer the remaining weight to the feet. It stopped at that check in every run.

[Compare on the dashboard](http://127.0.0.1:8765/#overview) | [Results](../project/nine-weighted.json) | [Foot drawing](nine-foot.md) | [Starting posture](nine-stance.md)

## What did we measure?

| Gear | Step | Maximum rise | Floor reaction at 22 seconds | End of return |
| ---: | ---: | ---: | ---: | --- |
| 30.00 kg | 0.50 ms | 506.585 mm | 0.1546 N | Stopped |
| 30.00 kg | 0.25 ms | 506.585 mm | 0.1543 N | Stopped |
| 30.51 kg | 0.50 ms | 506.482 mm | 0.1965 N | Stopped |
| 30.51 kg | 0.25 ms | 506.482 mm | 0.1969 N | Stopped |

The feet started with about 803 and 808 N respectively. The 22-second reading is an instant during a simulated return. The final load and total time without contact remain unknown in these stopped runs. A separate diagnostic can keep the request fixed beyond 22 seconds and measure whether sliding ends.

For each row we also repeated the calculation with access to the exact foot position. Both methods require stationary contact before using the position. Both stopped at that shared check. This does not establish whether an estimator would otherwise succeed. It also leaves the [earlier completed tall 60 kg, middle 90 kg and short 120 kg returns](nine-expand.md) intact. Weight alone did not predict the result.

## What changed in the moving solver?

The short body, revised frame, harness allowance and original virtual drive stayed fixed. We used the original 7 kg brake pair and 2.50 kg battery allowance as the control. The second version used the [8.56 kg pair estimate](nine-weights.md) and [nominal 1.45 kg battery](nine-pack.md). We adjusted the centre of mass and rotational inertia using the signed mass differences at the box centres. This assumes point masses for those differences. Internal mass distributions are unknown.

[Checks on each moving scene](../scripts/nine_weighted_cases.py) verified the mass, centres and inertias of both segments and the total mass seen by the drive. Lower mass stayed at 43.503 kg including the lower portion of the wearer. Upper pitch inertia changed from 2.8352 to 2.8526 kg m². We recalculated the reference length for each mass distribution. The return replay reproduced 481 ascent samples and the 12-second energy totals before the failed reading. The command-line progress counter on a failed reading reports the last completed ascent at 12 seconds. The saved report records the actual stop at 22 seconds.

We kept the simulated 16:1 drive and 9 Ah electrical model. Only the carried mass assumptions changed. The [priced equipment](nine-power.md), real footwear, adjustment and physical performance remain unverified.

## Reproduce

Use the existing simulation environment with a new folder and output path.

```shell
python -B -m scripts.nine_weighted_cases --folder tmp/weighted-repeat
python -B -m scripts.nine_weighted --folder tmp/weighted-repeat --output tmp/weighted-repeat.json
python -B -m unittest scripts.test_nine_motion_mass scripts.test_nine_weighted
```
