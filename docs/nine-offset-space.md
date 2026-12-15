# How much room remains behind each hip?

**As little as 1.76 mL per side.** All three catalogue estimates for the virtual 10 m inventory fall below 950 mL in the available records. The largest estimate uses 99.815% of each drawing volume. Losing just 0.2% of either volume to packaging would erase that margin. Keep this pair as a clearance comparison. Installed storage capacity remains unknown.

[Calculation](../scripts/nine_offset_space.py) | [Exact margins](../project/nine-offset-space.json) | [Rear volumes](nine-lower-offset.md) | [Capacity sources](nine-packspace.md)

## One side at peak stored inventory

All values below are mL per side. Each side starts with half the total inventory and subtracts its own active span. The two margin columns use the largest estimate across the [earlier records and covered solver ticks](nine-stock-scope.md). Unrecorded portions of two stopped tall returns still lack a full bound.

| Basis | Lighter run and offset snapshots | Earlier covered ticks | Left in 950 mL | Left in 1,059.65 mL |
| --- | ---: | ---: | ---: | ---: |
| Ideal cylinder | 236.14 | 236.16 | 713.84 | 823.49 |
| BUCKET 15 | 828.27 | 828.35 | 121.65 | 231.30 |
| BUCKET 30 | 648.21 | 648.27 | 301.73 | 411.38 |
| CMC #2 | 948.15 | 948.24 | 1.76 | 111.41 |

The [lighter tall 120 kg trip](nine-stock-motion.md) gives 1.85 mL per side on the CMC ratio. The [offset snapshots](nine-offset-shift.md) redistribute the same stored mass, so they reproduce that figure. They supply no independent motion trace. This comparison excludes the subsequent frozen-offset replay.

## What the drawings establish

Each smaller box measures 117.04 × 208.07 × 39.01 drawing mm in width, height and depth. The earlier conservative pair totals 2.1193 L, adding 109.65 mL per side with a height of 215.78 drawing mm. Only the 1.90 L pair received the extended body check over 7,910 recorded frames. The larger pair retains the earlier 734-pose comparison.

The [archived catalogue records](../project/nine-packspace-inputs.json) describe nominal capacities of 15–30 L and associated line lengths. They provide no exterior heights or enclosure thickness. Applying the ratios to a much smaller volume cannot verify shape, closure or accessible capacity. The [two-enclosure price and mass comparisons](nine-split-budget.md) leave installed overhead and its cost open. No evidence here establishes usable range or physical fit.

Run `python -B -m scripts.nine_offset_space --output tmp/offset-space-repeat.json` with a new path and `python -B -m unittest scripts.test_nine_offset_space`.
