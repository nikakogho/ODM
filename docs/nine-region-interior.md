# Did the body fill the flagged cells?

**102 of 128 drawings cleared the unchanged region on all ten poses.** The [earlier transfer](nine-region-transfer.md) found 26 drawings with surface conflicts and left the other 102 undecided because a body part's bounding box covered at least one cell. The direct test resolved every one of those flags. All 26 surface conflicts remain.

| Group | Drawings | Surface conflicts | Additional interiors | Unresolved | Clear on all ten |
| --- | ---: | ---: | ---: | ---: | ---: |
| Survey | 128 | 26 | 0 | 0 | 102 |
| Earlier joint passes within that survey | 108 | 20 | 0 | 0 | 88 |
| Separate reference drawings | 3 | 0 | 0 | 0 | 3 |

The earlier joint passes are a subset of the survey. Even among those 108, the same region fails on 20 drawings. The 88 clear cases apply only to these poses. Testing the remaining motion frames could reduce that count.

## What changed

The [fixed region](nine-region.md) still has 881 cells per side, about 2.161 litres each. We kept its location, both mesh resolutions and the earlier synthetic standing pose, two hand-contact frames and seven thigh-band frames. No cells moved or changed shape. We did not retest a surrounding layer of cells on the survey drawings.

The [replay](../scripts/nine_region_interior.py) reads the original private masks. Whenever either mesh marked a surface or equipment conflict, that pose already failed. Otherwise we revisited every cell flagged for possible containment on each mesh. The [direct check](nine-direct-field.md) closes each body part with end caps and requires two usable crossing counts to agree on the side of the surface. Repeated queries across body parts can refer to the same cell.

Across 2,218 drawing, pose and mesh combinations with flags, we tested 237,437 cell instances. All 239,413 eligible body-part queries returned outside. We retain any interior finding even on one mesh. An interior in the same cell and pose on both meshes counts as confirmed. Ambiguity without another recorded exclusion would remain unresolved. At drawing level, surface conflicts take precedence over all other results.

The [aggregate results](../project/nine-region-interior.json) preserve the original flags and the direct outcomes for each pose and group. Measurements here describe simulated geometry. They cannot establish packing, access, weight coverage, adjustment at donning, loaded motion or physical fit.

## Reproduce

The [tests](../scripts/test_nine_region_interior.py) run offline. To repeat the direct check, use the existing private [transfer batches](nine-region-transfer.md#reproduction), original turn records, survey inputs and motion environment. Choose a fresh output path. Only aggregate counts go into the report.

```powershell
python -B -m unittest scripts.test_nine_region_interior
$env:PYTHONPATH='tmp/pose-study'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_region_interior --folder tmp/transfer-634 --turns tmp/turn-531 --output tmp/region-interior-repeat.json
```
