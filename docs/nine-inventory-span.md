# Is 50 m driving the storage failure?

**Yes, for the four short-body trips.** The model always has at least 43.591 m in storage. Even its ideal cylinder occupies 4.143 L, already above the [3.768 L upper bound](nine-map-bound.md) for one shared axis-aligned chest box. The movement changes the amount in storage by only 1.010 m across those trips. Keep the original comparison and investigate the reserve assumption before discarding the chest region for shorter virtual duties.

[Calculation](../scripts/nine_inventory_span.py) | [Exact results](../project/nine-inventory-span.json) | [Original four traces](nine-line-cost.md) | [Catalogue ratios](nine-packspace.md)

The total active length across both sides ranges from 5.399 to 6.409 m across the 60 and 120 kg short models at two time steps. The extrema come from different runs. Subtracting each from 50 m gives 43.591–44.601 m stored. All active inventory, power and drives remain with the virtual wearer throughout. No equipment moves off the model.

## What if only the varying part were known?

The last three columns subtract just the variation from each comparison volume. The difference must cover **all** continuously stored inventory plus enclosure and other overhead. How much reserve is unavoidable remains unknown. No zero-reserve case is credited as feasible.

| Volume basis | Stored at 50 m, L | Change, L | Left from 0.942 L | Left from 3.768 L | Left from 4.239 L |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ideal cylinder | 4.143–4.239 | 0.096 | 0.846 | 3.672 | 4.143 |
| BUCKET 15 | 14.530–14.867 | 0.337 | 0.605 | 3.431 | 3.902 |
| BUCKET 30 | 11.372–11.635 | 0.264 | 0.678 | 3.504 | 3.975 |
| CMC #2 | 16.633–17.019 | 0.386 | 0.556 | 3.382 | 3.853 |

The [0.942 L block](nine-sweep-map.md) uses the earlier 122 samples. The upper bound uses 730 samples and gives no guarantee of a clear box at that volume. The [4.239 L reference](nine-volume.md) is the ideal peak of the original 50 m inventory. The three catalogue rows are separate sensitivities. Neither the volume arithmetic nor these samples establish packing or physical fit.

The [original full stock bill](nine-stock-trade.md) stays at $274.95 for line, $2,069.05 in listed additional costs and $2,485.34 including $416.29 paid. There is no refund for unused stock. Storage, harness, structure, integration, cooling, protection, recovery, review, fabrication, delivery and tax remain unpriced. Changing carried mass requires new motion and balance evidence. The short-body range cannot stand in for the tall model or a longer trip.

Run `python -B -m scripts.nine_inventory_span --output tmp/inventory-span-repeat.json` with a fresh output path and `python -B -m unittest scripts.test_nine_inventory_span`.
