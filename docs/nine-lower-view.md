# What do the two gold boxes show?

The [viewer](http://127.0.0.1:8765/#turn-view) shows **0.95 L per side, 1.90 L total**. Gold identifies the volume comparison. The boxes stay fixed relative to the pelvis as the person turns or reaches. A rotation of 20 degrees keeps both boxes visible on every drawing. Turn to the side to see how far back they sit.

The [offset study](../project/nine-lower-offset.json) found a 2.1193 L pair in the guarded cells shared by the three drawings. It shrank both boxes equally around their centres for the 1.90 L comparison. Their midpoint sits 141.6 mm farther back and 13.5 mm higher than the original target. Equal left and right loads would still give a different balance from that target.

These four poses illustrate the placement. The study also checked 7,178 additional motion frames on all three drawings. Neither body mesh resolution flagged a crossing or possible containment. The extra frames still need harness and equipment checks. The results leave clearance between frames, actual packing and loaded motion unresolved.

## Verify the overlays

The [exporter](../scripts/nine_lower_view.py) reads the same hinge-relative geometry as the offset study. It checks the original body, harness, equipment and earlier chest overlay against the archived views before recording just the two gold boxes. The [tests](../scripts/test_nine_lower_view.py) independently recover the display scale and translation from the original side cubes. They check the grid cells, corners, volume and projection bounds on all three drawings in each of the four poses.

Check the [published overlays](../project/nine-lower-view.json) with the first command. The second regenerates them using a fresh output path. Regeneration requires Node, the original recordings and the motion study Python environment with ezc3d.

```shell
python -B -m unittest scripts.test_nine_lower_view
python -B -m scripts.nine_lower_view --output tmp/lower-view-repeat.json
```
