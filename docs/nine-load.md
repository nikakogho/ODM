# Can a heavier rig still balance?

**The answer changes for the short 60 kg drawing.** With either higher estimate of brake weight and the original battery allowance, the floor would have to push up behind the heel. With the [lighter battery estimate](nine-pack.md) the required point is back inside the foot, by as little as 2.25 mm. These are coordinates on a synthetic foot. We have no measured accuracy for that outline.

[Dashboard](http://127.0.0.1:8765/#overview) | [Original battery results](../project/nine-load.json) | [Lighter battery results](../project/nine-pack.json) | [Starting with line tension](nine-stance.md)

## Which comparison changed the result?

Each row combines three wearer masses (60, 90, 120 kg) with three shapes (short, middle, tall). The table shows the smallest distance ahead of the heel, always on the short 60 kg drawing. Each completed drawing passed 201 separate balance checks. A negative value stops the test at the first pose.

| Battery estimate | Brake pair | Equipment only | Smallest margin | Completed drawings |
| ---: | ---: | ---: | ---: | ---: |
| 2.50 kg | 7.00 kg | 30.00 kg | +3.91 mm | 9 of 9 |
| 2.50 kg | 8.46 kg | 31.46 kg | -0.60 mm | 8 of 9 |
| 2.50 kg | 8.56 kg | 31.56 kg | -0.91 mm | 8 of 9 |
| 1.45 kg | 7.00 kg | 28.95 kg | +7.04 mm | 9 of 9 |
| 1.45 kg | 8.46 kg | 30.41 kg | +2.56 mm | 9 of 9 |
| 1.45 kg | 8.56 kg | 30.51 kg | +2.25 mm | 9 of 9 |

The [brake estimates](nine-weights.md) and battery weight are provisional. We changed the mass and first moment at the existing box centres. We retained the frame, the 2.11 kg harness allowance, the controller and cooling allowance and the unassigned mass. This explains the difference from a budget calculation that uses a reference harness and spends the remaining weight allowance.

## What did we verify?

The [original nine controls](nine-spans.md) reproduced all 201 poses each. For both sets we solved from zero to full vertical line support in increments of half a percentage point. The model allows the feet to translate with no horizontal floor force. At full support the less loaded wall row must carry at least 10% of the combined wall reaction. A separate check evaluated the two body segments, joint, wall loads and both sole surfaces for all 10,452 accepted states. The two missing starts are retained explicitly.

This calculation tests static balance. It does not connect those poses in time, measure a real foot, demonstrate harness adjustment or validate the priced drive. The [earlier moving returns](nine-expand.md) used different equipment assumptions. The starting algorithm also has its own [line tension and floor contact check](nine-stance.md).

## Reproduce

With the existing simulation dependencies, choose unused output paths. The second command reads the committed original comparison.

```shell
python -B -m scripts.nine_load --output tmp/load-repeat.json
python -B -m scripts.nine_pack --output tmp/pack-repeat.json
python -B -m unittest scripts.test_nine_load scripts.test_nine_load_check scripts.test_nine_pack
```
