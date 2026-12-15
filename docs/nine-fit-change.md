# Does a larger chest contour change recover more drawings?

**No. Both modified contours recovered one development drawing.** Keep the smaller contour as the comparison if this change is tested on new drawings. The larger change added distortion to the drawn mesh and failed to remove either remaining drawing-level conflict.

| Maximum drop, drawing units | Chest events on coarse mesh | Chest events on fine mesh | Drawings affected | Joint passes out of 128 |
| --- | ---: | ---: | ---: | ---: |
| 0 | 13 | 15 | 3 | 109 |
| 2.625 | 3 | 3 | 2 | 110 |
| 3.9375 | 2 | 3 | 2 | 110 |

Events count each drawing, pose and contact label once. Checking only the coarse mesh would suggest an extra improvement. On the finer mesh the conflict persisted. Neither modified contour added a crossing or lost an earlier pass.

## Why this comparison

In the [original contact review](nine-contact-groups.md), three development drawings had only chest-to-arm conflicts and passed the remaining checks. That made them a single group with a common contact type. We used the original group to choose this test. No second-group examples entered the geometry comparison.

The larger drop left all evaluated joins fixed. Triangle normals retained positive alignment, but individual edge lengths changed by up to 31.54% and total panel area by up to 4.59%. Physical strain was not modelled.

## Controls

The [earlier bilateral contour](nine-chest-turn.md) dropped two upper rows on both sides of the chest band by one eighth of its original height. We tested one additional drop of three sixteenths of the original height, relative to the unchanged chest. The drawing uses 640 units for stature. Both contours preserve the original columns at panel joins and taper the change to zero away from the sides.

The pilot used the same three development drawings with chest conflicts and the two original controls. We checked the pilot before extending to the rest of that group. Every drawing kept its equipment plane and right hip curve throughout the 60 poses. We compared the unchanged chest and the earlier contour against the 51 archived poses on both meshes, then checked the additional nine. A crossing on either mesh counts as a failure.

The unchanged harness, equipment and standing checks carry over by drawing. The changed chest was checked against body, harness, gear and itself. An upper bound on the vertical position of all retained storage cells was below every chest vertex in the comparison, so those cells stay separated from the chest. That bound does not measure the shortest distance to every body part.

We held the mass model and existing adjustment rules fixed. Material strain, comfort, actual fit and any change in mass due to the new contour remain unknown. This test uses the original 128 drawings only. It gives no independent evidence for either modified contour.

## Reproduce

[Aggregate result](../project/nine-fit-change.json) | [Comparison](../scripts/nine_fit_change.py) | [Worker extension](../scripts/nine_fit_change.js) | [Tests](../scripts/test_nine_fit_change.py)

Use the same local inputs as the [paired comparison](nine-region-joint.md) and the private recordings for the [earlier contour](nine-chest-turn.md). Choose fresh paths and keep drawing-level outputs local.

```powershell
python -B -m unittest scripts.test_nine_fit_change
$env:PYTHONPATH='tmp/pose-study'
$env:OPENBLAS_NUM_THREADS='1'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_fit_change --folder tmp/fit-change-repeat --turns tmp/turn-531 --survey tmp/band-survey --cache tmp/region-joint641 --chest tmp/chest-539 --generate --output tmp/fit-change-repeat.json
```
