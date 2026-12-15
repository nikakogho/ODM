# Would sliding the box edges between grid lines change the 32 m result?

**Two boxes centred together on the simulated line weight cannot hold any of the three 32 m catalogue estimates in this field.** Even with a separate pair of shapes and positions for each drawing, the combined equal-share upper bound is 5.652 L. The smallest of the [three estimates](nine-stock-scope.md) is 7.036 L. The ideal 32 m cylinder and the 10 m estimates are smaller than the ceiling. Their feasibility remains open.

[Calculation](../scripts/nine_lower_limit.py) · [Bounds](../project/nine-lower-limit.json) · [Independent verification](../scripts/test_nine_lower_limit.py)

## What the ceiling assumes

Start with the [same lower region](nine-lower-map.md), 734 sampled poses and original body triangles alone. Omit uncertain interiors, tube caps, harness and equipment. Keep each box aligned with the grid and inside its own half. Require equal amounts centred inside each box with opposite centres relative to the model point. The total available to equal shares cannot exceed twice the smaller volume. Positions, aspect ratios and edge lengths can vary continuously.

Every whole grid cell strictly crossed by a recorded body surface is unavailable as a fully contained cell of a clear box. We allow partial use of every boundary cell.

- **Thin shapes.** If a box has no complete grid interval on one axis it spans less than two cells on that axis. The other two axes each span at most 24 cells. This gives at most 1,152 cell volumes for the smaller side.
- **Other shapes.** The wholly contained cells form a nonempty rectangular core. A box can add less than one extra layer at each face, clipped to the field boundary. At fixed core centre and vertical and depth extents, only the widest clear horizontal run at that centre needs checking.
- **Matching centres.** Reflect the second box through the centre of the field. The true centres now coincide. Along each axis, the sum of a core's edge coordinates differs from twice the true centre by less than one cell. The two integer sums can therefore differ by at most one. Check all 27 combinations, granting both extra layers when bounding capacity.

No pair of cores exceeds the thin-shape allowance. The same ceiling could be obtained even on a fully blocked field, so 5.652 L is a loose upper limit. The result does not rule out moving the mass centre, different regions, rotated shapes or other ways of sharing weight. It makes no assertion about actual packing density or continuous clearance.

Run `python -B -m scripts.nine_lower_limit --output tmp/lower-limit-repeat.json` with a new path. Verify with `python -B -m unittest scripts.test_nine_lower_limit`.
