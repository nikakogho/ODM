# How much space survives the full recordings?

**The largest shared mirror-symmetric region fell from 1.410 to 1.011 L per side.** That is enough nominal space for three of the original 10 m catalogue estimates. Only 25 cells remain above the largest of those three. The [disputed 9 L label](nine-small-catalogue.md) requires 196 cells more than are available. A connected region of cells does not establish that the contents can be packed or accessed.

[Full result](../project/nine-free-frames.json) | [Worker](../scripts/nine_lower_map.js) | [Comparison](../scripts/nine_free_frames.py) | [Independent checks](../scripts/test_nine_free_frames.py)

## From a sample to every available frame

The [741-pose comparison](nine-free-shape.md) omitted a [left hand crossing](nine-band-replay.md). We ran the identical lower-body grid on all 7,171 outstanding frames. The union now includes 7,910 retained frames from one performer plus two synthetic controls for each of three drawings at both mesh resolutions. There are still 734 omitted frames with missing motion data. Nothing here tests the intervals between frames or other performers.

The following values are litres in the largest region connected through cell faces. The last column requires the same shape reflected across the body. All columns require the same cells to be available on all three drawings.

| Exclusions | Left | Right | Mirrored, per side |
| --- | ---: | ---: | ---: |
| All surfaces, equipment and possible body interiors | 1.047 | 4.962 | 1.011 |
| Surfaces and equipment only | 5.669 | 7.476 | 5.217 |

The asymmetry reflects this recording and the drawings. Different shapes on the two sides gain only 15 cells on the limiting side at equal shares. The first row can reject genuinely empty cells. The second can admit cells inside the body. Neither includes a wall thickness, access route, moving load, attachment or a required centre of mass.

## Which comparison changes?

- At 10 m total, the mirror-symmetric region retains 412 cells per side with possible interiors excluded. The [original three estimates](nine-stock-scope.md) require 265, 338 and 387.
- At 32 m, that same region is too small even for the ideal cylinder. All three original catalogue projections remain within the optimistic surface-only count of 2,127 cells. The distinction between uncertain and occupied space matters more here than another adjustment to two boxes.
- At 50 m, even the optimistic mirrored count misses all three original catalogue estimates. This applies to this sampled field, fixed symmetry and whole cells.

## Reproduce

Use the same motion recordings and local Python environment as the [adjustable pair replay](nine-band-replay.md). Use fresh paths and keep the per-drawing worker outputs local.

```powershell
$env:PYTHONPATH='tmp/pose-study'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_free_frames --folder tmp/free-repeat --generate --output tmp/free-repeat.json
python -B -m unittest scripts.test_nine_free_frames
```
