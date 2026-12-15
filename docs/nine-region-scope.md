# How much storage does the 22-second snapshot miss?

**The four controls store about 82 g more line at their peak than at 22 seconds.** That changes the position of mass already counted in the 27.23 kg of equipment. The two sides together hold 820 g of line throughout the model.

The [short](../project/nine-short-stock.json) and [tall](../project/nine-stock-motion.json) controls each finished the 24-second trip at both 0.25 and 0.50 ms steps. Both steps give the same numbers to the precision shown. [The full table](../project/nine-region-scope.json) keeps each run separate.

| Drawing and wearer | Minimum stored | At 22 s | Maximum stored | Peak above 22 s |
| --- | ---: | ---: | ---: | ---: |
| Short, 60 kg | 294.44 g | 294.91 g | 376.92 g | 27.8% |
| Tall, 120 kg | 324.60 g | 325.50 g | 407.51 g | 25.2% |

## Where a volume check can mislead

The controls deploy equal lengths from the two sides. Each starts with an allowance of 5 m per side. Subtracting the deployed length gives the stored length. The smallest deployed length gives the largest storage demand. The [catalogue examples](../project/nine-packspace-inputs.json) describe 11 mm line. We scale their stated volumes linearly using 15 L per 45 m and 30 L per 115 m.

| Drawing | Catalogue basis | Minimum per side | At 22 s | Maximum per side |
| --- | --- | ---: | ---: | ---: |
| Short | BUCKET 15 | 598.46 mL | 599.40 mL | 766.09 mL |
| Tall | BUCKET 15 | 659.75 mL | 661.58 mL | 828.27 mL |
| Short | BUCKET 30 | 468.36 mL | 469.10 mL | 599.55 mL |
| Tall | BUCKET 30 | 516.32 mL | 517.76 mL | 648.21 mL |

For example, a hypothetical 700 mL of usable space per side would pass both 22-second checks using the BUCKET 15 ratio. Both controls would exceed it during the trip. Compare each side separately with the peak. Even a generous total cell count leaves open how much of an irregular region can be used. The catalogue ratios do not establish packing density in that shape.

## What a motion pass would establish

If the stored share stays fixed at 22 seconds, the replay tests one mass distribution. With 100 mm between the active-line point and the stored centroid, the peak allocation error alone shifts the lower segment's centre by 0.204 mm on the short drawing or 0.112 mm on the tall one. For a horizontal separation of that size the corresponding change in the upright gravity moment is about 0.080 N m. These sensitivities scale linearly with separation. They assume the same centroid at every fill level.

The [calculation](../scripts/nine_region_scope.py) uses the existing controls. It cannot bound a changed trajectory. A replay can also miss a changing centroid, changing inertia, unequal storage or the mass of an enclosure. Check the new run's own deployed range before applying these numbers to it. Actual packing, transfer during motion and physical fit remain open.

Run the [offline tests](../scripts/test_nine_region_scope.py) or regenerate the comparison at a fresh path.

```shell
python -B -m unittest scripts.test_nine_region_scope
python -B -m scripts.nine_region_scope --output tmp/region-scope-repeat.json
```
