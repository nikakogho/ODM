# Does the original lower inertia work in three dimensions?

**The pitch term matches. The other two diagonal entries are too large for the assumed uniform distribution and the local y and z rotations are coupled.** The [881-cell return](nine-region-motion.md) used only pitch. A spatial comparison needs a full lower inertia tensor in the same body axes. Upper-body mass distribution and actual packing remain unresolved.

[Tensors and principal moments](../project/nine-region-tensor.json) · [Calculation](../scripts/nine_region_tensor.py) · [Independent checks](../scripts/test_nine_region_tensor.py)

## Lower moments at the frozen mass split

All inertia entries below are in kg m² about the updated lower centre of mass. Each row gives the sorted principal moments and the signed yz **matrix entry** in the local body axes. Reflection across x cancels xy and xz. Pitch around x remains the first principal axis. Both archived time steps agree at the precision shown.

| Drawing and wearer | Cells per side | Pitch | Second principal | Third principal | Local yz |
| --- | ---: | ---: | ---: | ---: | ---: |
| Short, 60 kg | 881 | 3.718090 | 6.661312 | 6.717384 | −0.001386 |
| Short, 60 kg | 725 | 3.718747 | 6.664660 | 6.720305 | −0.001258 |
| Tall, 120 kg | 881 | 6.521716 | 11.646298 | 11.755706 | +0.000775 |
| Tall, 120 kg | 725 | 6.522394 | 11.649724 | 11.758711 | +0.000938 |

The [original update](nine-region-mass.md) kept the two transverse radii of gyration fixed. The [body model](../scripts/nine_weighted_cases.py) multiplied their squares by a larger mass. In the original 881-cell case that gave yy and zz of 6.721582 and 6.787887 for the short model. Uniform distribution gives 6.661347 and 6.717350. For the tall model those entries change from 11.699117 and 11.819232 to 11.646304 and 11.755701. The [725-cell comparison](nine-trim-mass.md) remains a separate sensitivity.

## What the calculation assumes

Start from the archived 10 m lower diagonal inertia and move it to the fixed hinge. Remove the stored portion of the original point mass, leaving the active share at its previous centre. Add the stored portion and 0.93 kg empty pair uniformly across both sides, including each cube's internal inertia. Transform the drawing from the flat pose to local body axes and recalculate the inertia about the new centre. The archive's `lowerLocalM` points from hinge to centre, opposite the native `lowerCentre` vector.

The [earlier inventory reduction](nine-stock-moments.md) also retained only diagonal entries. An alternative calculation starts from the original 50 m diagonal, removes 3.28 kg at the original point and applies the same storage transfer. This adds +0.000197 kg m² to yz on the short model and +0.000062 kg m² on the tall one. The diagonals stay unchanged. These alternatives depend on which earlier diagonal is taken as exact. Neither recovers products of inertia omitted before that baseline.

The [planar calculation](../scripts/timed_floor.py) uses only the first entry. The [native spatial solver](../simulation/src/odm_sim/stage08a_multibody_3d.py) treats all three local axes as principal axes. Substituting the three principal values while retaining the original axes would discard the coupling. A comparison in the existing axes should use the full `localKgM2` matrix and its inverse consistently. All calculated principal moments are positive and obey the inertia triangle inequalities. No dynamics were run.

Run `python -B -m scripts.nine_region_tensor --output tmp/region-tensor-repeat.json` with a fresh path and `python -B -m unittest scripts.test_nine_region_tensor`.
