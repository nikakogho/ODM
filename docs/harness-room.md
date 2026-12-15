# What is left for the custom harness?

**The smaller priced service brake example leaves $514.66 for the harness and every other missing cost** at regular rope pricing against the approximate $3,000 stretch figure. The priced items already exceed the preferred $2,000 by $485.34. The gear could exceed the simulated mass allowance before adding the harness.

[Try the comparison](http://127.0.0.1:8765/#budget) · [All results](../project/harness-room.json) · [Calculation](../scripts/harness_room.py)

[Two lower listings](brake-options.md) reduce this subtotal but exceed the upper weight allowance at manufacturer masses.

## Where the money goes

The regular example counts $416.29 already spent on Flipsky parts, $358.34 for two replacement drives, $304.99 for a battery, $258 for the limiter pair, $274.95 for line and $872.77 for the smaller service brake pair. Listed new costs are **$2,069.05**, bringing the partial project to **$2,485.34**. Past spending stays in the total even if none of those parts are used.

The [three TECHNIC sizes](technic-budget.md) cost $524.97 combined. Removing that stock from the [earlier $3,010.31 comparison](stop-room.md) recovers the same subtotal. We checked all 27 combinations of harness family, size count and rope price against an independent sum of the retained items. A custom harness has no price or verified fit yet.

| Brake pair and rope price | New items | Including past spending | Over $2,000 | Left to $3,000 |
| --- | ---: | ---: | ---: | ---: |
| 12N · sale | $2,014.06 | $2,430.35 | $430.35 | $569.65 |
| 12N · regular | $2,069.05 | $2,485.34 | $485.34 | $514.66 |
| 12N · two shorter lengths | $2,214.00 | $2,630.29 | $630.29 | $369.71 |
| 14N · sale | $2,446.12 | $2,862.41 | $862.41 | $137.59 |
| 14N · regular | $2,501.11 | $2,917.40 | $917.40 | $82.60 |
| 14N · two shorter lengths | $2,646.06 | $3,062.35 | $1,062.35 | $62.35 over |

These are historical comparisons using the [14 December drive and rope inputs](../project/joint-inputs.json) and the [15 December brake records](../project/stop-room-inputs.json). No fresh quote or stock check is implied. The 14N price adds $432.06 for a larger catalogue rating. No established improvement in the complete system justifies that increase. The [holding-only example](stop-cost.md) gives a regular-price subtotal of $1,912.29 but leaves stopping a moving load unresolved. The other service example, Stromag NFF 4, has no recorded price. Its subtotal remains unknown. The dashboard includes all four pairs across three rope prices.

## What the wearer would carry

The simulated equipment allowance is 30 kg, separate from the 60–120 kg wearer. We removed one worn 1.725 kg M/L reference harness. The current allocation then has 14.95934 kg above and 4.90 kg below the waist before brakes. It includes a 2.5 kg pack allowance and all 50 m of simulated line, regardless of stock length purchased. The commercial weight figures may cover different components. The installed weights remain unknown.

| Pair and source | Partial gear | Room above | Room below | Overall room |
| --- | ---: | ---: | ---: | ---: |
| 12N catalogue | 26.86 kg | 1.03 kg | 2.11 kg | 3.14 kg |
| 12N [shipping only](nine-weights.md), archived | 31.86 kg | 3.97 kg over | 2.11 kg | 1.86 kg over |
| 14N catalogue | 30.26 kg | 2.37 kg over | 2.11 kg | 0.26 kg over |
| 14N [shipping only](nine-weights.md), archived | 33.86 kg | 5.97 kg over | 2.11 kg | 3.86 kg over |
| NFF 4 | 40.66 kg | 12.77 kg over | 2.11 kg | 10.66 kg over |
| ATO holding only | 23.46 kg | 4.43 kg | 2.11 kg | 6.54 kg |

Both brake examples in each pair are allocated above the waist. The 22.99 / 7.01 kg body split is a simulation assumption. A design that moves weight between segments would require fresh motion checks. No mass distribution is established for the custom harness.

## What to investigate first

The $872.77 pair is the largest priced item. Even subtracting the entire $358.34 drive purchase would leave **$2,127** in the regular 12N example. That subtraction is an upper bound on potential savings. There is no evidence that the owned drives are interchangeable.

Before brakes, regular pricing leaves $387.43 to the preferred figure and 8.03 kg above the waist. A brake pair would share that room with all other omissions. Compare documented moving duty, price and mass together before considering a different architecture. The harness, control and mechanical interfaces, cooling, site provision, independent protection, recovery, review, delivery and taxes are unresolved. There is no purchasing or human-use recommendation.

## Reproduce

```sh
python -B -m scripts.harness_room --output tmp/check-harness-room.json
python -B -m unittest scripts.test_harness_room scripts.test_stop_room scripts.test_technic_budget
```
