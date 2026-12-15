# Does carrying less change the storage decision?

**Keep 50 m as the reference and resolve the chest geometry first.** Even at 10 m total, the three catalogue estimates span 1.200–1.756 L. The largest conservative rectangular space in the [chest grid](../project/nine-sweep-map.json) is 0.942 L. The 10 m ideal cylinder occupies only 0.437 L, so actual packing could change the result. Ignoring unresolved body interiors increases the largest rectangle to 2.590 L, enough by volume for all three estimates at 10 m alone. No length or location has been established for a physical system.

[Calculation](../scripts/nine_stock_trade.py) | [Exact results](../project/nine-stock-trade.json) | [Catalogue evidence](nine-packspace.md) | [Stock and prices](nine-line-cost.md)

## One comparison on the same four half-metre trips

Each row changes only the assumed total inventory across both sides. For each recorded instant, subtract both active spans. Use the largest remainder across the 60 and 120 kg short models at both time steps. The ideal column gives its [nominal cylinder volume](nine-volume.md). The next three figures apply the BUCKET 15, BUCKET 30 and CMC #2 capacity ratios separately. These ratios describe catalogue labels. Actual packing, enclosure size and usable space remain unknown.

| Carried m | Priced m | Line kg | Ideal L | Three estimates L | Counts at 4.239 / 11.64 / 15 L | Counts at 0.942 / 2.590 L | Listed new / incl. paid USD |
| ---: | ---: | ---: | ---: | --- | --- | --- | ---: |
| 10 | 45.72 | 0.820 | 0.437 | 1.534 / 1.200 / 1.756 | 3 / 3 / 3 | 0 / 3 | 2,004.05 / 2,420.34 |
| 20 | 45.72 | 1.640 | 1.388 | 4.867 / 3.809 / 5.572 | 1 / 3 / 3 | 0 / 0 | 2,004.05 / 2,420.34 |
| 40 | 45.72 | 3.280 | 3.288 | 11.534 / 9.026 / 13.203 | 0 / 2 / 3 | 0 / 0 | 2,004.05 / 2,420.34 |
| 45.72 | 45.72 | 3.749 | 3.832 | 13.440 / 10.519 / 15.386 | 0 / 1 / 2 | 0 / 0 | 2,004.05 / 2,420.34 |
| 50 | 60.96 | 4.100 | 4.239 | 14.867 / 11.635 / 17.019 | 0 / 1 / 2 | 0 / 0 | 2,069.05 / 2,485.34 |

Counts show how many of the three estimates are at or below each limit. The 50 m ideal and both grid volumes use full precision. Comparing litres alone ignores shape. The grid covers one sampled region, and the second grid comparison deliberately drops a collision check. The four motion records retain their original 30.51 kg equipment assumption. Line mass here is bookkeeping only. A [separate standing comparison](nine-stock.md) lost one passing drawing at 40 m.

## What changes the budget?

Every shorter row pays $209.95 for one whole stock length instead of $274.95, with no credit for unused inventory. Even the largest mass difference of 3.28 kg saves just $65 at these regular prices. Including $416.29 already paid, the lower subtotal exceeds the preferred $2,000 by $420.34 and leaves $579.66 to the approximate $3,000 stretch. Storage, custom harness, frame, integration, cooling, protection, recovery, fabrication, review, tax and delivery remain open.

Switching only the [drive price](nine-thermal.md) from $358.34 to $510 adds $151.66. The shorter rows become $2,155.71 additional and $2,572 including prior spending. The reference becomes $2,220.71 and $2,637 respectively. Neither price resolves the [difference between simulated and priced power systems](nine-drive-gap.md). Further stock price work can wait.

Reproduce with `python -B -m scripts.nine_stock_trade --output tmp/stock-trade-repeat.json` using a new path. Verify with `python -B -m unittest scripts.test_nine_stock_trade`.
