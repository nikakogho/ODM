# What changes when the stored line follows the shared region?

**Both empty-pair mass estimates pass the reverse static check on both drawings.** The lighter pair reduces the short drawing's standing heel margin from 4.029 to 2.786 mm. The tall margin falls from 24.142 to 23.330 mm. Use the lighter pair for the next virtual comparison. Both pass the same volume screen and the heavier assumption leaves less standing margin.

[Static archive](../project/nine-region-mass.json) · [Cell region](../project/nine-region.json) · [Calculation](../scripts/nine_region_mass.py) · [Independent checks](../scripts/test_nine_region_mass.py)

The lower segment moves rearward as mass shifts behind the hinge. Both solver steps give the figures below to the precision shown. Pitch inertia is measured about the updated lower centre. The two original static controls reproduced before the comparison.

| Drawing and wearer | Empty pair, kg | Lower centre shift rearward, mm | Heel margin, mm | Lower pitch inertia, kg m² |
| --- | ---: | ---: | ---: | ---: |
| Short, 60 kg | 0.93 | 3.633 | 2.786 | 3.7181 |
| Short, 60 kg | 1.47 | 5.180 | 2.306 | 3.7304 |
| Tall, 120 kg | 0.93 | 2.042 | 23.330 | 6.5217 |
| Tall, 120 kg | 1.47 | 2.903 | 23.014 | 6.5339 |

All eight reverse checks retained stationary contact at 99.5% line support. At the same share on the outward path, **all eight slid and failed the stationary contact check**. The model uses the reverse reading as its return reference. This static comparison cannot establish how a moving return behaves.

## Matching the mass to the stored volume

The [short 60 kg](nine-short-stock.md) and [tall 120 kg](nine-stock-motion.md) simulations already carry 27.2315 kg of equipment, including the entire 0.820 kg virtual line inventory. Both are 10 m comparisons. The empty-pair estimates come from the same [catalogue examples](nine-split-budget.md) as their volume ratios. Adding the full mass once puts equipment at 28.1615 kg for BUCKET 15 and 28.7015 kg for BUCKET 30. These masses have no allowance for additional mounting hardware.

The screen uses the [earlier peak demand](nine-free-shape.md) at 10 m, which covers the inventory extrema in all four original runs. BUCKET 15 needs at least 338 cells per side and BUCKET 30 needs 265. The direct interior check leaves **881 cells or 2.161 L per side** after excluding one face-neighbour layer and the field edges. Their shared vertical and fore-aft centre lies 272.418 drawing mm below and 137.135 mm behind the hinge. These comparisons extrapolate from catalogue capacities. Neither an installed enclosure nor a packing arrangement has been demonstrated.

## How the mass moves

At 22 seconds, the original short run has 294.91 g stored and the tall run has 325.50 g stored. The calculation keeps the two solver steps separate. It removes that stored share from the lower centre used before adding the frame, leaving the active share in place. It redistributes the stored share and added pair mass uniformly over the entire mirrored region. Both time steps use the same geometry.

Each cell contributes its squared distance from the region centre in the vertical and fore-aft directions, plus one sixth of the squared cell edge for the mass within the cube. The model updates pitch inertia about the hinge and then recentres it on the new lower centre of mass. The upper body, all joint-relative attachment coordinates and the other two inertia entries stay fixed. Only sagittal motion is represented. Independent checks integrate the same volume with two quadrature points per axis.

The [original runs](nine-region-scope.md) stored about 82 g more at peak than at 22 seconds. Freezing the distribution isolates one comparison. It misses movement of the contents and cannot predict peak storage on a different trajectory. The grid margin is a drawing sensitivity. No human suitability, adjustment, installed mass or loaded motion follows from the static calculation.

Run in the contact environment with a fresh output path.

```powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_region_mass --output tmp/region-mass-repeat.json
.venv-contact-dev/Scripts/python.exe -B -m unittest scripts.test_nine_region_mass
```
