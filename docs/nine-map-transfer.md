# How much chest space survives a wider range of motion?

**The open cells lost another 1.63 L when we added 608 frames. The largest rectangular block of whole cells stayed at 0.94 L.** A [separate finer calculation](nine-map-bound.md) also rules out one shared 4.24 L box aligned with the field when the edges can move between grid lines.

[Explore the layers](http://127.0.0.1:8765/#chest-space) | [Results](../project/nine-map-transfer.json) | [Calculation](../scripts/nine_map_transfer.py) | [Offline checks](../scripts/test_nine_map_transfer.py)

## Hold the region fixed and add movements

The [original map](nine-sweep-map.md) covers 51 samples and 71 additional frames near three hand conflicts. We used the same chest-relative region and cell size on every drawing. The [other 14 movement groups](nine-pose-holdout.md) contribute 289 frames from recording 01_02 and 319 from 01_04. Excluding all previously used frames leaves 728 unique recorded samples plus standing and a synthetic step. The two clips show the same performer. This tests sensitivity to movement selection and cannot establish performance on new people.

| Samples required on all three drawings | Open cells | All open cells | Largest rectangular block |
| --- | ---: | ---: | ---: |
| Original 51 | 420 | 8.24 L | 2.94 L |
| With neighbouring frames, 122 | 236 | 4.63 L | 0.94 L |
| 122 plus the other groups in 01_02 | 167 | 3.28 L | 0.94 L |
| 122 plus the other groups in 01_04 | 191 | 3.75 L | 0.94 L |
| All 730 | 153 | 3.00 L | 0.94 L |

The best block changed shape. It went from 4 by 4 by 3 cells to 4 by 3 by 4 in the reported solutions. A shared volume has to be open on every drawing at the corresponding chest-relative location. The 730-sample check leaves 163 cells on the short drawing, 298 on the middle drawing and 324 on the tall drawing. Individual positions are considered [separately](nine-map-adjust.md).

We used the same two main meshes and containment checks and recovered every recorded nominal chest conflict in the additional samples. Dropping the conservative containment guard raises the common whole-cell box to 1.77 L. None of these figures describes verified packing or continuous clearance. The [wall comparison](nine-wall-range.md) is independent of these free-space samples. Changing line inventory would need a new mass and motion check.

## Reproduce

Use the verified pose inputs in the contact environment. The first command makes local batches. The second checks the selected records and frozen sources before writing an aggregate report. The raw data stay local.

```powershell
$env:PYTHONPATH='tmp/pose-study'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_map_transfer --folder tmp/transfer-repeat
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_map_transfer --folder tmp/transfer-repeat --output tmp/map-transfer-repeat.json
python -B -m unittest scripts.test_nine_map_transfer
```
