# Does splitting the chest volume solve the space problem?

**Two boxes improve the whole-cell result but leave the 50 m question open.** The largest pair shared by all drawings covers 0.989 L under the conservative exclusions. Even ignoring everything except original body triangles gives only 3.223 L in whole grid cells. The bound for boxes between grid lines is too loose to rule out the 4.239 L ideal volume.

[Results and example pairs](../project/nine-map-split.json) | [Calculation](../scripts/nine_map_split.py) | [Independent checks](../scripts/test_nine_map_split.py) | [Single box comparison](nine-map-adjust.md)

## Combined litres on the same 730 samples

The two rectangular boxes may differ in size and touch at their boundaries. Their interiors cannot overlap. Both stay aligned with the chest grid. No gap, wall thickness or connections take space in this comparison.

| Drawing | Exclusions | One whole block | Best whole-cell pair | Upper bound allowing partial cells | 10 m label estimates within pair total |
| --- | --- | ---: | ---: | ---: | ---: |
| Shared across three | Conservative | 0.559 | 0.989 | 7.535 | 0 of 3 |
| Short only | Conservative | 0.648 | 1.114 | 7.535 | 0 of 3 |
| Shared across three | Original body surfaces only | 2.266 | 3.223 | 7.535 | 3 of 3 |
| Short only | Original body surfaces only | 2.266 | 3.223 | 7.535 | 3 of 3 |

The conservative mask includes added body caps, the primary harness, equipment and possible whole-cell containment. It can exclude space that is actually empty. The body-only mask deliberately ignores all four checks and can count unusable space. Both combine mesh resolutions.

The [10 m comparison](nine-stock-trade.md) gives 0.437 L for ideal cylinders and 1.534, 1.200 and 1.756 L from the three catalogue ratios. The ideal figure is below every pair total. The estimates fall between the conservative and generous results. Summed volume alone says nothing about whether the contents could be divided that way. At 50 m, all three label estimates exceed even the upper bound. The amount actually required and the space for supports and packaging are unknown.

## One pair for each maximum

These are half-open cell indices in the [32 by 24 by 16 field](nine-map-bound.md), listed as lower corner to excluded upper corner. They identify virtual cells only.

| Drawing and exclusions | First block | Second block | Total cells |
| --- | --- | --- | ---: |
| Shared, conservative | (14,4,0) to (18,23,3) | (14,2,3) to (19,9,8) | 403 |
| Short, conservative | (12,4,0) to (19,21,2) | (15,4,2) to (19,10,11) | 454 |
| Shared or short, body only | (11,0,0) to (16,13,6) | (16,0,0) to (22,22,7) | 1,314 |

## How the comparison works

Any pair of disjoint axis-aligned interiors has a separating plane along one of the three axes. At every grid cut the solver takes the largest clear block on each side. For every transverse rectangle it scans uninterrupted runs along the cut axis, clipping each run at the cut. The largest sum over the cuts gives the exact whole-cell maximum. A cut on the field boundary allows an empty side.

A second calculation allows fractional dimensions and positions. Round each box outward to grid lines. All cells except the outer layers of this enclosure must be clear. The calculation grants every outer layer in full, including layers that might actually be obstructed. If the real separating plane falls between two grid lines, clip both enclosures to their respective sides. The sum of clipped volumes varies linearly between the two lines. Choosing the better endpoint cannot reduce the total. This makes integer cuts sufficient for the upper bound.

A box spanning only two grid layers in one direction has no mandatory interior cell. Two such slabs across the widest part of the field account for the full 3,072-cell allowance of 7.535 L, even if every cell is marked. **This ceiling cannot establish usable space.** Rotated shapes, movement between samples, wearer adjustment and physical fit remain outside the result.

```powershell
python -B -m scripts.nine_map_split --output tmp/split-repeat.json
python -B -m unittest scripts.test_nine_map_split
```
