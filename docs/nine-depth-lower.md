# Lower thigh bands left fewer crossings with the gear in place

**Lowering the bands reduced the number of body drawings with a conflict from 57 to 27 of 64.** The gear stayed clear in both versions. Four turns gained a new crossing between the right hip panel and thigh. Those turns already had other problems.

[Dashboard](http://127.0.0.1:8765/#overview) | [Aggregate results](../project/nine-depth-lower.json) | [Replay](../scripts/nine_depth_lower.py) | [Earlier harness comparison](band-turn.md)

## What changed?

We used the same [64 virtual builds and rear settings](nine-depth-fit.md) throughout. The original standing rule placed two builds at the lower position already. The alternative put all bands half a drawn band height below the original reference. Neither the band choice nor the gear position changed during movement.

Each scene is one drawing in one pose. The table counts a scene once if either mesh showed a crossing. We reproduced both earlier comparisons before counting the combined result.

| Scenes | Checked | Standing rule | Lower bands | Newly flagged scenes |
| --- | ---: | ---: | ---: | ---: |
| Standing | 64 | 9 | 4 | 0 |
| Right step | 64 | 1 | 0 | 0 |
| Left turn samples | 1,600 | 170 | 84 | 0 |
| Total | 1,728 | 180 | 88 | 0 |

The turn samples repeat the same drawings. They account for 84 of the 88 remaining problems. Of the 1,544 scenes where the mannequin's thighs were apart on both meshes, 98 had conflicts under the standing rule and 55 with lower bands. That is 49 versus 19 affected drawings out of the 62 represented in this subset.

One of the four new right hip crossings occurred with the thighs apart. The [earlier detailed check](band-turn.md) found it at 56, 84 and 112 points but missed it at 28. We retain this failure even though the same pose also showed the thigh band crossing the pelvis.

## Decision

Keep the lower bands in the next virtual comparison, with the original rule as a control. Test the [smaller rear shift](nine-shift.md) on the same drawings because [moving the gear farther back can cost balance](nine-depth.md). Keep equipment and harness results separate. This study checks static geometry at sampled moments. Loaded motion, balance on these builds and adjustment by a wearer remain unverified.

## Reproduce

Use the same local survey and motion inputs as the depth comparison, with Node and the contact study environment. Only aggregate results are saved.

```powershell
$env:PYTHONPATH='tmp/pose-study'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_depth_lower --output tmp/depth-lower-repeat.json
python -B -m unittest scripts.test_nine_depth_lower
```
