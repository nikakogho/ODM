# Can a battery priced at the simulated capacity fit the 10 m budget?

**Both 9 Ah examples push the two-size comparison past $3,000.** Removing the $304.99 battery leaves $2,595.23 including past spending. The most available for a replacement and all remaining work is $404.77. Neither example fits the existing rectangular power box on the published dimensions.

[Source records](../project/nine-trim-cost-inputs.json) | [Subtotals and masses](../project/nine-trim-cost.json) | [Calculation](../scripts/nine_trim_cost.py)

## Change one price

We checked Bicycle Motor Works on 15 December 2026. Its two 52 V P45B examples match the [electrical model](../project/nine-power.json) in cell arrangement and capacity, 14 series groups of two cells and 9 Ah. This tests the cost of matching those labels only. The 5 Ah estimate already in the [paired storage comparison](nine-split-budget.md) is replaced once.

| Supply price basis | Price | Change | Additional costs | Including $416.29 paid | Left to $3,000 |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Juice Box V, 5 Ah](nine-pack.md) | $304.99 | — | $2,483.93 | $2,900.22 | $99.78 |
| [Wedge, 9 Ah](https://www.bicyclemotorworks.com/product-page/wedge-52v-9ah-molicel-p45b-ebike-battery) | $442.99 | +$138 | $2,621.93 | $3,038.22 | −$38.22 |
| [Pocket Rocket X, 9 Ah](https://www.bicyclemotorworks.com/product-page/pocket-rocket-x-52v-9ah-molicel-p45b-e-bike-battery), starting price | $454.99 | +$150 | $2,633.93 | $3,050.22 | −$50.22 |

The totals keep the lower $358.34 drive pair price. The [alternative $510 price](nine-thermal.md) puts the 9 Ah cases at $3,189.88 and $3,201.88 respectively. The [overlap review](nine-scope-cost.md) found no verified duplicate charge to offset the increase.

## Which assumptions carry over?

- **Inventory and enclosures.** The [10 m return](nine-region-motion.md) carries 0.82 kg of line and the 0.93 kg empty-pair estimate. It uses the larger 881-cell region on each side. The [725-cell comparison](nine-trim-mass.md) retains both masses. Shrinking the drawing earns no discount on the $129.90 pair. The 10 m inventory already pays the lower $209.95 whole-stock price. The previous $65 saving is already in the table.
- **Harness.** Both reference sizes cost $349.98 together, with one worn at a time. The [height comparison](technic-budget.md) leaves 403 of 5,428 heights outside the chart. The actual adjustable design remains unpriced.
- **Mass and shape.** The 28.1615 kg estimate uses the earlier 3.2 lb pack allowance. Substituting only the published pack masses gives about 29.43–29.89 kg for the Wedge family or 28.98 kg for the Pocket Rocket X. Their nominal rectangular volumes are 2.67 and 1.64 times the [drawing allowance](../project/nine-boxes.json). These figures are approximate, and no motion result transfers to those masses or shapes.
- **Power.** Both listings describe 60 A continuous battery management. The model uses a 90 A discharge parameter. A model limit alone does not show actual current demand. Neither price establishes the model's pack resistance or [reverse acceptance](nine-drive-gap.md). The priced 9:1 drives still differ from the 16:1 simulation.

Keep the 10 m result as a virtual comparison. The evidence leaves the full project cost open, including the custom harness, installed storage, cooling, integration, structure, protection, recovery, fabrication, verification, tax and delivery. The shortfall alone cannot establish a market minimum.

Run `python -B -m scripts.nine_trim_cost --output tmp/trim-cost-repeat.json` with a new path and `python -B -m unittest scripts.test_nine_trim_cost`.
