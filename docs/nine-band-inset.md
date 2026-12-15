# Can the same two boxes be made smaller?

**At these centres and proportions, even the smallest 10 m catalogue estimate leaves a hand crossing.** Both 1.40 L and 1.30 L pairs cleared the [earlier failure](nine-band-replay.md) at frame 3817 of clip 01_04. Both overlapped the left hand one frame later on the middle drawing. The larger pair also crossed the tall drawing's hand at 3818.

| Total volume | Middle, mesh 28 / 56 | Tall, mesh 28 / 56 |
| --- | --- | --- |
| 1.40 L | 1.590 / 1.590 mm | 0.791 / 0.831 mm |
| 1.30 L | 0.134 / 0.134 mm | No crossing at this frame |

Each number is an inward movement of every face that still leaves a crossing, rounded for display. The short drawing had no crossing in either frame.

## Why 1.29655 L still fails

The [triangle check](../scripts/nine_band_inset.js) independently located a point on the middle drawing's left hand more than 0.134 mm inside every face of the 1.30 L box at both mesh resolutions. The [report](../project/nine-band-inset.json) stores the triangle corners in millimetres relative to the box centre and the weights that locate each point.

The longest half-axis is 109.26546 mm. It recedes fastest as the boxes shrink in proportion. Reducing it by 0.134 mm gives a total volume of `1.30 × (1 − 0.134 / 109.26546)³` litres. Rounding that threshold upward, **any pair of 1.29523 L or more** still contains the hand point. Smaller volumes remain unproven. The smallest [catalogue comparison for 10 m](../project/nine-stock-scope.json) is 1.29655 L. The difference is only about 1.3 mL. Packing estimates and synthetic body geometry have no demonstrated precision at that scale. This result applies to these coordinates and proportions alone.

## Coverage

The [replay](../scripts/nine_band_inset.py) reproduced the earlier full-size failure. All three drawings retained their individual centres as the boxes shrank equally in every direction. The first 6,765 recorded frames in the earlier replay had no surface crossing or equipment overlap, so the nested boxes inherit those exclusions. We make no separate claim about the containment guard in those frames.

The common replay stopped at 3818 for each size. It leaves 404 later frames without a joint result and 741 original grid poses without a separate whole-box check. In the preliminary parallel pass, individual workers stopped independently. The short drawing reached the end without a crossing for either size. At 1.30 L the tall drawing first crossed the left hand at 3819. Those extra observations do not extend the common result.

Run the [offline tests](../scripts/test_nine_band_inset.py) with the first command. Regeneration also requires Node, the original recordings, the motion study Python environment with ezc3d and a fresh output path.

```shell
python -B -m unittest scripts.test_nine_band_inset
python -B -m scripts.nine_band_inset --output tmp/band-inset-repeat.json
```
