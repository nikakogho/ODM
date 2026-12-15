# Could a cheaper service pair recover the $2,000 budget?

**No, across the 18 current price comparisons.** The $872.77 service pair is the largest retained charge. Keeping the $663.33 drive and supply estimate, even the lowest other subtotal leaves only $147.54 for both service units and every remaining cost. With two harness sizes the other charges alone already exceed the preference by at least $27.45.

[Full comparison](../project/nine-retained.json) | [Calculation](../scripts/nine_retained.py) | [Drive and power scope](nine-package-room.md) | [Budget preference](../project/budget-preferences.json)

## Preserve every function in the comparison

Each row takes the least expensive case for that size count, including the $209.95 whole stock price, two storage examples at $129.90 together, the $258 limiter pair, every reference harness purchase and $416.29 already spent. Each ceiling must also cover all omissions. The last two columns keep the drive and power prices fixed. The combined column allows those prices to change together with service.

| Reference sizes | Available at $2,000 for service, drives and supply together | Available at $2,000 for service | Available at $3,000 for service |
| ---: | ---: | ---: | ---: |
| 1 | $810.87 | $147.54 | $1,147.54 |
| 2 | $635.88 | −$27.45 | $972.55 |
| 3 | $460.89 | −$202.44 | $797.56 |

The other stock and storage prices reduce each ceiling by up to $183.10. A negative balance means the other listed costs have already consumed the budget. The three [height references](technic-budget.md) exclude 1,395, 403 and 11 survey heights respectively. A custom adjustable harness remains unpriced. Assigning surplus inventory to the site leaves the same purchases and adds an unknown site cost.

## What the lower prices actually buy

The [BFK458-12N set](https://www.becker-antriebstechnik.org/bfk458-12n.html) displayed €405.79 per unit on 15 December 2026. Using the [archived exchange rate](../project/joint-inputs.json) of 1.0754 USD per euro and rounding once per pair gives $872.77. On the same seller's [three-part price records](../project/nine-weights-inputs.json), the comparable sums are $862.04 and $872.79 per pair. Treat them as alternative subtotals. The best apparent discount is $10.73 before any difference in configuration, assembly or delivery. A [marketplace listing](https://www.ebay.com/itm/316061811722) names the model but does not confirm the same set contents.

The [BFK457 Basic](https://www.becker-antriebstechnik.org/bfk457-12-basic-spring-applied-brake.html) and [Compact](https://www.becker-antriebstechnik.org/bfk457-12-compact-spring-applied-brake.html) listings showed €245.52 and €278.07 each, or $528.06 and $598.07 per pair. Both showed zero stock and unselected variants. The Basic text also names a different size. The [manufacturer comparisons](brake-options.md) share a 32 Nm operating rating at 100 rpm. That point alone leaves response, duty, mass and installed equivalence unresolved. We exclude holding-only prices and the [lower model ceilings](small-stop.md) that missed the earlier simulation criterion.

At the $528.06 price the least expensive case would still cost **$1,964.23 additional and $2,380.52 including paid**. It saves $344.71 on paper. No demonstrated equivalent supports booking that saving. At the original price the corresponding figures are $2,308.94 additional and $2,725.23 including paid, leaving $274.77 to the approximate stretch.

## Decision

Stop searching for a service discount alone. Even combining the $528.06 illustration with the [cheapest archived geared pair](geared-screen.md) at $134.49 leaves only $148.32 in the one-size case for power, controls and every omission. Two sizes already exceed $2,000 by $26.67 before the supply. No integrated function earns a second credit. The service pair, limiter pair, drives, power and controls all remain in scope.

The relevant comparison is a complete price for those functions with matching response evidence, carried mass and occupied space. Other unresolved costs include structure, integration, cooling, protection, recovery, fabrication, testing, review, tax and delivery. A complete project total remains unknown.

Run `python -B -m scripts.nine_retained --output tmp/retained-repeat.json` with a fresh path and `python -B -m unittest scripts.test_nine_retained`.
