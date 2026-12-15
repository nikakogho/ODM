# Can shorter inventory pay for the missing work?

**The $65 saving leaves the budget decision unchanged.** The lower bill still exceeds the preferred $2,000 by $420.34. Even with the line charge removed entirely as an arithmetic check, the other listed costs and prior spending reach $2,210.39. No complete estimate supports the approximate $3,000 stretch.

[Calculated scenarios](../project/nine-stock-budget.json) | [Calculation](../scripts/nine_stock_budget.py) | [Budget preference](../project/budget-preferences.json)

## Which omissions use up the remaining room?

The [two bills](nine-line-cost.md) buy 45.72 m and 60.96 m of stock respectively. Each pays the whole price regardless of how much the virtual wearer carries. All rows retain the $358.34 drive pair, the same supply, service and limiter prices and $416.29 paid once. The table uses the December 13–15 historical USD comparisons. Each row starts from the base again.

| Prices added to the base | Lower bill, new | Lower bill, incl. paid | Left to $3,000 | Original bill, incl. paid | Left to $3,000 |
| --- | ---: | ---: | ---: | ---: | ---: |
| None | $2,004.05 | $2,420.34 | $579.66 | $2,485.34 | $514.66 |
| One AVAO alone | $2,584.00 | $3,000.29 | −$0.29 | $3,065.29 | −$65.29 |
| One TECHNIC size and storage | $2,243.99 | $2,660.28 | $339.72 | $2,725.28 | $274.72 |
| Two TECHNIC sizes and storage | $2,418.98 | $2,835.27 | $164.73 | $2,900.27 | $99.73 |
| Two TECHNIC sizes, storage and diagnostic | $2,573.98 | $2,990.27 | $9.73 | $3,055.27 | −$55.27 |
| Three TECHNIC sizes and storage | $2,593.97 | $3,010.26 | −$10.26 | $3,075.26 | −$75.26 |

The [AVAO reference](fit-budget.md) costs $579.95 and excludes 1,346 of 5,428 survey heights with its best single size. At $174.99 per [TECHNIC reference](technic-budget.md), one, two and three sizes exclude 1,395, 403 and 11 respectively. The second size buys 992 fewer height exclusions. The third removes 392 more. These are stock alternatives to a custom adjustable harness, with one worn at a time. Height alone cannot establish fit. The actual harness price remains unknown.

Storage uses the lowest of [three catalogue examples](nine-packspace.md), $64.95 once. This is a price sensitivity for one item regardless of location, with no claim that it supplies the installed storage. The [optional $155 diagnostic](cost-options.md) prices one reading. It does not cover the archived measurement plan. Omitting either price leaves that expense unresolved.

In the $9.73 case the next storage price of $84.95 pushes the subtotal $10.27 over. Separately, switching just the [drive pair price](nine-thermal.md) to $510 costs $151.66 more. Even without the diagnostic, two sizes and the lowest storage price then leave $13.07. Neither increase demonstrates an installed benefit.

The harness is the largest **illustrated** omission here. The records give no comparable lower bound on the custom design or a complete price for structure, cooling, integration, protection, recovery, fabrication, verification, delivery and tax. Keep the project total open. A matched price for the adjustable harness and its integration would change the decision more than another comparison of unused stock.

Reproduce with `python -B -m scripts.nine_stock_budget --output tmp/stock-budget-repeat.json` using a fresh output path and `python -B -m unittest scripts.test_nine_stock_budget`.
