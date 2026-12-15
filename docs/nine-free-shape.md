# Would a nonrectangular volume change the result?

**Yes for the 10 m comparison. Test the shape against motion before simulating a load.** A common mirrored region has 1.410 L per side on the conservative grid, up from 0.618 L in the largest fixed mirrored box. The three original catalogue estimates need 0.648–0.948 L per side. Even the smallest catalogue estimate at 32 m needs 3.518 L per side.

The 741 poses omit the [later hand crossing](nine-band-replay.md). A different shape could still overlap there. The next useful check is to include that pose and the remaining recorded motion in the occupancy calculation. A corridor one cell wide is enough for this count. Its capacity for actual contents, the space lost to enclosure walls and the resulting mass distribution are unknown.

[Results and per-side margins](../project/nine-free-shape.json) · [Calculation](../scripts/nine_free_shape.py) · [Independent checks](../scripts/test_nine_free_shape.py)

## Is the free space connected?

Each entry is **largest connected region / all free cells**, in cells per side. Adjacent cells must share a face. The mirrored column counts cells available on the left and at the matching reflected position on the right. Shared rows require the same cells on all three drawings.

| Drawing and exclusions | Left | Right | Mirrored per side |
| --- | ---: | ---: | ---: |
| Short, conservative | 2,362 / 2,362 | 3,432 / 3,432 | 2,257 / 2,257 |
| Middle, conservative | 1,653 / 1,653 | 3,179 / 3,179 | 1,570 / 1,570 |
| Tall, conservative | 621 / 621 | 2,527 / 2,527 | 611 / 611 |
| Shared, conservative | 585 / 585 | 2,355 / 2,355 | 575 / 575 |
| Shared, surfaces only | 2,768 / 2,946 | 3,585 / 3,807 | 2,456 / 2,607 |

With independently shaped sides, the shared conservative regions hold 1.435 and 5.777 drawing litres. Equal inventory makes the left side limiting. Dropping mirror symmetry recovers only 25 mL on that side. By contrast, ignoring uncertain body interiors increases the shared mirrored result to 6.024 L per side. That optimistic estimate can include cells inside the body. Only the shared surface mask was archived for all 741 poses.

The [field](nine-band-pair.md) combines 739 recorded frames and two synthetic poses across both mesh resolutions. Cells measure 13.4863 mm per edge. We split the 48 × 24 × 24 grid at the midplane and count whole cells without any constraint on the centre of mass. The [rectangular controls](nine-band-adjust.md) occupy 252 cells per side when fixed and 306 when the height varies by drawing. The latter comparison subsequently failed the hand check.

## Estimated demand per side

Values in litres use the [covered intervals](nine-stock-scope.md) with equal stock and symmetric active spans. Earlier stopped trips leave some intervals unbounded. The [two conflicting labels](nine-small-catalogue.md) for ACS-0009-1 are separate assumptions for one article.

| Total inventory | Ideal cylinder | BUCKET 15 | BUCKET 30 | CMC #2 | ACS 5 L | ACS 9 L |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 m | 0.236 | 0.828 | 0.648 | 0.948 | 0.828 | 1.491 |
| 32 m | 1.282 | 4.495 | 3.518 | 5.146 | 4.495 | 8.091 |
| 50 m | 2.137 | 7.495 | 5.866 | 8.580 | 7.495 | 13.491 |

The conservative mirrored region has 575 cells per side. The 10 m CMC estimate needs at least 387, leaving 188 whole cells before overhead. The disputed 9 L ratio needs 608. Surface exclusions alone would admit all three original estimates at 32 m and only BUCKET 30 at 50 m. This dependence on the interior check prevents ruling those inventories out physically.

This screen uses archived masks. It establishes neither an installed volume nor a wearable layout. No pose or loaded simulation was run. To reproduce with a fresh path, run `python -B -m scripts.nine_free_shape --output tmp/free-shape-repeat.json` and `python -B -m unittest scripts.test_nine_free_shape`.
