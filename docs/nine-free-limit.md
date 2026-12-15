# Can moving the lower pair recover the projected 32 m capacity?

**Moving the boxes still leaves the tall drawing over half a litre short with equal shares.** Even allowing different sizes and independent positions, the optimistic ceiling is 6.476 L. The smallest [32 m catalogue estimate](nine-stock-scope.md) is 7.036 L. A design covering all three drawings must cover the tall one.

[Calculation](../scripts/nine_free_limit.py) · [Saved results](../project/nine-free-limit.json) · [Independent checks](../scripts/test_nine_free_limit.py)

## Capacity ceilings

Each column gives the combined litres for one pair, rounded upward to 0.001 L. The first three rows allow a different pair for each drawing. The final row requires one placement to work on all three.

| Drawing | Mirrored across the midplane | Independent boxes, equal shares | Independent boxes, any split |
| --- | ---: | ---: | ---: |
| Short | 7.771 | 7.771 | 10.950 |
| Middle | 7.418 | 7.418 | 9.915 |
| Tall | 6.476 | 6.476 | 8.890 |
| Shared | 6.476 | 6.476 | 8.890 |

With unequal shares, the tall drawing still rules out the two higher projections of 8.990 and 10.291 L. The smallest remains unresolved. The equal-share result leaves the 2.563 L ideal cylinder comparison open. These are limits for the [archived inventory comparison](nine-inventory-runs.md). The tall drawing contributed the shortest observed active span. Two tall returns stopped early, and no fresh motion runs enter this bound.

## Why the ceiling holds

Drop the [earlier mass-centre constraint](nine-lower-limit.md). Keep one axis-aligned box in each half of the [same lower field](nine-lower-map.md). Its faces can lie anywhere between grid planes. Use only cells crossed internally by original body triangles at either mesh resolution in the 734 sampled poses. Ignore unresolved interiors, tube ends, harness and gear. This gives the boxes extra space.

Every whole cell contained in a clear box must avoid those crossings. If any axis contains no full cell interval, the box spans less than two cells there. The other axes each span at most 24, giving at most 1,152 cell volumes. Otherwise the full cells form a rectangular block. For every vertical and depth interval, enumerate maximal clear lateral runs. Each contains all shorter candidate runs in that location. Extend all six faces by one cell, clipped to the half-field. This covers the possible fractional edges, even when the extension would itself intersect a surface.

For mirrored boxes, reflect the right mask laterally and require the block to be clear in both masks. For independent boxes, take the two ceilings separately. Equal shares permit at most twice the smaller ceiling. Arbitrary shares permit at most their sum. On the tall drawing, the side ceilings are 1,320 and 2,304 cell volumes. Reflection still allows the same upper bound of 1,320 on the smaller side.

No ceiling establishes usable space. The result leaves rotation, other regions, different packing densities and installations with more than two boxes open. Moving the contents would also change the balance and motion comparison. Physical fit remains unknown.

Run `python -B -m scripts.nine_free_limit --output tmp/free-limit-repeat.json` with a new path and `python -B -m unittest scripts.test_nine_free_limit`.
