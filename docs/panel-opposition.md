# When should the front and back targets stay fixed?

**Leave each pair alone unless all five paths on each panel agree about the direction.** This avoided increases in either upper-panel error across the samples below. In the difficult turn, it did so mostly by making no change. It remains a virtual reference that assumes access to the current pose.

## What changed?

The [earlier half change](panel-share.md) uses the average change in straight endpoint distance from standing for each of two diagonally opposite panels. It transfers one quarter of the difference between the front and back averages, with equal and opposite signs. Each of these [rules](../desk/panel-opposition.js) adds one restriction to the previous one.

1. Require opposite signs for the two averages.
2. Cap the transfer at the smaller magnitude of the two averages.
3. Require all ten individual changes to agree with their own panel's direction. Limit the transfer to the smallest individual magnitude as well. A stationary column holds that pair fixed.

The [paired replay](../project/panel-opposition.json) compares each rule against fixed standing targets. The checks are the maximum absolute percentage error across 20 upper-panel paths and across 560 local lengths. Changes within 0.0000001 percentage points count as ties. Hip targets stay fixed.

| Estimate in the selected left turn | Half change, either error worse | Opposite means | Capped means | All columns | Both pairs unchanged under final rule |
| --- | ---: | ---: | ---: | ---: | ---: |
| Shoulders | 1,783 | 5 | 4 | 0 | 5,418 |
| Chest | 0 | 0 | 0 | 0 | 5,132 |
| Chest with offset correction | 1,819 | 18 | 12 | 0 | 2,583 |

Each row covers the same 5,428 survey builds. The scores agreed at 28 and 56 ring samples within tolerance. With shoulders, only ten builds changed one pair and only one improved both measures. This was a deliberately selected instant used to refine the rule.

The final rule improved both measures in all 86,848 survey drawings of 16 typical poses. It improved both in 8,538 of 8,606 recorded drawings using shoulders, 8,578 using chest and 8,590 with offset correction. No drawing increased either maximum in these tests. Individual edges may still get worse. Both recordings show one performer. The 13 example builds share the same 662 retained times, with 60 scheduled samples omitted.

## What happens if the drawing actually changes?

The [interior adjustment](../desk/panel-relax.js) keeps both ends of each upper panel in place. Each pass moves interior points toward the target edge lengths and reapplies the trunk contour. It has no collision response. The [results](../project/relax-panels.json) cover the same 8,606 drawings with shoulders.

| Targets and passes | Worst path error | Worst local error | Drawings with a new fold or belt crossing |
| --- | ---: | ---: | ---: |
| Fixed, 0 | 62.73% | 72.55% | 0 |
| All columns, 0 | 33.59% | 61.43% | 0 |
| Fixed, 12 | 63.53% | 118.86% | 403 |
| All columns, 12 | 30.03% | 69.25% | 47 |
| All columns, 48 | 29.97% | 61.16% | 253 |

The extra passes reduced the largest local error but introduced more conflicts. Keep the unchanged geometry as the control. The original drawing already had 8,073 chest crossings extending beyond the uppermost row of triangles. We separated those from new conflicts and [tested a different chest join](chest-rim.md).

## Repeat

Use the [same inputs](panel-share.md) with Node, Python, NumPy and ezc3d. Choose fresh output paths.

```text
python -B -m scripts.panel_opposition --output tmp/repeat-panel-opposition.json
python -B -m scripts.relax_panels --output tmp/repeat-relax-panels.json
node --test scripts/test_chest_rim.js
python -B -m unittest scripts.test_chest_rim
```
