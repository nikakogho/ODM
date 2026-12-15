# Does the current drawing assume a different pack position for each body?

**The 99 previously passing drawings used 11 pack positions spanning 50 mm. One fixed position retained at most 90 of those 99 even in standing.** The original positions range from 135 to 185 mm across the 99 and from 135 to 195 mm across all 128.

| Fixed position | Box crossing | Balance miss | Both checks clear, out of 99 |
| --- | ---: | ---: | ---: |
| 155 mm | 24 | 0 | 75 |
| 160 mm | 13 | 2 | 84 |
| 165 mm | 3 | 6 | **90** |
| 170 mm | 1 | 15 | 83 |
| 175 mm | 0 | 23 | 76 |

Moving the boxes farther back removes crossings but costs heel margin. No drawing failed both checks at any one tested position. Among the 13 observed positions, no pair covered all 99 drawings. A choice among **155, 160 and 175 mm** did, if each drawing could take whichever setting passed both checks. This is the first such triple in numerical order. Other spacings or positions between steps were outside the comparison.

The next test is to freeze a rule that chooses one setting from standing measurements alone and check that same choice across all 60 poses and against storage. The three settings were selected using these results and need a separate transfer check.

## What the drawing adjusts

The [99 passes among 128 drawings](nine-holdout-joint.md) already assume a body-specific placement. The [geometry code](../scripts/nine_boxes.js) finds the rear extent of an earlier standing body and harness drawing on the 28-point mesh. It adds 2 mm and rounds up to a 5 mm step. The [pose study](../scripts/nine_turn_pair_cases.py) adds another 10 mm and holds this reference position fixed through the poses. Distances are rearward in torso coordinates. They are neither strap lengths nor gaps from the skin. Body measurements set the position independently of wearer mass.

## Comparing fixed positions

The [replay](../scripts/nine_donning_range.py) reconstructs the original 99 by matching geometry, storage and standing results on the same drawings. It moves the nine equipment boxes together and preserves the row offsets. At each position we require both of these checks.

- In standing, boxes must avoid crossing the body, panels and primary bands on both the 28- and 56-point meshes. The right hip curve and all other harness geometry stay fixed for each drawing.
- The [standing balance model](nine-holdout-stance.md) must clear the full 60–120 kg wearer interval for all four load allocations on all nine templates. Equipment mass stays at 28.16 kg. Only the first moment of the nine boxes varies with position.

Each original setting must reproduce that drawing's standing equipment result and static score. We compare the 13 fixed positions and search combinations in ascending size, breaking ties by the lowest ordered list. For a combination to cover a drawing, one position must pass both screens together.

This comparison leaves the other 59 poses and storage unchecked at changed positions. It cannot establish a new full pass count, a physical mounting range, a usable adjustment mechanism or fit on people. The retained drawings were selected for passing at their original settings. Their counts do not estimate a population rate.

## Reproduce

[Aggregate results](../project/nine-donning-range.json) · [Public tests](../scripts/test_nine_donning_range.py)

The tests use public records and synthetic cases. Regeneration needs the private [holdout batches](nine-holdout-joint.md), survey and motion inputs. Use a fresh output path. The report contains aggregates only.

```powershell
python -B -m unittest scripts.test_nine_donning_range
$env:PYTHONPATH='tmp/pose-study'
$env:OPENBLAS_NUM_THREADS='1'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_donning_range --folder tmp/holdout-joint656 --ten tmp/trim-holdout649 --paired tmp/holdout-complete655/paired.json --output tmp/don668-repeat.json
```
