# The smaller box clears the sample but fails between frames

**Reject this placement.** A 2.163 L torso-relative box cleared all 730 selected poses on the three drawings and both mesh resolutions. When we examined [frames between the samples](nine-box-frames.md), the short drawing's right hand and thumb entered the box. [View the missed reach](http://127.0.0.1:8765/#turn-view) to compare with the original poses.

[Results](../project/nine-box-witness.json) · [Calculation](../scripts/nine_box_witness.py) · [Geometry](../scripts/nine_box_witness.js) · [Independent checks](../scripts/test_nine_box_witness.py)

## Why check a whole box?

The [earlier grid](nine-map-consistency.md) sets aside every small cell that could fit within the rectangular bounds of any one body part. An empty space beside a bent limb can be excluded by that rule. Of the 882 cells in the largest block without recorded surface crossings, 496 were excluded this way. We kept those flags, selected the entire block once and tested the resulting volume directly against the same poses.

For each pose, the comparison checks triangles from body tubes with both ends capped, harness surfaces and the nine equipment boxes. If a closed tube contains the entire volume without crossing its surface, the tube's bounds must also contain the volume. No tube passed that necessary containment test. The original 4.24 L box reproduced its earlier conflicts on exactly the same indices.

| Drawing | Earlier box conflicts per mesh | Smaller box conflicts per mesh | Samples with body behind starting wall | Least smaller box gap in that subset |
| --- | ---: | ---: | ---: | ---: |
| Short | 92 | 0 | 424 | 88.38 mm |
| Middle | 49 | 0 | Unknown | Unknown |
| Tall | 40 | 0 | 294 | 54.68 mm |

Both mesh resolutions agree. The last column rounds down over the two endpoint wearer weights. These are fixed starting planes from the [earlier wall comparison](nine-space-audit.md). The free-motion recordings and the simulated climb have different clocks. Neither the wall check nor the storage comparison includes a physical installation.

The [larger inventory comparison](nine-stock-scope.md) shows why the smaller volume was worth testing. At 10 m the largest estimate from the ten records is 1.896 L. That short-trip sensitivity leaves reserve, packing, enclosure and usable range unresolved. The 50 m control still exceeds this volume even at ideal density.

## Replay

Use the same local pose library and fresh output paths.

```powershell
$env:PYTHONPATH='tmp/pose-study'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_box_witness --folder tmp/box-repeat
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_box_witness --folder tmp/box-repeat --output tmp/box-repeat.json
python -B -m unittest scripts.test_nine_box_witness
```
