# Where does the smaller box touch the hand?

**The teal box crosses the right hand and thumb on the short drawing.** The [viewer](http://127.0.0.1:8765/#turn-view) highlights both in orange-red. A rotation of 160 degrees gives a clear view of the edge. The entire hand and thumb are highlighted, even though only small parts enter the box. Teal identifies the 2.163 L volume.

The [original check](../project/nine-box-witness.json) found no crossing in 730 sampled poses. The [intervening frame check](nine-box-frames.md) found the collision at frame 790 in clip 01_02, counting from zero. The earlier hand pose shows a separate left-hand crossing with the larger purple cube. The smaller box cleared that earlier pose on all three drawings.

## How to verify the view

The [exporter](../scripts/nine_box_view.py) reuses the torso coordinates and cell boundaries from the whole-volume test. In the four earlier poses it compares the original body, harness, equipment and larger cube with the [archived geometry](../project/nine-high-view.json). The short drawing has one extra scene for the recorded collision. That scene is tied to the pose by its hash. Neither the move nor the shape is inferred from a screenshot.

The [offline tests](../scripts/test_nine_box_view.py) check the projected corners and volume in all twelve earlier views. They also check every body mesh in the extra scene against the box. On that drawing a hand edge enters the box and the thumb has a vertex inside. Both source mesh resolutions give the same pair of crossings. The static view cannot measure contact forces or establish physical fit.

Run the tests against the [published view data](../project/nine-box-view.json). Regenerating the view also requires the local motion study environment and the same recordings as the intervening frame check. Use a fresh output path.

```shell
python -B -m unittest scripts.test_nine_box_view
python -B -m scripts.nine_box_view --output tmp/box-view-repeat.json
```
