# Why did the gold boxes fail?

**The left thigh band cuts into the left box on the tall drawing.** The [viewer](http://127.0.0.1:8765/#turn-view) shows the entire band in orange-red. Rotate the scene to 30 degrees to see the edge of the gold box meet the band. Only a small part crosses it. The orange right hip remains the earlier panel change.

The [motion check](../project/nine-offset-guard.json) flags seven frames in clip 01_02 at both mesh resolutions. The [scene](../project/nine-band-view.json) uses frame 1318, counting from zero. This frame had the largest overlap by one specific measure. Moving every face of the left box inwards by 5.49 mm on the displayed mesh, or 5.82 mm on the finer mesh, still left a crossing. These values describe a geometric test. They do not measure contact force or the clearance a different design would need.

The [earlier comparison](nine-lower-view.md) checked the body alone in the additional frames. The band belongs to the harness, which explains why that check missed the conflict. This rules out the illustrated placement for the three drawings together.

## Reproduce the check

The [exporter](../scripts/nine_band_view.py) verifies the hash of the motion inputs, compares the standing scene with the original overlays and checks both mesh resolutions before exporting the scene. The [offline tests](../scripts/test_nine_band_view.py) use the nine gear volumes to recover scale. They independently clip the displayed triangles against each gold box and check that only the left band intersects.

Run the tests with the first command. Regeneration with the second requires Node, the original recordings, the motion study Python environment with ezc3d and a fresh output path.

```shell
python -B -m unittest scripts.test_nine_band_view
python -B -m scripts.nine_band_view --output tmp/band-view-repeat.json
```
