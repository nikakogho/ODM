# Can smaller catalogue records settle the storage question?

**No. Two manufacturer records for the same article reverse the volume result.** A smaller empty pair also weighs much less than either of the earlier mass examples. Treat both capacity and incremental mass as unresolved. The [thigh-band collision](nine-offset-guard.md) independently rules out the original placement.

[Source details checked 15 December 2026](../project/nine-small-catalogue-inputs.json) | [Calculated comparison](../project/nine-small-catalogue.json) | [Script](../scripts/nine_small_catalogue.py)

## A single article with two published volumes

The [SKYLOTEC product page](https://www.skylotec.com/int_en/ROPE-BAG/ACS-0009-1) lists ACS-0009-1 at 9 L, 0.14 kg and 15 m of 11 mm line. The indexed [manufacturer catalogue, PDF page 28](https://www.skylotec.com/media/content/images/PDF/SKYLOTEC%20Product%20Selection%20-%20Recreation.pdf#page=28) lists the same code and 15 m with 5 L, 0.31 lb and dimensions of 170 × 200 mm. The catalogue row alone leaves line diameter unclear. Its comparison borrows 11 mm from the web listing conditionally. We cannot tell whether the difference reflects a revision, measurement convention or error.

The [earlier 10 m exercise](nine-offset-space.md) has two equal sides. For each estimate we multiply the stored length per side over the available solver ticks by the stated litres per metre. The 32 m column combines both sides. The [two stopped returns](nine-stock-scope.md) still lack full coverage.

| Published label | Per side at 10 m | Left from 950 mL | Left from 1,059.65 mL | Combined at 32 m |
| --- | ---: | ---: | ---: | ---: |
| 5 L per 15 m | 828.35 mL | 121.65 mL | 231.30 mL | 8.990 L |
| 9 L per 15 m | 1,491.03 mL | −541.03 mL | −431.38 mL | 16.182 L |

The first ratio duplicates the earlier BUCKET 15 comparison. The second exceeds both rear volumes. Both exceed the [7.535 L chest ceiling](nine-map-split.md) at 32 m. These ratios compare labels across scales. Neither describes observed packing in a 950 mL enclosure.

## Empty mass and price

Two listed items weigh 0.28 kg together. The [earlier 0.93 and 1.47 kg pairs](nine-split-budget.md) therefore cannot establish a minimum. The [EU page](https://www.skylotec.com/eu_en/ROPE-BAG/P-ACS-0009) gives €18.40 net and €21.90 gross each, or €36.80 and €43.80 per pair. No US dollar quote was established for this article. No amount is credited to the current USD budget.

The indexed [PMI catalogue, PDF page 48](https://pmirope.com/wp-content/uploads/PMI_225_web.pdf#page=48) gives a still smaller 75 g personal bag at 180 cubic inches (2.950 L). It specifies 12 m for 10 mm rope and leaves the 11 mm cell blank. The [PMI category](https://pmirope.com/product-category/logistics-and-support-gear/rope-bags/) starts at $19.50 for the personal bag, with no confirmed price for the specific variant. We exclude this record from both the 11 mm comparison and the project subtotal.

No reviewed example documents 11 mm packing at the simulated volume with a matching installed enclosure mass and price. Keep those fields open. Neither comparison establishes an operating range or physical fit.

Run `python -B -m scripts.nine_small_catalogue --output tmp/small-catalogue-repeat.json` with a new path and `python -B -m unittest scripts.test_nine_small_catalogue`.
