# Did any of the earlier crossings remain?

**The fixed 10 mm rear shift cleared every one of the 292 previously affected drawings in both layouts.** This answers what happened to the old conflicts. There are still 102,538 previously clear drawings where a new conflict might appear.

[Dashboard](http://127.0.0.1:8765/#overview) · [Results by layout, mesh and marker estimate](../project/nine-recheck.json) · [Why 10 mm?](nine-shift.md)

## Which cases were replayed?

One drawing means one synthetic shape at one instant of a recording. Include it if *any* layout, waist estimate or mesh originally flagged a crossing. Recheck **both** layouts on both meshes under every available waist estimate. Count a drawing only once, even if it fails several checks.

| Group | Complete instants | Drawings | Earlier flags | Still flagged | Previously clear, next to check |
| --- | ---: | ---: | ---: | ---: | ---: |
| First recording, two waist estimates | 3,224 | 41,912 | 165 | 0 | 41,747 |
| First, three markers only | 504 | 6,552 | 0 | — | 6,552 |
| Second, three markers only | 4,182 | 54,366 | 127 | 0 | 54,239 |
| Total | 7,910 | 102,830 | 292 | 0 | 102,538 |

In the [first recording](nine-clip.md), three waist markers gave 154 crossings and four markers gave 20. Nine overlapped, leaving 165 distinct drawings across 119 instants. The [second recording](nine-second.md) added 127 drawings at 73 instants. Both meshes and both layouts agreed on those counts. Excluded from both columns are 618 and 116 incomplete instants respectively.

## What changed?

We reproduced the five selected moments and the left turn from the [earlier comparison](nine-shift.md). For every previously flagged drawing, we recovered the exact original box and surface results before comparing the frozen alternative. Each shape kept its own upright adjustment. We moved all nine boxes 10 mm farther behind the torso without changing height, spacing or any harness surface. No box crossed a modelled body or harness surface on that subset after the shift.

The remaining check is to replay the same shift through each complete recording and count any newly affected drawings. This cannot validate the choice independently. Both clips come from one performer. The boxes exclude the frame, rollers, line and the thickness of the harness. A better crossing count cannot establish balance, real fit or human safety.

## Reproduce

The [driver](../scripts/nine_recheck.py) uses the same environment as the two recording studies. It verifies local checkpoints against their source and input hashes. On a fresh machine, generate the [first](nine-clip.md) and [second](nine-second.md) results in separate runs to populate those checkpoints. Use fresh output paths.

```sh
python -B -m scripts.nine_recheck --output tmp/nine-recheck-check.json
python -B -m unittest scripts.test_nine_recheck
```
