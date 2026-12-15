# Does moving the box between grid lines recover the missing space?

**No single axis-aligned rectangular box with a shared position and dimensions can hold the nominal 4.239 L inside the sampled chest region.** Even allowing any aspect ratio and fractional placement, its volume is at most 3.768 L. This is an upper bound. A clear box of that size has not been demonstrated.

[Recorded masks and bounds](../project/nine-map-bound.json) | [Calculation](../scripts/nine_map_bound.py) | [Independent check](../scripts/test_nine_map_bound.py)

## Which samples change the answer?

Every row requires the same local box relative to the drawing's chest on all three body shapes. The [first field](nine-sweep-map.md) covers 122 samples. The [additional motion groups](../project/nine-map-transfer.json) bring the total to 730 samples. The volume limits allow partial cells at every outside face.

| Whole field grid | Exclusions | First 122 | All 730 |
| --- | --- | ---: | ---: |
| 16 by 12 by 8 | Body, harness, gear and possible containment | 7.535 L | 7.535 L |
| 16 by 12 by 8 | Same without possible containment | 7.535 L | 7.535 L |
| 32 by 24 by 16 | Body, harness, gear and possible containment | 3.768 L | 3.768 L |
| 32 by 24 by 16 | Same without possible containment | 4.533 L | 3.768 L |
| 32 by 24 by 16 | Original body triangles alone | 4.533 L | 3.768 L |

For the combined samples, either body mesh alone yields the same fine-grid upper bound. We can drop every uncertain interior cell, added tube end, primary harness surface and equipment box and still rule out the nominal volume. This conclusion depends on retaining the sampled movements. The first 122 body samples alone give an inconclusive bound for arbitrary proportions.

## Why the bound covers fractional positions

The fine grid subdivides each coarse cell into eight. A nominal cube spans 12 fine cells per axis, so its volume equals 1,728 fine cells. We replayed the same poses and checked that the fine cells with surface or equipment hits reproduce exactly the earlier parent masks.

For a box of any dimensions, every grid cell lying wholly inside it must lack a recorded intersection. Partial cells around the boundary may be clear even when a different corner of that cell is occupied. We therefore give the candidate the benefit of every partial cell.

1. If the box contains no full grid interval along one axis, it spans less than two cells on that axis. Even granting the entire extent of the other two axes gives at most 32 times 24 times 2, or 1,536 cell volumes.
2. Otherwise, the wholly contained cells form a rectangular block. For every clear block we allow one additional layer on each face, clipped to the field boundary. The box cannot extend farther without containing another full cell. For each pair of vertical and depth intervals the solver checks maximal horizontal runs, since extending a clear run cannot decrease this allowance.

The larger bound across these cases is 1,536 fine cell volumes. An independent enumeration starts with outer intervals and checks only their mandatory interior cells. It recovers the same bound from the 9,109 cells that contain an original body triangle intersection on at least one mesh. For the earlier fixed proportions, translation also fails a simpler test. The compact cube would contain an 11 by 11 by 11 clear core and the wide box a 23 by 11 by 5 core. Neither exists.

The result is confined to this one torso-relative field, the three synthetic drawing geometries and the recorded surface samples. It leaves rotations, other regions, different positions per wearer, split volumes, flexible shapes, continuous movement and actual installation unresolved. It does not validate a physical design.

## Repeat with fresh output paths

The calculation reuses the raw transfer batches. The first command generates them if needed. The replay requires the same verified local pose data.

```powershell
$env:PYTHONPATH='tmp/pose-study'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_map_transfer --folder tmp/transfer-repeat
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_map_bound --folder tmp/bound-repeat
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_map_bound --folder tmp/bound-repeat --transfer-folder tmp/transfer-repeat --output tmp/bound-repeat.json
python -B -m unittest scripts.test_nine_map_bound
```
