# Both storage shapes across 60 poses on new drawings

**The trimmed region cleared 121 of 128 independent drawings. The original cleared 91.** Adding 50 poses exposed no new failures. Both mesh resolutions confirmed all seven remaining overlaps with the trimmed region. Five were visible in the standing pose alone.

| Drawings without a storage conflict | Original | Trimmed |
| --- | ---: | ---: |
| Standing, step and 49 turns | 115 | 123 |
| Standing and nine earlier failure frames | 91 | 121 |
| All 60 distinct poses | 91 | 121 |

The same 91 drawings cleared both shapes. Another 30 cleared only the trimmed one. All seven failures involved a body surface, and three also involved a harness surface. Direct checks evaluated 319,596 flagged cells across drawings, poses and resolutions. Some cells required checks against more than one body part. All 325,944 queries returned outside.

## What was held fixed

The [independent sample](nine-trim-holdout.md) consists of 128 drawings from the next block of the original survey ordering. The drawings, the original and trimmed shapes and the motion inputs stayed fixed. The [common schedule](nine-region-complete.md) has 60 distinct poses. Its first ten include standing and nine previously identified failure frames. The 50 additions are a right step and 49 turns.

The [comparison](../scripts/nine_holdout_complete.py) checks the same 128 drawings for both shapes in each pose. It reuses the first ten surface masks and generates only the missing 50. A surface hit excludes a drawing. Confirmation requires the same pose, cell and category at both mesh resolutions. Where a pose has no surface hit, the direct test checks each cell flagged by a body part's bounding box. An interior hit or an unresolved query also excludes a drawing. The [public report](../project/nine-holdout-complete.json) counts drawings once across poses.

This comparison covers storage geometry on the selected poses. The movement still comes from one performer. Baseline harness contacts, balance, adjustment under load, actual packing and clearance between frames need separate evidence.

## Reproduction

The [offline tests](../scripts/test_nine_holdout_complete.py) use the public aggregates. Regeneration requires the original verified survey and motion inputs, the ten-pose cache, the motion study Python environment and Node. Use fresh paths. Keep the masks and the optional file containing paired results for each drawing private.

```powershell
python -B -m unittest scripts.test_nine_holdout_complete
$env:PYTHONPATH='tmp/pose-study'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_holdout_complete --folder tmp/holdout-complete-repeat
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_holdout_complete --folder tmp/holdout-complete-repeat --ten tmp/trim-holdout649 --paired tmp/holdout-complete-repeat/paired.json --output tmp/holdout-complete-repeat.json
```
