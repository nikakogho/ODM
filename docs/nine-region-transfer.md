# Does one shared shape work across the drawings?

**The full region overlaps a surface on 26 of 128 survey drawings.** Both mesh resolutions flag the same cell and type of surface in the same pose on 24 drawings. The remaining two overlaps appear only on the finer mesh. The [shared region](../project/nine-region.json) has 881 cells per side, about 2.161 L each. We kept every cell and used the same coordinates on every drawing.

The original three reference drawings showed no surface crossing in these ten poses. The survey revealed failures even while standing. Of the 108 drawings that passed the earlier standing and turning checks, 20 now show an overlap. The earlier checks did not include this region.

| Selected motion | Surface hits among 128 | Surface hits among prior 108 | Both meshes among prior 108 |
| --- | ---: | ---: | ---: |
| Standing | 8 | 5 | 4 |
| Clip 01_04, frame 3817 | 16 | 13 | 12 |
| Clip 01_04, frame 3818 | 20 | 17 | 16 |
| Any of ten poses | 26 | 20 | 18 |

The final row also covers all seven previously flagged thigh-band frames from clip 01_02. It counts each drawing once. Across the 128 drawings, 25 overlap the body and 10 overlap a primary harness surface, with some drawings in both groups. No equipment overlap or crossing confined to a tube end was recorded.

## How the failures changed

The [earlier three-height check](nine-band-transfer.md) let each drawing use its best setting after observing frame 3817. On that same frame the two designs fail on different drawings.

| Surface result on 3817 | All 128 | Earlier 108 |
| --- | ---: | ---: |
| Overlap on both | 2 | 2 |
| Earlier boxes alone | 18 | 18 |
| New region alone | 14 | 11 |
| Neither | 94 | 77 |

Of the 18 drawings that lose their earlier crossing, 17 still have a cell that might be inside a body part. The conservative check flags a cell whenever a body part's bounding box encloses it. That can happen in empty space too. Across ten poses all 102 survey drawings without a surface hit and all three reference drawings have such flags. Direct containment needs a separate check.

These results rule out using the entire region unchanged on every drawing. They leave open which smaller subsets could be used. This sample of motions from one performer cannot establish population fit, clearance between frames, packing, balance or adjustment under load.

## Reproduction

The [comparison](../scripts/nine_region_transfer.py) reuses the [cell tests](../scripts/nine_lower_map.js) and [compact masks](../scripts/nine_region_transfer.js) for the body, tube ends, primary harness surfaces, nine equipment volumes and containment flags. The same cell must overlap the same category in the same pose on both meshes to count as confirmed. The [aggregate report](../project/nine-region-transfer.json) contains no survey-level rows.

Run the [offline tests](../scripts/test_nine_region_transfer.py) with the first command. Regeneration requires the verified motion and survey inputs, original turn records, Node and the local motion environment. Use fresh paths and keep the drawing-level batches private.

```powershell
python -B -m unittest scripts.test_nine_region_transfer
$env:PYTHONPATH='tmp/pose-study'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_region_transfer --folder tmp/transfer-repeat-634
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_region_transfer --folder tmp/transfer-repeat-634 --turns tmp/turn-531 --output tmp/transfer-repeat-634.json
```
