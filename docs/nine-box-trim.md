# Does shrinking the chest box to 1.90 L prevent crossings?

**No. The short model's right forearm, hand and thumb entered the smaller box in frame 810 of clip `01_04`.** Both mesh resolutions showed all three crossings. That ended the search before the middle and tall drawings.

[Results](../project/nine-box-trim.json) | [Calculation](../scripts/nine_box_trim.py) | [Original crossing](nine-box-frames.md) | [Volume comparison](nine-stock-scope.md)

## One change

We kept the earlier 2.163 L box's centre, orientation, proportions and position relative to the torso. Each dimension shrank by about 4.24%. The resulting 1.90 L volume barely exceeds the largest catalogue comparison for a hypothetical 10 m inventory. The upper estimate over covered observations reaches 1.89648 L, leaving just 3.52 mL before any enclosure or other overhead. The actual inventory requirement and an upper estimate covering every simulation step remain unknown.

## Where the crossing occurred

The [original scan](../scripts/nine_box_frames.py) defines 7,182 valid frames outside the earlier sampling schedule and neighbouring windows. We checked those frames in the same order, beginning with the short drawing. The first matching interior samples occurred on frame 4,114 of that search. This was a different recorded moment from the earlier crossing in clip `01_02`.

| Body part | Grid 28 | Grid 56 |
| --- | ---: | ---: |
| Right forearm | 3.93 mm | 4.02 mm |
| Right hand | 2.71 mm | 2.71 mm |
| Right thumb | 5.04 mm | 5.05 mm |

The values are distances from sampled points on the drawing to the nearest box face. The forearm sample came from a triangle edge. The hand and thumb samples came from vertices. The original larger box at the same frame also showed all three crossings. A separate check with the earlier whole-box code reproduced the smaller box's body intersections on both meshes.

This rules out the single centred trim for the sampled poses. It leaves other locations, shapes, wall compatibility and loaded motion open. No physical fit follows from this screen.

## Reproduce

Use the local motion study environment with its two cached recordings and a fresh output path.

```shell
python -B -m scripts.nine_box_trim --output tmp/nine-box-trim-repeat.json
python -B -m unittest scripts.test_nine_box_trim
```
