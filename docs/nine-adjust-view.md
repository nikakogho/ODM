# What do the blue boxes show?

**The two blue boxes represent 1.501 L in total.** The [three drawings](http://127.0.0.1:8765/#turn-view) share the same box size and horizontal position. Their heights differ. Each pair stays fixed relative to the pelvis during the four poses.

The [height comparison](../project/nine-band-adjust.json) selected a separate position for each drawing. Relative to the tall drawing, the pair sits about 13.5 mm higher on the short drawing and 40.5 mm higher on the middle drawing. Ordering people by height alone would miss that pattern. A way to choose a setting when putting on the rig remains unresolved.

The [gold pair](nine-lower-view.md) represents 1.90 L. The blue pair gives up about 0.40 L. Only one of the three [catalogue estimates for 10 m](nine-stock-scope.md) fits within its nominal volume. The drawings do not establish usable packing space, clearance during transitions or performance under load.

## What was checked?

The [exporter](../scripts/nine_adjust_view.py) checked standing, both turns and the hand pose against the body, harness and equipment at both mesh resolutions. None of the 612 selected cells intersected the guarded exclusions in these checks. The same export reproduced every gold overlay before writing the [blue overlays](../project/nine-adjust-view.json).

The [offline tests](../scripts/test_nine_adjust_view.py) recover each display transform from the gold pair, independently check all eight corners of each blue box and verify the grid, volume, face directions and viewer bounds. The largest projected horizontal radius was 161.91 or less against a limit of 285. The largest radius around the viewer centre was 209.18 or less against a limit of 367.5. These are display units.

Regeneration requires Node and the motion study environment with the original recordings and ezc3d. Use a fresh output path.

```shell
python -B -m unittest scripts.test_nine_adjust_view
python -B -m scripts.nine_adjust_view --output tmp/adjust-view-repeat.json
```
