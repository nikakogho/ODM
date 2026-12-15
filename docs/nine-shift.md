# Does height or depth matter more?

**Moving all nine boxes 10 mm farther back was the only tested change that removed every crossing in this comparison.** Hold that translation fixed for both layouts during the next replay. This costs another 10 mm of rear projection. The smaller 5 mm rear shift remains a comparison if projection becomes limiting.

[Dashboard](http://127.0.0.1:8765/#overview) · [Counts by mesh, waist estimate and surface](../project/nine-shift.json) · [Starting layouts](nine-boxes.md)

## Why five moments produced 18 affected drawings

The [first recording](nine-clip.md) had nine drawings where both estimates of waist movement and both surface meshes showed equipment intersections. They occurred at five instants. Replaying those instants on all 13 virtual body shapes gave 65 drawings, including another nine flagged only by the three-marker estimate. We kept those less certain failures visible. We also tested standing and 16 reference poses on every shape, giving a separate 221 drawings.

| Whole layout movement | All four checks agree on a crossing, of 65 | At least one flags a crossing, of 65 | Reference poses flagged by either mesh, of 221 |
| --- | ---: | ---: | ---: |
| Unchanged | 9 | 18 | 1 |
| Up 5 mm | 1 | 18 | 1 |
| Back 5 mm | 0 | 4 | 0 |
| Up 10 mm | 0 | 13 | 0 |
| Back 10 mm | 0 | 0 | 0 |

Flat and Stack produced the same counts. Moving up 10 mm and back 5 mm both look clear if we require unanimous agreement. The three-marker estimate still found 13 and four conflicts respectively on each mesh. No change introduced a new crossing between a box and a surface in any individual check. All conflicts here involved the harness.

## What moves with the boxes?

We kept each shape’s standing setting, the lower thigh bands, the chest seam, box sizes and relative gaps fixed. The shifts are in torso coordinates. Moving up raises the centre of the nine boxes by the same distance. Moving back translates their centre rearward by the same distance. That applies to both mass estimates, 19.30 and 24.30 kg. Neither includes the frame, rollers, line or harness.

| Rear edge behind torso origin across shapes | Original | Back 10 mm |
| --- | ---: | ---: |
| Flat | 210–245 mm | 220–255 mm |
| Stack | 267.9–302.9 mm | 277.9–312.9 mm |

No mass or component price changed in this drawing comparison. The weight, space and cost of supporting these placements remain open. We have no result here for loaded balance, internal harness crossings, spaces between frames, surface thickness or physical fit.

## Next check

Keep the 10 mm rear shift and zero height change fixed. Recheck the original conflicts across [both recordings](nine-second.md) before counting new crossings elsewhere. Keep the two waist estimates separate wherever available. The same recordings informed the choice, so a successful replay would be a regression check only. These unoccupied simulations cannot authorise human use.

## Reproduce

Use the same Node and Python environment as the [first recording](nine-clip.md) with access to the pinned motion source. The [driver](../scripts/nine_shift.py) checks the original nine persistent cases by shape, timing summary and surface counts, plus the reference left turn, before reporting the shifts. The [geometry code](../scripts/nine_shift.js) moves both arrangements as rigid groups.

```sh
python -B -m scripts.nine_shift --output tmp/nine-shift-check.json
python -B -m unittest scripts.test_nine_shift
node --test scripts/test_nine_shift.js
```
