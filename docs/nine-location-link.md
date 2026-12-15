# Why a clear standing pose can still fail

[Open the viewer](http://127.0.0.1:8765/#turn-view). Start with **Chest · follows torso** and choose **Reach**. The hand crosses the purple box. Switch to **Standing** and the crossing disappears. Both poses use the same nominal 4.24 L volume. The viewer also shows two other turns. The counts include all 51 sampled poses.

[Display data](../project/nine-location-link.json) | [Pose checks](../scripts/nine_location_link.py) | [Height comparison](nine-elevation.md) | [Hand and wall review](nine-hand-review.md)

| Layout | Short | Middle | Tall | Principal conflict |
| --- | ---: | ---: | ---: | --- |
| Chest following torso | 3 | 2 | 2 | Hands or forearms |
| Compact front | 35 | 32 | 32 | Trunk and harness |
| Wide front | 37 | 36 | 36 | Trunk and harness |
| Both sides | 46 | 45 | 44 | Arms and equipment |
| Compact back | 43 | 43 | 43 | Equipment |
| Wide back | 43 | 43 | 43 | Equipment and a separate frame conflict |

The last five layouts stay fixed to the pelvis. The numbers count poses with body, harness or equipment overlap, not separate contacts. The wide rear volume also intersects [two rigid frame segments](nine-frame-store.md). Both rear layouts lose the [short drawing's standing balance](nine-placebalance.md) at 60 kg. The [chest balance check](nine-raised-balance.md) is separate. It transfers the reserve mass between segments. All six layouts remain rejected for the full set of sampled poses.

## What is visible

The application matches the original standing record and left and right thumbnails to sample indices 0, 26 and 48. Reach uses left-turn sample 18 from the 51-pose set, selected to show a recorded conflict. The [chest export](../scripts/nine_high_view.py) includes this fourth body and all five alternate positions. The [other overlays](../scripts/nine_position_view.py) use the same transform as the original [named profiles](nine-turn-view.md). Hiding equipment only changes what is drawn. The count text comes from both calculation meshes, independently of camera angle. The display does not show the rigid frame or a wall.

The poses were recorded in free space. A [wall fixed relative to the initial joint position](nine-space-audit.md) would exclude many of them. That projection alone cannot tell us whether the loaded climb uses any of these poses. The [larger space comparisons](nine-space-scale.md) also show why the nominal volume is optimistic. These views do not validate an installed design.

## Reproduce

Use fresh output paths and the contact study environment. Node.js is required for the pose calculations.

```shell
python -B -m scripts.nine_location_link --output tmp/location-repeat.json
python -B -m scripts.nine_position_view --output tmp/position-view-repeat.json
python -B -m scripts.nine_high_view --output tmp/high-view-repeat.json
python -B -m unittest desk.test_server.DeskTests.test_position_overlay
```
