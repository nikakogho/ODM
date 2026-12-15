# What does the turquoise shape show?

The [viewer](http://127.0.0.1:8765/#turn-view) shows **881 cells on each side of the pelvis, about 2.161 L per side**. The two halves meet at the centre. Rotate to about −45 degrees to see how the shape spans the back of the drawing.

The shape stays the same size and in the same position relative to the pelvis across all three drawings. The [source field](../project/nine-region.json) reflects the left region across the centre line. It keeps cells shared by the drawings after excluding a layer next to blocked cells and the field boundary.

The steps are grid boundaries. A narrow connection can join larger lobes. Counting the cells does not establish usable storage space, an opening to reach it, room for an enclosure or clearance between recorded frames.

The [overlay](../project/nine-region-view.json) accompanies the same standing, left turn, right turn and hand poses as the [blue pair](nine-adjust-view.md). The additional reach uses the tall drawing in clip 01_04 at frame 3817. The [earlier crossing](nine-adjust-hit.md) involved the blue box. Highlighting the hand in this pose identifies the comparison point. It does not establish contact with the turquoise surface.

## Verify the view

The [exporter](../scripts/nine_region_view.py) removes faces shared by adjacent cells, including any shared across the centre line. It merges neighbouring exterior squares into flat rectangles without filling gaps or smoothing the outline. Each scene uses the same projection as the archived body, harness and equipment. Only the two extra meshes are saved.

The [offline checks](../scripts/test_nine_region_view.py) recover scale and position from the blue pair. In each of 13 views, the two meshes cover all 2,118 exposed cell faces exactly once. The checks also verify face direction, volume and display bounds. A synthetic case tests both an internal cavity and a shared centre seam.

The second command requires Node, the original motion recordings, the motion study Python environment with ezc3d and a fresh output path.

```shell
python -B -m unittest scripts.test_nine_region_view
python -B -m scripts.nine_region_view --output tmp/region-view-repeat.json
```
