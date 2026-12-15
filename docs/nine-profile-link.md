# Does the same drawing clear the pose checks and complete the return?

**Three of four endpoint cases cleared this combination of checks.** The tall 120 kg model cleared the geometry and standing tests, then stopped during the return. The middle drawing has no matching loaded run in this comparison. These results apply to the nine boxes. They omit space for [stored line](nine-volume.md).

[Open the three drawings](http://127.0.0.1:8765/#turn-view) | [Calculation](../scripts/nine_profile_link.py) | [Results](../project/nine-profile-link.json) | [Motion comparison](nine-return-matrix.md)

## Keep drawing and weight separate

We applied the [same 51 poses](nine-turn-pair.md) and right hip curve to the exact short, middle and tall entries in [the named drawings](../project/rig-profiles.json). These drawings are separate from the 128 survey examples. The geometry tests use the original chest, both main meshes and extra hip-to-thigh checks. All three drawings cleared every pose. The [later chest comparison](nine-chest-turn.md) recovered one survey drawing, but had no named-profile failure here to correct.

The lower equipment plane stays fixed for each drawing. The upper two rows move inward by 10 mm. The [standing calculation](nine-donning.md) cleared all nine frame variants over 60–120 kg at both equipment estimates on each drawing. Moving the assumed heel 2.34 mm forward raises the short drawing's minimum to 60.1 kg with the heavier estimate. None of this shows the wearer could identify a setting when putting on the rig.

| Drawing | Height | Plane | Wearer | Minimum frame space | Original return |
| --- | ---: | ---: | ---: | ---: | --- |
| Short | 156.3 cm | 155 mm | 60 kg | 22.67 mm | Finished |
| Short | 156.3 cm | 155 mm | 120 kg | 14.88 mm | Finished |
| Middle | 172.8 cm | 155 mm | Unmatched | Unknown | Unknown |
| Tall | 187.9 cm | 160 mm | 60 kg | 25.14 mm | Finished |
| Tall | 187.9 cm | 160 mm | 120 kg | 16.52 mm through 22 s | Stopped |

For each loaded case, the two time steps agree on the outcome. The space column rounds the smaller lower bound down after subtracting the 10 mm frame radius. Each bound uses the recording hash of its corresponding motion run. A complete comparison requires 24 seconds with positive minimum floor and wall forces over the last second. The [separate flat ending](nine-tall-flat.md) stays excluded. The [tall 90 kg replay](nine-mid.md) supplies motion evidence separately.

## What the common name establishes

The [sole drawing](../scripts/sole_mesh.js) uses the same named body and stature scale. The [motion adapter](../scripts/nine_expand_cases.py) uses the corresponding sole, a two-segment body and 30.51 kg of equipment. We compare placement, body key, equipment mass, nominal drive assumptions and recording identity. The moving solver does not deform the harness surfaces. It also omits [lateral imbalance](nine-lateral.md). Earlier landing interruptions remain in all runs. The combination cannot establish a complete assembly, population coverage or safe use.

## Reproduce

Use the contact study environment from the repository root with Node.js available. The [test](../scripts/test_nine_profile_link.py) checks results against the frozen geometry, clearance and motion reports. The separate [view exporter](../scripts/nine_named_views.py) verifies the original middle display before building the two new views.

```powershell
$env:PYTHONPATH='tmp/pose-study'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_profile_link --output tmp/profile-link-repeat.json
python -B -m unittest scripts.test_nine_profile_link
```
