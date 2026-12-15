# Which locations leave room for the missing volume?

**All five virtual placements fail during movement.** The front boxes clear standing on all three drawings, then cross the trunk and harness. Rear boxes occupy space already taken by equipment. The side boxes reproduce the [earlier arm conflicts](nine-reserve.md).

[Results and affected pose indices](../project/nine-place.json) | [Geometry](../scripts/nine_place.js) | [Comparison](../scripts/nine_place.py)

## Poses with at least one crossing

Each column covers 51 poses of one synthetic drawing. Both mesh resolutions identify the same affected poses for every control. The counts describe samples, not time or probability.

| Inert volume | Standing conflict | Short | Middle | Tall |
| --- | --- | ---: | ---: | ---: |
| Side pair | Both arms and forearms | 46 | 45 | 44 |
| Front compact | None | 35 | 32 | 32 |
| Front wide | None | 37 | 36 | 36 |
| Rear compact | Equipment indices 0, 1 | 43 | 43 | 43 |
| Rear wide | Equipment indices 0 through 3 | 43 | 43 | 43 |

Both front shapes intersect the trunk in 29 poses per drawing. Each also crosses the left and right front harness panels in 26 poses per panel. The front boxes avoid the nine equipment boxes. Only equipment conflicts occur at the rear. The [torso comparison](nine-follow.md) isolates how much of the front interference depends on relative motion.

## What stayed fixed

The [nominal 4.2386 litres](nine-volume.md) comes from the short motion and is held fixed across drawings. The earlier pair uses two equal cubes. The new compact control uses a single cube with a 161.84 mm edge in drawing scale. The wide control doubles width and halves depth. No dimensions were adjusted after comparing the cases.

The new controls use the [earlier rear proxy](../desk/carried.js) in the standing pelvis frame, mirrored for the front. Their centre lies on the midline at drawing height 62. Their nearest face is 10 drawing units beyond the largest of the standing hip, waist and chest half depths. Each figure uses 640 units of stature. The boxes remain fixed relative to the pelvis during the step and both turns.

The [side comparison](nine-reserve.md) describes the carried-box, body and primary harness intersection tests. The same right hip, original chest and asymmetric equipment layout apply here. Surface crossings can miss complete containment and gaps between sampled poses. The controls represent occupied volume only. Packing, mounts, frame clearance, material deformation, loads and human fit remain outside this comparison.

## Repeat with a fresh output path

```powershell
$env:PYTHONPATH='tmp/pose-study'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_place --output tmp/place-repeat.json
python -B -m unittest scripts.test_nine_place
```
