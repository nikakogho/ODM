# Does giving the two sides different shapes help?

**Yes, but the volume remains below the smallest 10 m catalogue estimate.** Even with separate placements and proportions for each drawing, the most generous whole-cell comparison reaches 1.177 L on the short model, 1.030 L on the middle model and 0.706 L on the tall model. The [lowest catalogue estimate](nine-stock-scope.md) across the ten archived trips is 1.297 L for 10 m. Actual packing remains unknown.

[Results](../project/nine-lower-pair.json) · [Solver](../scripts/nine_lower_pair.py) · [Independent checks](../scripts/test_nine_lower_pair.py) · [Earlier matched shapes](nine-lower-map.md)

## Require equal mass and opposite centres

Use the same 734 samples, grid and rounded mass point as the earlier comparison. Put one box on each side of the field. Require equal amounts centred within their respective boxes, so their combined centre is the model point. The boxes may have different shapes. Usable volume in this arithmetic is twice the smaller box. Occupying less than the full larger box assumes the unused fraction can be left symmetrically.

| Drawing | Guarded | Surfaces and equipment | Original body triangles alone | Earlier reflected shapes, surfaces and equipment |
| --- | ---: | ---: | ---: | ---: |
| Short | 1.104 L | 1.177 L | 1.177 L | 0.971 L |
| Middle | 0.442 L | 1.030 L | 1.030 L | 0.824 L |
| Tall | 0 L | 0.706 L | 0.706 L | 0.530 L |
| One shared placement | 0 L | 0.706 L | 0.706 L | 0.530 L |

The guarded result excludes cells possibly inside a body volume. Dropping that check gives a more generous screen. The original triangles omit even equipment and harness hits. None of these figures account for extra frames, shape changes while in use, enclosure thickness or the effect of finite volumes on pitch inertia.

For each possible vertical and depth interval the solver finds the horizontal runs that stay open throughout that interval. For a given doubled centre along a run, extending the box to the nearer edge maximises its volume. Retain the largest volume at each doubled centre and pair each entry with the opposite entry from the other half. The independent check looks for any strictly larger pair using bitsets.

Run `python -B -m scripts.nine_lower_pair --output tmp/lower-pair-repeat.json` with a fresh path, then `python -B -m unittest scripts.test_nine_lower_pair`. [Fractional placement](nine-lower-limit.md) and [fragmented capacity](nine-lower-capacity.md) are separate questions.
