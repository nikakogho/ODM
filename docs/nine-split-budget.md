# What could two storage enclosures cost in money and mass?

**At 32 m the only catalogue ratio below the two-box ceiling comes with an empty pair almost as heavy as the line removed.** The [32 m replay](nine-range-motion.md) removed 1.476 kg from the 50 m control. Two empty BUCKET 30 examples total 1.470 kg. If that entire mass were additional, the model would keep just 6 g of its previous weight reduction. The outcome of the lighter replay cannot be carried over to this comparison.

[All 12 cases](../project/nine-split-budget.json) | [Calculation](../scripts/nine_split_budget.py) | [Catalogue labels](nine-packspace.md) | [Ten archived trips](nine-stock-scope.md)

## Hold the comparison together

The [7.535 L ceiling](nine-map-split.md) applies to two boxes together in the sampled chest region. We scale combined stored inventory by each catalogue ratio **once**. For a separate cost and mass sensitivity we count **two** complete empty examples from that same listing. Neither the shape of either item nor its quoted capacity is assumed to fit the drawing. The 32 m case omits unknown extra reserve. Two stopped returns still lack full records.

| Reference at 32 m | Projected litres | Empty pair kg | Gear if fully added, kg | Pair USD | Additional USD | Including paid USD |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| BUCKET 15 | 8.990 | 0.930 | 29.9655 | 129.90 | 2,133.95 | 2,550.24 |
| BUCKET 30 | 7.036 | 1.470 | 30.5055 | 169.90 | 2,173.95 | 2,590.24 |
| CMC #2 | 10.291 | Unknown | Unknown | 248.00 | 2,252.05 | 2,668.34 |

The cheaper example misses the ceiling by 1.455 L. The CMC sources disagree on empty mass. The 10 m and 20 m comparisons remain below that ceiling under all three ratios and have the same whole-stock bill as 32 m. At 50 m every ratio exceeds the ceiling and the original stock purchase adds $65. Actual storage volume remains unknown.

## Where double counting matters

**Mass.** The [equipment ledger](nine-ledger.md) already includes 2.11 kg for the harness, 0.80 kg of rollers and about 3.49 kg of revised structure. The 32 m case keeps 2.624 kg of line on board. No separate enclosure mass is identified. The roughly 0.20 kg unassigned in the earlier 30 kg comparison cannot be treated as storage credit in the newer motion model. The table keeps every prior allowance fixed. Any proven overlap with a replacement enclosure would reduce its net addition, while mounts could increase it. Even equal totals can have [different centres and motion](nine-lower-match.md).

**Cost.** We start from the [single-storage comparisons](nine-stock-budget.md) and add one more matching item. The $416.29 prior spend and one whole line purchase remain counted once. The BUCKET 30 row leaves $409.76 for all omissions at the approximate $3,000 stretch. Adding the $349.98 two-size harness price comparison brings it to $2,523.93 additional and $2,940.22 including paid. Only $59.78 remains. The alternative drive price raises that subtotal to $3,091.88. These prices exclude diagnostics, and the two-size comparison cannot establish the cost of a custom adjustable harness.

Keep the split layout open only as a virtual comparison. Its installed mass, position and net cost are unresolved. The budget still lacks structure, cooling, protection, integration, recovery, fabrication, review, delivery and tax. No complete estimate meets the preferred $2,000.

Run `python -B -m scripts.nine_split_budget --output tmp/split-budget-repeat.json` with a new output path and `python -B -m unittest scripts.test_nine_split_budget`.
