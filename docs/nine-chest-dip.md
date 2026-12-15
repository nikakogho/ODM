# More room under the arms

**Lowering both edges of the chest band at the sides cleared all 34 sampled chest and arm conflicts.** Six more drawings cleared every geometry check. That brings the total to 43 of 64. The remaining 21 still have conflicts at the waist, hips or thighs.

[Dashboard](http://127.0.0.1:8765/#overview) | [Arm and torso comparison](../project/nine-chest-arm.json) | [Band results](../project/nine-chest-dip.json) | [Earlier standing balance](nine-depth-stance.md)

## Why change the band?

In one standing pose both arms crossed the band. Another 33 samples of a turn showed one crossing each. These 35 crossings involved 11 virtual bodies. The arm also crossed the torso somewhere within the full height range of the band in every case. But the band sits lower at the sides.

We [cut the torso mesh](../scripts/nine_chest_arm.js) to the height range of the band columns touched by each arm in the tilted torso coordinates. This distinguishes the shoulder region from the band under the arm. In 26 poses the arm crossed the torso only higher up. In eight right-arm turns, the two body surfaces also crossed at the local height on at least one mesh. Five of those turns showed this on both meshes. Matching height alone cannot establish the same point of contact. We kept all eight cases.

## The comparison

The side drop increased from a quarter to half the height of the band. The [drawing](../scripts/nine_chest_dip.js) moves the upper and lower edges together and follows the torso contour. The 20 columns shared with the front and rear panels stayed in place. We kept the [lower thigh bands](nine-depth-lower.md), the direct joins and the same standing pack settings with 10 mm extra space.

| Check | Earlier | Lower sides |
| --- | ---: | ---: |
| Standing poses with any conflict | 4 of 64 | 3 of 64 |
| Right steps with any conflict | 0 of 64 | 0 of 64 |
| Left turn samples with any conflict | 84 of 1,600 | 52 of 1,600 |
| Total flagged on either mesh | 88 | 55 |
| Total flagged on both meshes | 75 | 48 |
| Affected drawings on either mesh | 27 | 21 |

One pose still had another conflict after the chest crossing cleared. Neither version showed gear crossings, chest folds or degenerate chest triangles. No newly intersecting pair appeared, including in poses that already had problems. The earlier counts and individual pairs matched the archived comparison.

**Keep the deeper sides as the candidate.** Test the [earlier arm angle variation](chest-edges.md) before generalizing. The comparison used one recorded turn sequence applied to 64 drawings. It does not resolve mannequin overlap, shoulder attachment, material strain, loaded motion or physical fit. We did not rerun standing balance with the changed band. The separate balance table on the dashboard retains the earlier band.

## Reproduce

Use the contact study environment, earlier survey and motion inputs, Node and unused output paths. Only counts and aggregate checks are written.

```powershell
$env:PYTHONPATH='tmp/pose-study'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_chest_arm --output tmp/arm-repeat.json
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_chest_dip --output tmp/dip-repeat.json
python -B -m unittest scripts.test_nine_chest_arm scripts.test_nine_chest_dip
```
