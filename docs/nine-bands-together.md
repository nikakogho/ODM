# More room at the waist and thighs

**Keep both curves for the next virtual comparison.** With both changes, 55 of 64 body drawings cleared all 27 sampled poses, up from 43. Nine still showed a conflict. Arm position matters. Moving the arms five degrees closer to the body left 11 drawings flagged in standing alone.

## Same drawings, four comparisons

The [earlier breakdown](nine-remaining.md) identified crossings at the waist and thighs. We kept the same 64 sets of paired measurements from the 60–120 kg sample, deeper chest curve, lower thigh position and nine equipment boxes. Each drawing kept its standing pack setting plus 10 mm throughout.

| Band shape | Flagged poses out of 1,728 | Affected drawings out of 64 | Separate standing check with arms closer, out of 64 |
| --- | ---: | ---: | ---: |
| [Original edges](nine-chest-dip.md) | 55 | 21 | 15 |
| [Thigh change only](../project/nine-thigh-edge.json) | 33 | 15 | 14 |
| [Waist change only](../project/nine-waist-arm.json) | 48 | 16 | 12 |
| [Both changes](../project/nine-bands-together.json) | 25 | 9 | 11 |

Each drawing contributed one standing pose, one right step and 25 left-turn samples. A crossing on either the 28-point or 56-point mesh counts once per pose. The [combined replay](../scripts/nine_bands_together.py) reproduced each separate change's archived counts and named pairs. Both curves together introduced no new pair against either alternative, even in poses with another issue. We found no equipment crossings or band folds.

## What changed

**Thigh bands.** All eight right band crossings with the pelvis touched the upper rim on the inner side. We [lowered the upper two rows](../scripts/nine_thigh_edge.js) there on both bands by up to 6.5 drawing units, a quarter of the band height. The lower rows, centre outline and outer hip panel ends stayed fixed. All eight crossings cleared. Drawn band area fell by 6.92–6.99%.

**Waist.** The arms crossed the belt in 15 poses. All involved the upper and middle strips. The [waist curve](../scripts/nine_waist_arm.js) lowered the top two rows by up to nine drawing units across the outer 20% of each half-width before following the torso. The bottom rows and all 30 panel joins stayed fixed. Seven poses still had arm crossings at the waist.

## What still needs checking

The mannequin's own thighs intersected on both meshes in 172 poses. The meshes disagreed in another 12. Only four of the 22 poses cleared by the thigh change alone had separate thighs on both meshes. Among the 1,544 poses with thighs apart, adding the waist curve reduced flags from 20 to 12. The left forearm still crossed the waist in six.

These are surface checks at sampled poses from one performer's motion. The model uses 640 drawing units per stature. It does not simulate fabric pressure, physical attachment or loaded motion here. The [standing balance comparison](nine-depth-stance.md) is separate. These checks cannot establish fit or suitability for human use.

## Reproduce

Use the pinned survey and [motion inputs](rig-replay.md), Node, the contact study environment and unused output paths. Only aggregate results are written.

```powershell
$env:PYTHONPATH='tmp/pose-study'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_thigh_edge --output tmp/thigh-edge-repeat.json
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_waist_arm --output tmp/waist-arm-repeat.json
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_bands_together --output tmp/bands-together-repeat.json
python -B -m unittest scripts.test_nine_thigh_edge scripts.test_nine_waist_arm scripts.test_nine_bands_together
```
