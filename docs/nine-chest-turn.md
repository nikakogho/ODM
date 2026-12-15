# Does lowering the upper chest edge clear the arms?

**Lowering the upper edge increased the combined result from 108 to 109 of 128 virtual drawings.** The change removed 12 of the 15 original chest and arm conflicts. The remaining three affected two drawings. Keep this contour as a comparison while investigating why two particular poses still bring the arm and chest together.

[Results](../project/nine-chest-turn.json) | [Earlier estimate](nine-turn-arm.md) | [Surface test](../scripts/nine_chest_turn_cases.py) | [Joint comparison](../scripts/nine_chest_turn.py)

## A fixed change across all poses

The drawing uses 640 units for stature. We lowered the two upper rows of the chest band on both sides by at most 2.625 drawing units, one eighth of the original 21-unit height. The displacement followed the spine axis. The amount was constant within 15 degrees of either side and faded smoothly to zero by 30 degrees. Both lower rows, every joined column and the panel ends stayed fixed.

We started with three affected drawings and two controls. The unchanged chest reproduced every previous conflict on both meshes. The pilot reduced conflicts without adding any. We then screened the remaining drawings on all 51 sampled poses, checking the changed chest against the body, harness, equipment and itself. A new crossing or failed join would halt expansion.

## Count each drawing once

| Poses checked | Passing before | Passing after | Drawings lost |
| --- | ---: | ---: | ---: |
| Standing, right step and 25 left turns | 108 | 109 | 0 |
| 24 additional right turns | 114 | 116 | 0 |
| All 51 poses together | 108 | 109 | 0 |

Each result requires the same drawing to clear gear and harness surfaces and pass the unloaded standing comparison across the 60 to 120 kg wearer range with both 30.51 and 31.56 kg equipment estimates. The right hip curve and fixed 10 mm equipment position stayed unchanged. Unrelated failures carry over, including the finer hip and thigh checks.

The new edge removed every chest crossing on the additional 24 right turns. Three right arm crossings persisted during the original left turns, at left-turn samples 19 and 20 counting from one. A drawing can still fail from a single crossing. No other chest conflicts appeared.

## Limits

No panel joins moved, and triangle normals retained positive alignment. The largest change in a triangle edge length was 20.45%. Total chest surface area changed by up to 3.06%. These are comparisons of drawn shapes. Material strain, physical fit and behavior under load remain unknown. The result also leaves motion between sampled poses open.

## Reproduce

Use the [earlier raw turn folder](nine-turn-pair.md) and fresh output paths. For the independent standing review, set ODM_CHECK_SURVEY to 1 in the contact environment with the original raw folders at tmp/turn-531 and tmp/chest-539.

```powershell
$env:PYTHONPATH='tmp/pose-study'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_chest_turn_cases --prior tmp/turn-repeat --folder tmp/chest-repeat
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_chest_turn --prior tmp/turn-repeat --folder tmp/chest-repeat --output tmp/chest-repeat.json
python -B -m unittest scripts.test_nine_chest_turn scripts.test_nine_chest_turn_review
```
