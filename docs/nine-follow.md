# Does moving the front volume with the torso help?

**Following the torso removes trunk intersections but introduces new pelvis and thigh conflicts.** The waist band crosses the nominal moving box in 23 short poses and 33 poses each on the middle and tall drawings. No tested control clears all 51 poses.

[Pose and contact changes](../project/nine-follow.json) | [Transform](../scripts/nine_follow.js) | [Comparison](../scripts/nine_follow.py) | [Fixed controls](nine-place.md)

## Poses with any conflict

Each cell gives the pelvis-fixed count followed by the torso-following count. Both mesh resolutions agree on exactly which poses have at least one conflict. Some individual part labels differ at 15 litres. The archive keeps both sets.

| Front control | Short | Middle | Tall |
| --- | ---: | ---: | ---: |
| Compact, 4.2386 L | 35 to 27 | 32 to 33 | 32 to 33 |
| Wide, 4.2386 L | 37 to 30 | 36 to 33 | 36 to 33 |
| Compact, 15 L | 39 to 32 | 37 to 33 | 37 to 33 |
| Wide, 15 L | 46 to 45 | 42 to 38 | 41 to 37 |

The nominal compact change clears eight previously affected short poses. It adds one affected pose each on the other two drawings without clearing any. The nominal wide change clears seven short poses. On each larger drawing it clears four and adds one. Even where totals fall, individual contacts change. Both nominal shapes now intersect the pelvis in 19, 19 and 18 poses on short, middle and tall drawings respectively. The lower boxes also cross thigh bands. No existing equipment box intersects these front controls.

## What changed

The two versions of each box coincide exactly at standing, where neither has a recorded conflict. The moving version follows the drawing's spine axes about its waist origin. Its size, shape and standing location are unchanged. The other version stays in the pelvis frame. Both use the same body poses, harness surfaces and equipment. The nominal pelvis records reproduce [the previous comparison](nine-place.md) on both meshes. The independent 15 litre contrast scales all three box dimensions together while holding the nearest standing face fixed. It represents an illustrative volume, with no assumed material or extra mass.

The archive records added, removed and shared contact labels by pose index for each mesh. The geometry comparison does not change the load path, mass allocation or motion simulation. It cannot establish support, continuous clearance, real storage shape, mounting, or suitability for human use.

## Repeat with a fresh output path

```powershell
$env:PYTHONPATH='tmp/pose-study'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_follow --output tmp/follow-repeat.json
python -B -m unittest scripts.test_nine_follow
```
