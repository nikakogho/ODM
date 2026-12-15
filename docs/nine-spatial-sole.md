# How close is each drawn foot to the floor in three dimensions?

**Both feet reproduce the earlier planar gap at all 20 recorded postures.** A one-degree roll from flat separates the left and right minima by 5.13 mm on the short drawing and 5.52 mm on the tall drawing. Using just the centreline would miss which foot is lower.

[Geometry and calculation](../scripts/nine_spatial_sole.py) · [Reference readings](../project/nine-spatial-sole.json) · [Independent checks](../scripts/test_nine_spatial_sole.py)

## What fixes the spacing?

The [standing figure](../desk/rig-model.js) places the hip roots from drawn hip width and inclines both leg segments outward. The [foot mesh](../scripts/sole_mesh.js) supplies both feet relative to the standing spine origin. This gives model spacing, with no measured stance or shoe dimensions. The lower segment and both shoes move together rigidly.

| Standing drawing | Centre spacing, mm | Lowest ring width, mm | Rear reach, mm | Front reach, mm |
| --- | ---: | ---: | ---: | ---: |
| Short, 60 kg control | 294.168 | 83.034 | 61.055 | 134.320 |
| Tall, 120 kg control | 316.079 | 99.822 | 73.398 | 161.477 |

For a rotation from the flat drawing into the world, let $a$ be the vertical component of its lateral unit vector. The right gap minus the left is spacing times $a$. An unknown change of $d$ mm in symmetric stance width therefore changes either gap by at most $|ad|/2$ mm if all other coordinates stay fixed. No empirical bound on stance error is available.

## Recovering the lowest point

Each foot contains six elliptical rings. Recover their centres and two axes from opposite quarter points, verify against every vertex on both the 32- and 64-point meshes and undo the [flat pitch](nine-foot.md) before applying the lower quaternion. In the [descent coordinates](../scripts/nine_descent_replay.py) the joint is already the origin of local motion. Adding the lower centre offset a second time would double-count it.

For each ring take its world centre height above the floor and subtract the hypotenuse of the two axes' vertical projections. Take the smallest of the six results independently on each side. Linear connections between corresponding points cannot go lower than both endpoints. The continuous rings give a gap at or below the polygonal meshes. For $n$ angular samples and maximum semiaxis $r$, the difference is at most $r(1-\cos(\pi/n))$. At 64 samples that is at most 0.130 mm on the short figure and 0.156 mm on the tall one. These are drawing discretization bounds only.

## Where the comparison stops

The [archived states](nine-hold-state.md) include five snapshots for each drawing at each of two steps. Reconstructing the hinge from the loaded lower centre reproduces both plantar gaps within 0.00000001 mm of the planar landmarks. The first loaded floor samples still have small **positive** gaps of 0.000323–0.000602 mm at step input. A zero crossing of the geometric gap and the first recorded reaction are therefore different events. This calculation provides no floor force, landing response, pressure model or evidence of physical suitability.

Use `geometry(shape, kg)` once per synthetic drawing. The compiled `clearance(y, origin, rings)` takes the descent state with a scalar-first lower quaternion and returns signed left and right gaps in metres to world height zero. Positive means separated.

```powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:NUMBA_NUM_THREADS='1'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_spatial_sole --output tmp/spatial-sole-repeat.json
.venv-contact-dev/Scripts/python.exe -B -m unittest scripts.test_nine_spatial_sole
```
