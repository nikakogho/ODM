# How much space survives a uniform inward allowance?

**The trimmed region drops below the 10 m catalogue projection at an inward allowance of about 6.26 mm.** At 6 mm the model has just 34 mL to spare per side. At half a grid cell it falls 60 mL short. This is a conditional exclusion. Neither the required allowance nor the actual packed volume is known.

[Geometry calculation](../scripts/nine_trim_space.py) · [Saved comparison](../project/nine-trim-space.json) · [Independent checks](../scripts/test_nine_trim_space.py)

## What the comparison means

The [725-cell region](nine-region-trim.md) supplies the outer boundary for one side. For each trial allowance, keep only points at least that far from the exterior in ordinary three-dimensional distance. Include the dividing plane wherever the two sides touch. This tests a hypothetical loss of interior space. It is separate from the clearance between the region and the drawing.

The [mass comparison](nine-trim-mass.md) uses 0.93 kg for the empty pair. The matching [BUCKET 15 estimate](nine-packspace.md) scales a 15 L label for 45 m of line to the stored share of the 10 m comparison. The archived projection is 828.35 mL per side, equivalent to 338 whole cells after rounding up. We compare with the unrounded litres. The manufacturer data do not establish packing in this shape.

| Inward allowance | Original 881 cells, mL | Trimmed 725 cells, mL | Trimmed minus estimate, mL |
| ---: | ---: | ---: | ---: |
| 0 mm | 2,161 | 1,778 | +950 |
| 2 mm | 1,787 | 1,439 | +611 |
| 4 mm | 1,448 | 1,134 | +306 |
| 5.5 mm | 1,217 | 927 | +99 |
| 6 mm | 1,145 | 862 | +34 |
| Half a cell, 6.743 mm | 1,040 | 769 | −60 |

The 5.5 mm row also has a separate geometric interpretation. A single sphere of the [nominal line diameter](nine-volume.md) can move between all cell centres through shared faces. In that interpretation the 927 mL measures possible sphere-centre locations. It cannot be counted as packed volume. The nominal radius supplies no wall thickness or bend radius.

Retain the 338-cell figure only as a sensitivity case. A projection that requires the entire 828.35 mL inside a uniform 6.264 mm exclusion already fails. A smaller exclusion leaves open the effects of changing bend direction, self-contact, access, usable openings and wall shape. The calculation supplies no loading or packing method and gives no evidence of physical suitability.

## How the volume is calculated

For a cell half-edge $h$ and offset $0\leq t\leq h$, divide each cell into eight octants. In each octant only the seven neighbouring cells at its outer corner can cut away positive volume. Split each coordinate into a near interval of width $t$ and a remaining interval of width $h-t$. With $k$ near coordinates, the uncut contribution is $t^k(h-t)^{3-k}$.

- A missing neighbour across any near face removes the entire contribution.
- Missing neighbours across two near coordinates remove quarter cylinders. For one, two or three intersecting exclusions the surviving fractions are $1-\pi/4$, $1-\pi/2+2/3$ and $1+\sqrt{2}-3\pi/4$. These follow by inclusion and exclusion. Two unit cylinders intersect in $\int_0^1(1-x^2)\,dx=2/3$ of the unit octant cube. For three, ordering the coordinates gives $6\int_0^{1/\sqrt 2} y(\sqrt{1-y^2}-y)\,dy=2-\sqrt 2$.
- A missing corner with three near coordinates removes an octant ball of fraction $\pi/6$. Any missing edge already covers that ball.

Summing these terms yields a cubic in the offset. The zero-offset volume matches the original cells. Its initial derivative equals the negative exposed area. The connected region stays connected below half a cell because every retained point can move toward its own cell centre without losing the required distance, and adjacent centres join across the face midpoint. At larger offsets the formula stops, but the available volume cannot increase.

Run `python -B -m scripts.nine_trim_space --output tmp/space667-repeat.json` with a fresh path and `python -B -m unittest scripts.test_nine_trim_space`. The tests include rectangular controls, a cut corner with a known volume, sampled distances for intersecting edges, connectivity and the archived crossing.
