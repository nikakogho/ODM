# Can one waist outline scale to every measured pair?

**Keep width and depth independent in the virtual drawing.** Even the best shared ellipse proportion misses at least one record by **38.9 mm** on a full axis. This is the smallest possible worst error on these 5,428 records when the outline can grow or shrink but its proportions stay fixed.

| Drawing rule | Depth ÷ width | Median error | Mean error | 95th percentile | Worst error |
| --- | ---: | ---: | ---: | ---: | ---: |
| Smallest worst error | 0.7765 | 11.0 mm | 11.6 mm | 24.2 mm | 38.9 mm |
| Smallest mean error | 0.7212 | 6.5 mm | 8.0 mm | 20.1 mm | 51.5 mm |
| Independent axes | Varies | 0 | 0 | 0 | 0 |

Each drawing gets both measurements from the same record. Error is the larger absolute difference in full width or full depth. Independent axes reproduce those inputs exactly by construction. Two dimensions leave the actual contour, asymmetry and fit unknown. This comparison concerns only similar ellipses with a fixed ratio. A one-control rule that changes proportions as it scales is a different hypothesis.

## Why a better scale cannot close the gap

Let measured breadth and depth be *w* and *d*, and the common depth-to-width ratio be *r*. Give each record its own best continuous width, *(w + d) / (1 + r)*. The predicted depth is *r* times that width. The two axis errors are equal and opposite. Increasing or decreasing the scale makes one of them worse.

Writing *q = r / (1 + r)* gives the error *|d − q(w + d)|*. For a proposed maximum error *e*, every record requires *q* between *(d − e)/(w + d)* and *(d + e)/(w + d)*. At the reported optimum all intervals intersect at one point. Two records impose opposite bounds there. Any smaller error separates their intervals, proving the lower bound. Minimizing mean error instead uses the weighted median of *d/(w + d)* with weight *w + d*.

## Evidence

The [protocol](../work/waist-shape-v1/protocol.json) was committed in `3c707b83` before calculation. The [paired waist measurements](body-envelope.md) use the same hash-checked ANSUR II files and 60–120 kg filter. The ratios were fitted and scored on the full sample. They describe this survey only. Percentiles use nearest rank. No individual records are stored.

[Aggregate results](../work/waist-shape-v1/summary.json) · [Calculation](../scripts/waist_shape.py). Run `python -B -m unittest scripts.test_waist_shape` offline for synthetic and aggregate checks. To recalculate from the pinned CSVs in memory, use `python -B -m scripts.waist_shape --output waist-shape-check.json` with a fresh destination.
