# How much space remains near the chest?

**The largest common rectangular block of clear grid cells holds 0.94 L.** Even ignoring every uncertain body interior leaves only 2.59 L in a single grid-aligned block. Both are below the [4.24 L nominal volume](nine-volume.md). This comparison covers whole cells within one region. It cannot settle fractional placements, other orientations or different locations.

[Cell masks](../project/nine-sweep-map.json) | [Pose replay](../scripts/nine_sweep_map.py) | [Cell tests](../scripts/nine_sweep_map.js) | [Volume calculation](../scripts/nine_sweep_map_solver.py)

## Results on both meshes

Each common region excludes cells affected on any drawing. Three synthetic body drawings share the same local coordinates relative to the front of the chest. The 51 original poses include standing, a step and 49 turns. The [hand review](nine-hand-review.md) contributes 71 additional unique frames around the three documented conflicts. Every original chest control reproduces its recorded failures.

| Excluded cells | Remaining cells | Largest connected group | Largest rectangular block | Largest cube |
| --- | ---: | ---: | ---: | ---: |
| Original poses, all drawings | 420 | 418 | 2.94 L | 1.26 L |
| All 122 samples, short | 288 | 277 | 1.06 L | 0.53 L |
| All 122 samples, middle | 442 | 426 | 3.02 L | 1.26 L |
| All 122 samples, tall | 459 | 457 | 2.51 L | 2.45 L |
| All 122 samples, all drawings | 236 | 235 | 0.94 L | 0.53 L |
| All 122, ignoring possible containment | 438 | 436 | 2.59 L | 1.26 L |

The nominal volume takes 216 cells. A 15 L comparison would need 765. The 235 cells in the largest common group share faces along paths, but their irregular outline gives no evidence that a package would fit inside.

## Depth map

The map looks along the torso's forward axis. Each digit counts consecutive clear cells from the original near face before the first blocked cell. A dot marks a blocked first cell. Higher rows sit higher in the torso frame. The left plot uses the original 51 poses. The right adds the neighbouring samples. Both exclude unresolved containment.

```text
51 poses            122 samples
...7322248821...    ......1126421...
...4222288821...    ......1146521...
.....11288821...    ......1231111...
.....11287821...    ......1241111...
.....12387621...    ......2261......
.....228766.....    ......2361......
.....788765.....    ......3361......
......88765.....    ......6866......
......88865.....    ......8886......
......45887.....    ......45865.....
......34588.....    ......34576.....
................    ................
```

## What the cells mean

The grid follows the [torso frame](nine-elevation.md). Its 16 by 12 by 8 cells have edges one sixth of the nominal cube edge, about 26.97 drawing mm. The origin lies at chest height in the middle of that cube's nearest face. The grid extends eight cells each way laterally, six each way vertically and eight forward. Coordinates begin at the lower grid corner. Indices increase first along x, then y, then z. Block upper bounds are exclusive.

The code tests each body surface, including closed tube ends, and the primary harness triangles against cell interiors at mesh resolutions 28 and 56. It tests the nine equipment boxes by their separating axes. A single intersection at any sampled instant excludes the entire cell. A separate guard excludes any cell that could lie entirely inside a body part because its local bounding box surrounds the cell. This can overstate interference. The last comparison drops that guard while retaining all surface and equipment hits. The field combines sampled positions. It does not check the paths between them, wall contact, supports, load transfer, real packing or human use.

## Repeat with a fresh output path

The replay needs the verified motion clips used for the hand review. Offline tests enumerate all cuboids independently and compare the archived masks.

```powershell
$env:PYTHONPATH='tmp/pose-study'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_sweep_map --output tmp/sweep-repeat.json
python -B -m unittest scripts.test_nine_sweep_map
```
