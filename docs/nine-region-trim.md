# Can one smaller region clear the survey?

**Removing 156 mirrored pairs left 725 connected cells, or 1.778 litres per side.** That is 387 cells above the 338-cell comparison. We used the survey itself to choose which cells to remove, so the result describes these 128 drawings in these 60 poses.

## Where the original region conflicted

In the [matched comparison](nine-region-joint.md), 12 drawings failed the existing equipment and harness checks. The old storage region excluded another 23. Every one of those 23 had a left-side collision. Seven also had a right-side collision.

| Source of conflict among those 23 | Drawings | Distinct mirrored pairs |
| --- | ---: | ---: |
| Body surfaces | 22 | 58 |
| Harness | 7 | 44 |
| End caps or existing equipment | 0 | 0 |
| Any | 23 | 97 |

Six drawings had both body and harness conflicts. Frame 3818 of recording `01_04` alone caught 19 of the 23 drawings. Of the 97 pairs involved, 83 lay in the outer half of the lateral grid, at left-side column indices 0 through 11 or their reflections. The rest were closer to the midline. The masks record surface categories and locations, without identifying the precise body part.

We used all 128 drawings for the cut. Three drawings already excluded by baseline geometry contributed another 59 pairs beyond those 97. The 15 distinct cells hit on the right all had matching hits somewhere on the left. We retained one shared subset in the original position, with no individual choice of shape.

## What this changes

| Check on the same survey | Original shape | Trimmed shape |
| --- | ---: | ---: |
| Storage alone | 102 | 128 |
| Existing geometry and storage | 93 | 116 |
| Both plus the previous standing calculation | 89 | 109 |

The last row deliberately holds the [old floor balance calculation](nine-region-stance.md) fixed. The cut changes the distribution of space, so that count does not test the new centre of mass. Of the 23 drawings that recovered storage clearance after baseline geometry, three still miss the old standing check. In the earlier subset of 108, the frozen comparison rises from 88 to 108.

## How the shared subset was selected

We kept the [same pelvis-fixed grid](nine-region.md), equipment positions, harness variant, 128 drawings, 60 poses and both mesh resolutions. Each cell has one partner at the same height and depth across the midline. A collision on either side removed the pair for **everyone**. We selected the largest remaining group joined through shared faces. All 725 surviving pairs belonged to that group.

- The original [surface masks](nine-region-complete.md) identified 524 drawing and pose combinations with a conflict. We combined both resolutions and all 128 drawings, including drawings that had already failed other geometry checks.
- The [first ten poses](nine-region-interior.md) and [other 50](nine-region-joint.md) had already ruled out containment wherever no surface hit occurred. We revisited the previously excluded poses to check cells that survived trimming. The closed-tube test classified all 37,956 queries on 37,256 cell instances as outside. No cases remained unresolved.
- The original one-cell allowance on the three reference bodies is preserved because the new region is a subset. We applied no additional allowance to the survey conflicts. Touching a cell boundary and passing close to a surface remain limitations of this grid.

The 10 m projection requires 338 cells per side, approximately 0.828 litres. Free volume alone cannot show that a continuous object fits, that it can move or be accessed, or that the new shape can be manufactured. The same survey drawings and poses were used to select and score the shape. No held-out performance, full recording on the survey, adjustment at donning, physical fit or loaded motion is established here.

## Reproduce

[Aggregate counts and resulting cells](../project/nine-region-trim.json) | [Calculation](../scripts/nine_region_trim.py) | [Offline tests](../scripts/test_nine_region_trim.py)

The calculation reads the existing private transfer, turn and baseline records. Keep them local. Use the original motion environment and a fresh output path.

```powershell
python -B -m unittest scripts.test_nine_region_trim
$env:PYTHONPATH='tmp/pose-study'
$env:OPENBLAS_NUM_THREADS='1'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_region_trim --ten tmp/transfer-634 --folder tmp/region-complete640 --turns tmp/turn-531 --survey tmp/band-survey --cache tmp/region-joint641 --output tmp/region-trim-repeat.json
```
