# Does a small change to the right hip panel help?

**Keep the outward curve for further virtual comparisons.** It cut the number of drawings with any harness crossing from 16 to 12 on the two original meshes. The finer right thigh checks raised the starting count to 17 but left the revised count at 12. Six drawings in each group still had conflicts. One still showed the right hip panel crossing the right thigh.

[Results](../project/nine-hip-cell.json) | [Location of the crossing](nine-fit-misses.md) | [Initial probe](../scripts/nine_hip_cell_cases.py) | [Remaining poses](../scripts/nine_hip_cell_remaining.py)

## First test the direction

The first comparison covered standing and two of the scheduled left-turn poses, numbers 21 and 25 counting from one. The table counts affected drawings in the last pose. This was the only one of the three with a right hip panel crossing the right thigh. Positive displacement curves the panel outward in the drawing. The shift stays fixed across drawings and poses.

| Maximum shift in drawing units | Thigh mesh 28 | 56 | 112 | 224 |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 3 | 6 | 7 | 7 |
| -0.25 | 7 | 10 | 11 | 12 |
| +0.25 | 1 | 3 | 3 | 3 |
| +0.50 | 1 | 1 | 1 | 1 |

The 112 and 224 checks refine only the right thigh. Each count uses the union across both original panel sources. The inward change exposed five more conflicts on the finest thigh mesh. The larger outward change removed six without adding another. Removing a conflict does not necessarily recover a drawing because another part can still cross.

## Check what else changed

We kept the original panel grid, fixed both end rows and shifted eight vertices near the [shared problem cell](nine-fit-misses.md). The drawing engine scales stature to 640 units. The shift is expressed in that coordinate system. The same local operation applies to each pose after the original geometric calculation. The comparison does not model how a piece of material would deform.

We checked the unchanged and +0.50 panels on the other 24 poses too. Neither crossed the right thigh there. Across all 128 drawings and 27 poses, the largest relative change in a triangle edge length was 1.84% or less, the panel area changed by less than 0.17%, and every triangle retained a positive normal dot product with its original. The panels had no detected self-crossings, degenerate triangles or crossings against other body surfaces, primary harness surfaces or the fixed 10 mm equipment layout in either original mesh.

The [drawing count](../scripts/nine_hip_cell.py) replaces only this panel and thigh pair in the earlier event masks. All other geometry stayed fixed. We checked the fixed 10 mm equipment comparison only. The 116 drawings without detected harness crossings have not all demonstrated standing balance, a successful adjustment while putting the harness on or loaded motion. Zero-thickness checks can miss contact, containment and collisions between samples. A useful next test is whether the change still works with a mirrored turn before applying it to both sides.

## Reproduce

Use the survey inputs and contact environment from the [earlier screen](nine-donning.md). The last command to produce JSON replays the original body flags. It can instead read the previous local cache with the same checks as the [attribution study](nine-fit-misses.md). Use a new folder and output path.

```powershell
$env:PYTHONPATH='tmp/pose-study'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_hip_cell_cases --output tmp/hip-repeat/raw.json
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_hip_cell_remaining --output tmp/hip-repeat/remaining.json
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_hip_cell --folder tmp/hip-repeat --output tmp/hip-summary.json
python -B -m unittest scripts.test_nine_hip_cell scripts.test_nine_fit_misses
```
