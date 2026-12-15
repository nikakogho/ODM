# Do narrow connections account for most of the region? (#636)

**No.** A moving cube two cells wide can cover 752 of 881 cells on one side in a single connected group. Of the other 129 cells, 121 never fit within a valid placement of that cube. Only eight belong exclusively to another group. The main loss here is shallow or narrow space, with little lost solely to disconnected paths.

[Shared region](../project/nine-region.json) · [Results](../project/nine-region-access.json) · [Calculation](../scripts/nine_region_access.py) · [Independent checks](../scripts/test_nine_region_access.py)

## Change the size of the test cube

We kept the earlier one-layer margin. Each cube stays inside the same half of the field and can shift one cell along one axis at a time. Every cell of the cube must stay inside the region. For each connected group of valid positions we counted the union of covered cells once, including overlapping placements. The largest union is shown below.

| Cube edge in cells | Edge mm | Groups | Largest union per side | Volume mL | Faces touching its mirror |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 13.49 | 1 | 881 | 2,161 | 21 |
| 2 | 26.97 | 2 | 752 | 1,845 | 0 |
| 3 | 40.46 | 1 | 639 | 1,567 | 0 |
| 4 | 53.95 | 1 | 492 | 1,207 | 0 |
| 5 | 67.43 | 0 | 0 | 0 | 0 |

Across the [two 10 m controls](nine-region-scope.md), the largest projected volumes are 828.27 and 648.21 mL per side under the two catalogue ratios. These round up to 338 and 265 cells. At four cells wide, the largest union exceeds those counts by 154 and 227 cells. At five, there is no valid starting position. We did not test a path in from outside. A volume swept by a moving cube cannot establish that a real package can occupy or be filled through it.

## Implication for the mass comparison

At the first reduction, from one to two cells, the left union's uniform centroid shifts **20.11 mm left, 2.89 mm down and 1.30 mm forward**. The right shift mirrors the lateral component. Combining equal masses cancels only that lateral change. The two largest unions also lose their shared faces at the midplane. Any motion result using the full region retains its original distribution. A smaller subset would need its own mass and inertia calculation.
