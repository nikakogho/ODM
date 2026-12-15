# Does the smaller storage shape work on new drawings?

**The trimmed shape cleared 121 of 128 new drawings. The original cleared 91.** On the same ten poses, 30 drawings lost an overlap and none gained one. Both mesh resolutions confirmed the seven remaining failures. Five of those drawings already showed an overlap while standing.

| Drawings without a storage conflict | Original, 2.161 L per side | Trimmed, 1.778 L per side |
| --- | ---: | ---: |
| Standing | 115 | 123 |
| Clip 01_04, frame 3817 | 107 | 122 |
| Clip 01_04, frame 3818 | 99 | 122 |
| Across all ten poses | 91 | 121 |

The [trim](../project/nine-region-trim.json) removed cells using 128 earlier drawings. On those drawings it cleared all 60 poses. The new failures show why that result cannot establish a common fit across the full wearer range. All seven involve body surfaces. Three also involve primary harness surfaces. No equipment overlap was observed.

## How the comparison stayed independent

Before checking either shape, we took ranks 129 through 256 from the [original seeded order](../scripts/nine_row_choice.py) of 5,428 eligible ANSUR II records weighing 60–120 kg. The survey files are verified against their [published revision and file hashes](../scripts/fit_study.py). Across the two groups, all 256 participant identifiers and all 256 drawing profiles were distinct. The [aggregate report](../project/nine-trim-holdout.json) records the selection digest. Neither shape changed after seeing the new group.

The holdout tests new body dimensions. It reuses the [same standing pose and nine selected frames](nine-region-transfer.md), drawn from the same movement study. The poses deliberately include known conflicts. These counts cannot estimate a population success rate or show how a particular wearer would move.

The [comparison](../scripts/nine_trim_holdout.py) used the same surface masks for both regions. For every drawing and pose without a surface overlap, it checked candidate cells flagged by body-part bounds using the [direct containment test](../scripts/nine_direct_field.js). Queries shared by both shapes ran once. The test covered 224,672 candidate cells across poses, drawings and mesh resolutions. Some cells needed checks against multiple body parts. All 227,600 checks returned outside. The result covers storage geometry alone. Baseline harness fit, standing balance, packing, adjustment and loaded motion remain separate questions.

## Reproduction

Run the [offline tests](../scripts/test_nine_trim_holdout.py) with the first command. Regeneration requires the original survey sources, motion study data and Python environment, plus Node. Use fresh paths and keep the drawing-level masks private.

```powershell
python -B -m unittest scripts.test_nine_trim_holdout
$env:PYTHONPATH='tmp/pose-study'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_trim_holdout --folder tmp/trim-holdout-repeat
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_trim_holdout --folder tmp/trim-holdout-repeat --output tmp/trim-holdout-repeat.json
```
