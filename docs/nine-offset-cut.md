# Can trimming the two boxes retain the largest volume estimate?

**No.** Even granting the full right box, the two remaining rectangular volumes can hold at most 1,829.44 mL together. The largest [10 m catalogue estimate](nine-offset-space.md) needs 1,896.48 mL across the covered observations. The shortfall is at least 67.05 mL in total and 68.81 mL on the left if the inventory stays equally divided.

[Triangle witnesses](../project/nine-offset-cut.json) | [Calculation](../scripts/nine_offset_cut.py) | [Independent checks](../scripts/test_nine_offset_cut.py) | [Seven crossings](nine-offset-guard.md)

## What the left box can retain

The left box originally held 950 mL. Frame 1318 of clip 01_02 on the tall drawing limits the remaining volume to 879.431245 mL at mesh resolution 28 and 873.8176 mL at resolution 56. The table uses the larger ceiling so that either resolution independently supports the exclusion. Positive differences are upper limits on space that might remain. They cannot establish that a clear box exists.

| 10 m basis | Lighter trip, mL per side | Sampled peak | Covered peak | Left ceiling minus covered peak |
| --- | ---: | ---: | ---: | ---: |
| Ideal cylinder | 236.14 | 236.15 | 236.16 | +643.27 |
| BUCKET 15 | 828.27 | 828.32 | 828.35 | +51.08 |
| BUCKET 30 | 648.21 | 648.25 | 648.27 | +231.16 |
| CMC #2 | 948.15 | 948.21 | 948.24 | -68.81 |

The largest estimate exceeds the left ceiling even on the lighter trip alone. The other three comparisons remain unresolved. The estimates use nominal catalogue ratios and exclude installation overhead. Parts of two earlier stopped trips still lack full coverage.

## Why the limit applies to any trim

The replay reproduced all seven crossings of the left thigh band at both mesh resolutions. For each event the calculation finds a point on an intersecting band triangle inside the original box. The archive gives the triangle vertices in box-centred drawing coordinates and three nonnegative weights summing to one. Their weighted average lies on that triangle.

A smaller axis-aligned box avoiding the point must put at least one of its faces at or beyond the point. Along that axis it loses at least the distance from the point to the nearer original face. Divide each such distance by its original side length and take the smallest of the three fractions. This gives a lower bound on the fraction of volume lost even when the other two dimensions stay full size. The point search uses clipping. The final check recomputes each witness with rational weights and rounds the lost fraction down.

At frame 1318 the lost fraction is at least 7.42829% on the coarser drawing and 8.0192% on the finer one. These bounds ignore every other obstacle and permit the cut to start at any face. They cover one rectangular volume inside each original box with unchanged axes. They leave rotation, irregular shapes, additional compartments and different locations open. No conclusion about physical clearance follows from the synthetic band geometry.

## Repeat with local pose data and a fresh output path

```powershell
$env:PYTHONPATH='tmp/pose-study'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_offset_cut --output tmp/cut-repeat.json
python -B -m unittest scripts.test_nine_offset_cut
```
