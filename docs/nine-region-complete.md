# Storage across the same 60 poses

**Adding the step and 49 turns exposed no new drawings with storage overlaps.** Each added pose flagged the same eight survey drawings as standing. The nine known failure frames from the other check expose 18 more drawings with overlaps. This makes the choice of movements important even in a screen with dozens of poses.

| Poses checked | Surface hits among 128 | Confirmed by both meshes | Surface hits among 108 earlier passes |
| --- | ---: | ---: | ---: |
| Standing, step and 49 turns | 8 | 7 | 5 |
| Standing and nine known failure frames | 26 | 24 | 20 |
| All 60 distinct poses | 26 | 24 | 20 |

The three reference drawings remain free of observed surface overlaps. The 102 survey drawings without a surface hit all have cells flagged by the conservative bounding-box check. A separate interior check is needed to resolve those flags before combining the results with harness and balance checks.

## Which poses count?

The [original movement screen](nine-turn-pair.md) included standing, a right step and 49 recorded turns. The [earlier region check](nine-region-transfer.md) used standing and nine recorded frames that had exposed hand or thigh-band conflicts in earlier layouts. Standing is common to both. We kept its original result, added the step and 49 turns, and verified that all 60 pose identifiers are distinct.

The [comparison](../scripts/nine_region_complete.py) keeps the same 881 cells per side on each drawing. The 108-drawing subset consists of earlier standing and movement passes. It uses the same drawing identities on every frame. The three named controls are separate. Each summary counts a drawing once even if several poses show an overlap.

Two meshes confirm a surface flag only when both mark the same cell in the same pose for the same category. A bounding box enclosing a cell can flag empty space. The [aggregate results](../project/nine-region-complete.json) keep these uncertain cases separate. No adjustment, packing, loaded movement or clearance between frames is established.

## Reproduce the comparison

Run the [offline tests](../scripts/test_nine_region_complete.py) with the first command. Regeneration requires the verified motion and survey inputs, the earlier ten-pose masks, the turn records, Node and the motion study Python environment. Keep drawing-level masks private and use fresh output paths.

```powershell
python -B -m unittest scripts.test_nine_region_complete
$env:PYTHONPATH='tmp/pose-study'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_region_complete --folder tmp/region-complete-repeat
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_region_complete --folder tmp/region-complete-repeat --ten tmp/transfer-634 --turns tmp/turn-531 --output tmp/region-complete-repeat.json
```
