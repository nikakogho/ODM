# Would a separate adjustment for each drawing solve the space problem?

**The short drawing alone rules out a single rectangular 4.24 L box aligned with the chest grid.** Its upper bound is 3.768 L even if the other bodies need completely different placements. That figure allows arbitrary dimensions and offsets inside the mapped region. It is a ceiling, not verified storage capacity.

[Calculation](../scripts/nine_map_adjust.py) | [Results](../project/nine-map-adjust.json) | [Shared bound](nine-map-bound.md) | [Sample selection](nine-map-transfer.md)

## Give each drawing its own position and proportions

We kept the same 730 samples and 32 by 24 by 16 field, then separated the exclusions by drawing. For the most generous comparison, only intersections with the original body triangles remove cells. We ignore harness, equipment, added end caps and possible containment. The second column reports the largest whole-cell block under this generous rule. The third allows fractional positions and dimensions using the [outer cell bound](nine-map-bound.md).

| Drawing | Largest whole-cell block | Upper bound allowing partial cells | Can we exclude 4.24 L from body surfaces alone? |
| --- | ---: | ---: | --- |
| Short | 2.266 L | 3.768 L | Yes |
| Middle | 3.532 L | 5.100 L | Unresolved |
| Tall | 4.172 L | 5.936 L | Unresolved |
| One shared placement | 2.266 L | 3.768 L | Yes |

The upper bounds leave middle and tall unresolved. Restoring the conservative guard produces smaller whole-cell spaces, including 0.559 L for a shared block. That result can vary with cell size because the guard excludes entire cells that might be inside body parts. The rejection on the short drawing does not depend on that assumption. [Standing balance](nine-sweep-balance.md) alone would have accepted the full region at the modeled reserve mass.

This comparison assumes a chest-relative box with faces parallel to the field. Other orientations, irregular volumes, split layouts and other regions remain open. It also leaves the mechanism of adjustment and actual fit unknown. The modeled inventory remains provisional.

## Reproduce

Generate the refined recordings from [the shared comparison](nine-map-bound.md#repeat-with-fresh-output-paths), then use a fresh output path. The report checks the original pose batches, source hashes, drawing origins, both mesh resolutions and the exact shared masks.

```powershell
$env:PYTHONPATH='tmp/pose-study'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_map_adjust --folder tmp/bound-repeat --output tmp/map-adjust-repeat.json
python -B -m unittest scripts.test_nine_map_adjust
```
