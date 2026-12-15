# What fits in the space left around the hips?

**We carried one irregular region of 2.161 L per side into the mass comparison.** It has the same shape and position on the three reference drawings. It leaves enough nominal volume for the 10 m comparisons. Even the smallest of the three original 32 m catalogue estimates needs 3.518 L per side. The 10 m model covers the preattached half-metre trip only.

[Rotate the drawing](http://127.0.0.1:8765/#turn-view) | [Saved cells](../project/nine-region.json) | [Calculation](../scripts/nine_region.py) | [Independent checks](../scripts/test_nine_region.py)

## Why the estimate changed

The [earlier field](nine-free-frames.md) treated every cell inside rectangular bounds as potentially occupied. The [direct check](nine-direct-field.md) found that 329 of the 3,244 uncertain cells were inside at least one modelled body part. It released 2,915 cells. The released cells connect to the larger region that [the earlier adjacency test](nine-exterior.md) identified. The remaining interior exclusions make no difference to the largest connected region at these settings.

Each row below requires all three drawings, both meshes and all 7,910 retained frames plus two synthetic poses. Per-side volumes use a common shape reflected across the body. A cell connects through a shared face only. The test removes a boundary layer from the complete field before requiring symmetry.

| Boundary check | Earlier rectangular bounds | Direct interior check |
| --- | ---: | ---: |
| No layer removed | 1.011 L | 5.217 L |
| Six neighbours, ignore outside the grid | 0.471 L | 3.777 L |
| **Six neighbours, exclude the outer layer too** | **0.147 L** | **2.161 L** |
| 26 neighbours, ignore outside the grid | 0.353 L | 2.934 L |
| 26 neighbours, exclude the outer layer too | 0.101 L | 1.592 L |

We chose the six-face check with the outer layer excluded before the direct results arrived. This avoids assuming space beyond the field. The cells are about 13.49 mm wide. The comparison tests sensitivity to the grid. It cannot establish a manufacturing allowance or actual clearance.

## What the shape represents

The 881 cells on each side form one connected region per side. The two halves meet in the middle. [The probe comparison](nine-region-access.md) checks whether narrow extensions overstate the space available to larger objects. The model contains no enclosure walls, dividers, opening or moving contents. Catalogue estimates do not demonstrate packing.

The [mass comparison](nine-region-mass.md) spreads the stored mass and enclosure estimate across the entire region. The stored amount is frozen at the 22-second value. The [original runs](nine-region-scope.md) stored about 82 g more at peak. A [separate survey](nine-region-transfer.md) checks the same region on different drawings. Neither a single performer nor this grid establishes adjustability when putting the system on.

Reproduce with `python -B -m scripts.nine_region --output tmp/region-repeat.json` using a fresh path. Run `python -B -m unittest scripts.test_nine_region` for an independent reconstruction.
