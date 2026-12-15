# Which body shapes still have conflicts?

**Keep the deeper chest curve. Prioritize the belt where the forearms pass.** Nine of the 21 drawings with remaining conflicts had an arm crossing the waist. On six drawings that was the only problem.

[Dashboard](http://127.0.0.1:8765/#overview) | [Standing arm comparison](../project/nine-chest-angles.json) | [Conflict breakdown](../project/nine-remaining.json) | [Previous chest comparison](nine-chest-dip.md)

## The effect of arm position

We repeated the [earlier five-degree change](chest-edges.md) while standing on the same 64 body drawings. The two chest choices use the same panel joins, lower thigh position and gear setting. Each number below counts drawings flagged on either mesh. Both meshes agreed on the counts. Each drawing appears once per column, even where both arms crossed.

| Standing arms | Chest conflict with earlier sides | Chest conflict with lower sides | Any conflict with earlier sides | Any conflict with lower sides |
| --- | ---: | ---: | ---: | ---: |
| Five degrees closer | 14 | 1 | 21 | 15 |
| Original | 1 | 0 | 4 | 3 |
| Five degrees wider | 0 | 0 | 2 | 2 |

The deeper curve introduced no new crossing pair at any angle. All equipment boxes stayed clear. With the arms closer, the mannequin's upper arm and trunk crossed within the overall height of the chest band on 35 drawings. Only seven of the original 14 chest conflicts also had this overlap at the affected columns. The one remaining chest conflict did not. At this angle the waist crossed each forearm on 12 drawings. These angles test sensitivity and have no assigned probabilities.

## Why keep the 21 failures?

The [original sequence](../scripts/nine_remaining.py) covers standing, one step and 25 recorded turn samples per drawing. Across 1,728 poses, the deeper chest version had 55 flagged poses. We counted failures separately by where they occurred.

| Affected part | Drawings with this issue | Drawings with this issue alone |
| --- | ---: | ---: |
| Waist | 10 | 7 |
| Hip panels | 6 | 1 |
| Thigh bands | 13 | 7 |

Six drawings had issues in multiple areas. The mannequin's own thighs overlapped on both meshes in 31 flagged poses across eight drawings. That includes all 25 poses where the two thigh bands crossed. In the other 24 flagged poses the thighs were apart on both meshes. Those represent 13 different drawings. The 12 poses where the meshes disagreed on thigh overlap had no flagged harness conflict.

In all 15 poses where an arm crossed the waist, we found no crossing of that limb with the pelvis, trunk or thigh at the height of the affected belt triangles. The four poses with arm and hip panel conflicts also lacked a local body crossing. A surface intersection test can miss containment. These results identify places to compare geometry. They cannot determine how a real body or fabric would move.

## Reproduce

Use the contact study dependencies, Node, the earlier pinned survey and motion inputs, and new output paths. Only aggregate results are written.

```powershell
$env:PYTHONPATH='tmp/pose-study'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_chest_angles --output tmp/angle-repeat.json
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_remaining --output tmp/remaining-repeat.json
python -B -m unittest scripts.test_nine_chest_angles scripts.test_nine_remaining
```
