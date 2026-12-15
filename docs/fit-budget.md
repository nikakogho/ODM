# What does broader height coverage cost?

**The least expensive two-size comparison is already $197.56 over the historical $2,000 figure, before braking.** This is a result for the archived examples only. The bigger question is whether the project can cover a broad range of wearers with one adjustable base. The [motion model](mass-trip.md) does not answer it.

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

## Would reusing the Flipsky parts solve this?

**Changing the drive price alone cannot close the gap for the two-size examples with the holding pair.** Remove the $358.34 actuator pair from the calculation and examine how much the other items cost. With two EXPERT sizes and the sale rope price, those other items alone total $2,138.94 including past spending. At regular pricing they reach $2,193.93. With three EXPERT sizes even the sale case exceeds the comparison by $159.21 before new drive parts or brakes.

This subtraction identifies the cost of the remaining items. It does not assume the owned parts provide a complete drive, assign missing prices a zero value or credit any saving. There is no verified total. The static holding price does not cover demonstrated stopping, and the other incomplete items include protection, cooling, interfaces, site and review. The historical figure is a comparison, not an approved budget.

**Next decision.** Check whether another documented adjustable full-body reference materially improves the height and cost tradeoff before spending more simulation time on individual settings. Preserve the separate goal of a design from scratch. No purchase or change in recorded spending.

## Reproduce

The calculation joins existing height counts and prices. It makes no new availability or compatibility claim.

```sh
python -B -m scripts.fit_budget --output tmp/check-fit-budget.json
python -B -m unittest scripts.test_mass_trip
```
