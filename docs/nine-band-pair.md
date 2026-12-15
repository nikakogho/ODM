# What remains after including the seven band crossings?

**The largest shared pair on the conservative grid falls from 2.119 L to 1.236 L.** That leaves a 60 mL shortfall even against the smallest sampled 10 m catalogue estimate. The new pair stopped at the volume check. It has no full replay over all 7,910 recorded frames.

[Updated masks and volumes](../project/nine-band-pair.json) | [Calculation](../scripts/nine_band_pair.py) | [Prior placement](nine-lower-offset.md) | [Seven crossings](nine-offset-guard.md)

## What changed in the field

We kept the [lower field](nine-lower-map.md), both surface resolutions, all three drawings, the primary harness and the nine existing equipment boxes. We added frames 1292, 1312 through 1315, 1318 and 1319 of clip 01_02 to the 734 earlier poses. The resulting comparison covers 739 recorded frames and two synthetic controls. Each new frame was replayed on every drawing.

Of the 260 newly excluded cells, **seven had a harness surface crossing and 253 were excluded only by the conservative containment check**. This check removes cells that a body part's rectangular bounds could surround. It can overstate interference. No body or equipment surface entered a previously clear cell. Relative to the original shared exclusions, the short drawing added zero cells, the middle added 67 and the tall added all 260. Their contributions overlap.

The [independent check](../scripts/test_nine_band_pair.py) also tested a smaller change to the old grid. All 14 [band intersection witnesses](nine-offset-cut.md) fell in cell (8, 7, 2). Excluding only that one additional cell left a maximum pair of 1.884 L, already below the earlier 1.90 L comparison. The larger decline to 1.236 L includes the uncertain cells.

The solver mirrors cells from right to left, then finds the largest rectangular block available on both sides. The two boxes share height and depth and may move away from the earlier assumed mass centre. Each maximum block contains 252 cells. The archive retains one deterministic pair and the separate masks for each drawing. Restricting positions and dimensions to whole cells leaves fractional placements, asymmetric shapes and other locations open.

## Comparison for the hypothetical 10 m inventory

Each total combines both sides. The covered values include the earlier observations with bounded time steps. Parts of two stopped trips still lack a complete upper estimate.

| Basis | Sampled peak, L | Covered peak, L | Pair minus covered peak, mL |
| --- | ---: | ---: | ---: |
| Ideal cylinder | 0.4723 | 0.4723 | +763.9 |
| BUCKET 15 | 1.6566 | 1.6567 | -420.4 |
| BUCKET 30 | 1.2965 | 1.2965 | -60.3 |
| CMC #2 | 1.8964 | 1.8965 | -660.2 |

The ideal cylinder omits packing and enclosure space. The [three nominal capacity ratios](nine-offset-space.md) are comparisons only. The result is specific to this shared conservative grid. It does not establish a physical limit, a required inventory or a usable configuration.

## Repeat with cached clips and a fresh output

```powershell
$env:PYTHONPATH='tmp/pose-study'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_band_pair --output tmp/band-pair-repeat.json
python -B -m unittest scripts.test_nine_band_pair
```
