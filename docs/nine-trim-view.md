# Which parts of the turquoise region changed?

**The revised shape keeps 725 of the original 881 cells on each side.** In the [viewer](http://127.0.0.1:8765/#turn-view), turquoise shows the retained region. Add the copper layer to see where the earlier shape extended beyond it. The 156 excluded cells per side account for about 0.383 L. That leaves a geometric estimate of 1.778 L per side, down from [2.161 L](nine-region-view.md).

Rotate to about −20 degrees to see the copper along both inner edges. At −70 degrees, the side view reveals more of the cutaway.

The [survey comparison](../project/nine-region-trim.json) used 128 drawings in 60 poses. An exclusion on either side removes the reflected pair. The copper layer combines exclusions across that whole comparison. Its colour does not identify contact on the particular drawing or pose you are viewing.

The three drawings use the same shape and position relative to the pelvis. The extra reach uses the [earlier hand comparison](nine-adjust-hit.md). That hand crossed a different box. Neither the current view nor the grid estimate verifies usable storage space, clearance between frames, fit on a new body or motion under load.

## Check the comparison

The [exporter](../scripts/nine_trim_view.py) checks that the two cell lists are disjoint and together reproduce the earlier region. Both layers use the original viewer transforms. The [saved overlays](../project/nine-trim-view.json) contain only those layers. Each can be drawn separately. Adding them together restores the earlier exterior.

The [offline tests](../scripts/test_nine_trim_view.py) check both layers and their combined boundary across 13 views. The layers share 494 pairs of opposing faces. Cancelling those leaves all 2,118 original exterior cell faces. Regeneration with the second command also requires Node, the motion study Python environment with ezc3d, the original motion recordings and a fresh output path.

```shell
python -B -m unittest scripts.test_nine_trim_view
python -B -m scripts.nine_trim_view --output tmp/trim-view-repeat.json
```
