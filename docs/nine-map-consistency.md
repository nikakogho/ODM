# Why did a finer grid leave less space?

**The test for cells that might lie inside the body explains the drop from 0.942 L to 0.559 L.** The same 730 pose samples and three body drawings went into both maps. Every fine cell with a surface or equipment hit lies in an earlier cell with a hit. Grouping the 9,150 fine hits by their parent reproduces all 1,232 earlier hits exactly.

[Results](../project/nine-map-consistency.json) | [Earlier grid](nine-map-transfer.md) | [Fine grid](nine-map-adjust.md) | [Calculation](../scripts/nine_map_consistency.py)

## What the two checks see

The [cell test](../scripts/nine_sweep_map.js) first records intersections with drawn surfaces or equipment. A cell entirely inside a body part could miss its surface. The extra check therefore excludes a whole cell if it falls inside the rectangular bounds of a body part along all three axes. That rectangle can also cover empty space around a curved limb.

Each earlier cell splits into eight smaller cells. A smaller cell can fit inside the limb's rectangular bounds even though its parent projects outside. This makes the extra check sensitive to grid spacing.

| Shared field | Earlier grid | Fine grid |
| --- | ---: | ---: |
| Cell edge | 26.97 mm | 13.49 mm |
| Cells left after both checks | 153 of 1,536 | 994 of 12,288 |
| Largest rectangular block of whole cells | 48 cells | 228 cells |
| Volume of that block | 0.942 L | 0.559 L |

The 153 earlier openings would give 1,224 smaller cells. Subdivision recovered 59 cells in previously excluded regions and excluded 289 cells across 70 previously open regions. All 289 came from possible containment. This leaves 994 cells.

The unique earlier maximum originally covered 384 smaller cells. It lost 42 spread among 12 parent cells. A rectangular block cannot contain any of these holes, so the new maximum shifted to a different location. As a diagnostic we restored the 289 newly excluded cells and kept every other fine-grid decision. The earlier maximum returned at exactly the same position and volume.

## What follows

Use the 0.559 L result only for the fine whole-cell screen. Neither volume measures installed capacity. If a future choice depends on the disputed cells, check actual body interiors there. The [separate 3.768 L upper bound](nine-map-bound.md) for a single axis-aligned box in this field still holds on original body triangles alone, without the extra containment check. It covers fractional positions and dimensions.

## Reproduce

The audit reads published masks and needs no motion replay. Use a fresh output path.

```shell
python -B -m scripts.nine_map_consistency --output tmp/nine-map-consistency-repeat.json
python -B -m unittest scripts.test_nine_map_consistency
```
