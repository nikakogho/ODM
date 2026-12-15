# Do the chest volume comparisons survive all ten records?

**At 32 m, one chest box is too small under all three catalogue assumptions. Two boxes remain unresolved.** Only the lowest estimate, 7.036 L, stays below the 7.535 L combined ceiling. That leaves at most 0.500 L for any additional reserve, enclosure and other overhead, even before accounting for how the contents divide between the boxes.

The [historical E03 comparison](e03-architecture.md) used a provisional 16 m of useful line per side plus additional stored length. We test 32 m as a deliberately incomplete comparison on today's archived trips. The additional length is unknown. The old duty, its equipment mass and its scope have no claim on the current design.

[Calculated margins](../project/nine-stock-scope.json) | [Calculation](../scripts/nine_stock_scope.py) | [Ten run records](nine-inventory-runs.md) | [Catalogue ratios](nine-packspace.md)

## Peak stored volume from the observations

All volumes are litres. The final column counts the catalogue estimates at or below each comparison volume, in order of the [2.163 L sampled box](../project/nine-box-witness.json), [3.768 L one-box upper bound](nine-map-bound.md) and [7.535 L two-box upper bound](nine-map-split.md). The upper bounds apply only to shared axis-aligned boxes inside this chest region. Neither ceiling has been demonstrated as usable space.

| Carried m | Ideal | BUCKET 15 | BUCKET 30 | CMC #2 | Counts at sampled / one / two |
| --- | ---: | ---: | ---: | ---: | ---: |
| 10 | 0.472 | 1.657 | 1.297 | 1.896 | 3 / 3 / 3 |
| 20 | 1.423 | 4.990 | 3.905 | 5.712 | 0 / 0 / 3 |
| 32 | 2.563 | 8.990 | 7.036 | 10.291 | 0 / 0 / 1 |
| 50 | 4.274 | 14.990 | 11.731 | 17.160 | 0 / 0 / 0 |

The 50 m ideal rises from [4.239 L on the short model](nine-stock-trade.md) to 4.274 L. At 10 m the largest catalogue estimate leaves just 0.267 L within the sampled box. The estimates scale nominal capacity labels. Actual packing, shape and clearance remain unverified.

## What the missing ticks could change

Both active spans stay on the model. Their smallest observed sum is 5.030064 m. Subtract this from each total to estimate peak stored inventory. The eight complete runs have a combined active lower bound of 5.032046 m at solver ticks. Including both stopped ascents through 12 seconds and all available readings lowers that bound to 5.029904 m. Using this last bound raises each table volume by less than 0.000062 L. Neither set of tick bounds changes any count.

The two tall 120 kg runs stopped at 22 seconds. A reading there leaves the intervening returns unbounded by this comparison. The table can rule out space on observed data alone. It cannot establish sufficiency over those missing intervals. No new motion was simulated and no physical inventory is implied. Retain the [whole-stock prices](nine-stock-budget.md) without any credit for unused inventory. A different carried mass requires a new motion comparison.

Reproduce with `python -B -m scripts.nine_stock_scope --output tmp/stock-scope-repeat.json` using a new path, then `python -B -m unittest scripts.test_nine_stock_scope`.
