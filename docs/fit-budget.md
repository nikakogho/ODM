# What does broader height coverage cost?

**Prefer a complete project at or below $2,000.** A higher total needs a specific benefit. Treat about $3,000 as a last resort for planning. Both figures count the $416.29 already spent, leaving $1,583.71 before reaching the preference and $2,583.71 before reaching the stretch figure. No spending is authorized.

The [current preference](../project/budget-preferences.json) changes how we compare the December 14 examples. Their recorded prices and the [spending ledger](../project/budget.json) remain unchanged. The bigger question is whether the project can cover a broad range of wearers with one adjustable base. The [motion model](mass-trip.md) does not answer it.

[Change the rope price on the dashboard](http://127.0.0.1:8765/#budget) · [All 18 comparisons](../project/fit-budget.json) · [Height exclusions](harness-height.md) · [Price inputs](joint-cost.md)

## Same equipment, different size coverage

We retained the December 14 price snapshot for a pair of robot joints, one pack, two limiter allowances and one stock purchase covering the 50 m simulated line inventory. We replaced the single harness entry with the size combinations that excluded the fewest survey heights at each count. Each additional harness shares the rest of the equipment. Prices include every size purchased. Only one harness would be worn. Some size weights are missing.

The following table uses regular rope pricing. The first two cost columns exclude brakes. The last adds the [holding-only example](stop-cost.md). The project columns include $416.29 already paid once. All costs are partial USD amounts.

| Family and sizes | Heights outside | New | With paid | With paid and holding pair |
| --- | ---: | ---: | ---: | ---: |
| EXPERT M/L | 1,395 | $1,516.27 | $1,932.56 | $2,232.28 |
| EXPERT M/L and XL | 403 | $1,836.26 | $2,252.55 | $2,552.27 |
| EXPERT S, M/L and XL | 11 | $2,156.25 | $2,572.54 | $2,872.26 |
| AVAO 1 | 1,346 | $1,776.23 | $2,192.52 | $2,492.24 |
| AVAO 0 and 2 | 403 | $2,356.18 | $2,772.47 | $3,072.19 |
| AVAO 0, 1 and 2 | 403 | $2,936.13 | $3,352.42 | $3,652.14 |

The 5,428 records come from a military sample filtered to wearer masses of 60–120 kg. Matching height cannot confirm waist or thigh dimensions, adjustment during donning or fit under load. Even the three-size EXPERT chart excludes 11 heights.

## What the extra money buys

At regular prices, counting the holding pair and prior spending, the first EXPERT size brings the subtotal to $2,232.28. It leaves $767.72 before the stretch figure. A second size costs another $319.99 and reduces height exclusions by 992, leaving $447.73 for missing costs. A third costs another $319.99 and removes 392 more exclusions, leaving only $127.74. None of these subtotals includes a verified solution for all the missing functions.

Keep the second size as a comparison while looking for a cheaper adjustable design. The third size is hard to justify before we know the cost of the other functions. The [dashboard](http://127.0.0.1:8765/#budget) compares all three rope prices.

## Would reusing the Flipsky parts solve this?

**Changing the drive price alone cannot close the gap for the two-size examples with the holding pair.** Remove the $358.34 actuator pair from the calculation and examine how much the other items cost. With two EXPERT sizes and the sale rope price, those other items alone total $2,138.94 including past spending. At regular pricing they reach $2,193.93. With three EXPERT sizes even the sale case exceeds the comparison by $159.21 before new drive parts or brakes.

This subtraction identifies the cost of the remaining items. It does not assume the owned parts provide a complete drive, assign missing prices a zero value or credit any saving. There is no verified total. The static holding price does not cover demonstrated stopping, and the other incomplete items include protection, cooling, interfaces, site and review. The figures above compare the preferred total. Exceeding it does not automatically rule out a design.

**Next decision.** Check whether another documented adjustable full-body reference materially improves the height and cost tradeoff before spending more simulation time on individual settings. Preserve the separate goal of a design from scratch. No purchase or change in recorded spending.

## Reproduce

The calculation joins existing height counts and prices. It makes no new availability or compatibility claim.

```sh
python -B -m scripts.fit_budget --output tmp/check-fit-budget.json
python -B -m unittest scripts.test_mass_trip
```
