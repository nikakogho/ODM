# Does the storage gain survive a floor balance check on new drawings?

**115 of the next 128 drawings pass both checks with the smaller region, up from 87.** All 87 previous passes remain. The seven storage conflicts and six further balance misses leave 13 exclusions. This screen covers ten selected storage poses and static balance. It omits general harness and equipment clearance.

[Aggregate results](../project/nine-holdout-stance.json) · [Calculation](../scripts/nine_holdout_stance.py) · [Independent checks](../scripts/test_nine_holdout_stance.py)

| Checks on the same 128 reserved drawings | Original region | Trimmed region |
| --- | ---: | ---: |
| Storage clear in ten poses | 91 | 121 |
| Floor balance only, 60–120 kg | 119 | 118 |
| Both checks at the paired wearer mass | 91 | 121 |
| Both checks throughout 60–120 kg | 87 | 115 |
| Lowest common threshold for storage-clear drawings through 120 kg | 61.9 kg | 74.7 kg |

The threshold compares two different subsets. The smaller region admits 30 additional drawings to the storage-clear group. On the fixed set of all 128 drawings, trimming changes the common floor threshold from 74.6 to 74.7 kg. The rearward shift in the contents costs about 0.024 mm of heel margin at 60 kg and removes one floor-only pass. That drawing already failed the original combined check.

All 128 drawings pass the floor check at their own paired survey masses. With the trimmed region the smallest paired heel margin is +2.197 mm. Assigning 60 kg to every drawing brings the lowest margin to −5.243 mm. These artificial mass assignments separate the requested range from the mass distribution in the survey.

## Matching the controls

We used the [reserved drawings and stored masks](nine-trim-holdout.md) without changing either shape. Neither contained an unresolved or interior hit in the archived direct checks. The script verifies both surface classifications for every pose and drawing order against the original batches, then reconstructs the standing plane from each drawing. It keeps the [28.1615 kg ledger](nine-trim-stance.md), four frozen 22-second contents estimates and nine frame templates. A drawing must pass all 36 combinations to count across the full interval.

Only the drawings are new. The poses come from the earlier comparison. The counts cannot establish coverage of the remaining movements, packing, loaded return, user adjustment or physical suitability. They do not estimate a population pass rate.

## Reproduce

Use the local survey, motion inputs and earlier private holdout batches. The script reads the stored masks without regenerating them. Only aggregates are written. Use a fresh output path.

```powershell
$env:PYTHONPATH='tmp/pose-study'
$env:OPENBLAS_NUM_THREADS='1'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_holdout_stance --folder tmp/trim-holdout649 --output tmp/holdout-stance-repeat.json
.venv-contact-dev/Scripts/python.exe -B -m unittest scripts.test_nine_holdout_stance
```
