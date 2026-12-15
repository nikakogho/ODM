# Is there room on both sides of the lower mass centre?

**A pair of equal rectangular volumes reflected through the target centre reaches only 0.530 L across the three drawings.** That already gives the pair the benefit of ignoring unresolved body interiors. It falls below the [10 m catalogue estimates](nine-stock-trade.md) and the [4.239 L ideal reference at 50 m](nine-volume.md). Requiring each box to have the same height and depth centre as the target leaves no matching pair of whole cells.

[Field and box indices](../project/nine-lower-map.json) | [Calculation](../scripts/nine_lower_map.py) | [Geometry](../scripts/nine_lower_map.js) | [Solver](../scripts/nine_lower_map_solver.py)

## How much depends on matching the centre?

The first three columns report the largest total litres in two equal boxes located opposite each other through the target point. Equal uniform density would put their combined geometric centre at that point. The last column drops that condition and takes the largest individual block on each side. It shows why total volume alone cannot establish a match to the motion model.

| Drawing | Conservative pair | Surface pair | Original body surfaces only | Independent boxes, surface |
| --- | ---: | ---: | ---: | ---: |
| Short | 0.927 | 0.971 | 0.971 | 7.123 |
| Middle | 0.442 | 0.824 | 0.824 | 6.711 |
| Tall | 0 | 0.530 | 0.530 | 5.593 |
| Shared by all three | 0 | 0.530 | 0.530 | 5.593 |

The shared surface pair consists of two 108-cell blocks. One sits higher and farther back than the other. This pair has no sampled surface crossing. A conservative check for cells potentially enclosed by the body removes the pair. That check can overstate exclusion, as the [earlier chest comparison](nine-box-witness.md) illustrates. No direct whole-box replay is claimed. Even the more generous estimate is too small for any of the three 10 m catalogue comparisons. The 10 m inventory is hypothetical and actual packing remains unknown.

## What the field covers

The [earlier mass calculation](nine-lower-match.md) gives a common point rounded to 0.001 mm for the nine combinations of body drawing and reference mass. It lies 293.964 drawing mm below and 18.261 mm behind the upright hinge. The field is centred there and stays fixed to the pelvis as the limbs and trunk change pose. Its extent is 647.34 by 323.67 by 323.67 drawing mm. The width stays within all three [earlier side spans](nine-reserve.md). Height and depth each use the [wide control's width](nine-place.md). Those are comparison limits only.

The grid uses the [refined chest spacing](nine-map-bound.md) of 13.4863 mm. It contains 48 lateral, 24 vertical and 24 depth cells. The lower corner is offset by minus 24, minus 12 and minus 12 cells from the target. Each blocked-cell mask uses bit x + 48(y + 24z) for zero-based cell coordinates. Stored integer box bounds exclude the upper endpoint.

The replay retained all 730 earlier samples and added the missed [frames 788, 790 and 795](nine-box-frames.md) in clip 01_02 and [frame 810](nine-box-trim.md) in clip 01_04. These four additions did not change any conservative occupancy mask. At both mesh resolutions, 28 and 56, each drawing gave the same reflected maximum for every exclusion rule.

- The surface check marks a whole cell for any interior crossing by body triangles, closed tube ends, primary harness surfaces or the nine existing equipment boxes. Harness surfaces occupied part of the field. No equipment box entered it.
- The conservative check also removes cells whose entire extent falls inside a body part's local bounding box at any sample.
- The original body comparison uses body triangles alone and omits added tube ends, harness and gear.

To solve the paired comparison, reflect the blocked cells on one side through the grid centre and combine them with the other side. For each height and depth interval, the longest uninterrupted lateral run gives the largest clear rectangle for those intervals. The solver retains the largest total over all intervals. Independent tests recompute the maxima and verify the centres.

The calculation adds no equipment or external storage. It leaves unequal shapes, nonuniform mass, partial cells, rotation, mounting, deployed line, motion between samples and loaded movement unresolved. It supplies no evidence of human suitability.

## Repeat with local motion inputs and new output paths

```powershell
$env:PYTHONPATH='tmp/pose-study'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_lower_map --folder tmp/lower-repeat
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_lower_map --folder tmp/lower-repeat --output tmp/lower-repeat.json
python -B -m unittest scripts.test_nine_lower_map
```
