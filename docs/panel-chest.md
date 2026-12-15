# Do the upper panels reach the chest band?

**All 20 tips reached the band’s height on all 64 upright drawings with separate width and length settings.** Even so, the farthest tip lay 5.80 drawing mm from the surface. The height check alone cannot tell us whether the panel and band meet.

[Compare both meshes](http://127.0.0.1:8765/#overview) · [Aggregate results](../project/panel-chest.json) · [Earlier chest joins](chest-rim.md)

## Three questions about the same panels

We rebuilt the [64 survey drawings](panel-pilot.md) with the original panels and both settings matched at the waist. Each upper panel has five points along its free top edge. The table covers four panels per drawing with the standard chest mesh.

| Panel | All tips in height range | Median farthest tip | Farthest tip overall | Any crossing | Crossing beyond final row |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original | 64 | 0.85 mm | 0.96 mm | 64 | 26 |
| One scale | 61 | 1.81 mm | 8.51 mm | 55 | 30 |
| Width and length | 64 | 1.61 mm | 5.80 mm | 60 | 31 |

- **Height** compares each tip with the top and bottom edges of the chest band in that direction from the upright spine. No tip fell below the lower edge. With one scale, all 20 tips on each of three drawings overshot the top, by up to 6.34 mm. With separate settings the smallest height margins were 15.48 mm above the bottom and 6.27 mm below the top.
- **Distance** measures the shortest three-dimensional distance from each tip to any band triangle. We took the largest of the 20 distances on each drawing. Compared with one scale, separate settings reduced that maximum on 35 drawings and increased it on 29. The distance is unsigned.
- **Crossings** count drawings where a panel passes through the chest mesh. The [earlier convention](chest-rim.md) reports crossings beyond the final row of panel triangles separately. Switching from one scale to separate settings added nine such drawings and removed eight. Among the 256 panels with separate settings, 16 had no detected crossing. All five tips of each of those 16 sat radially outside the band. Absence of a crossing does not prove contact.

## How much does the chest mesh matter?

We repeated the checks on the [resampled chest band](../desk/chest-rim.js), holding every panel vertex fixed. This version places band vertices at the original panel angles, which can favour the original tips. It left all three height counts unchanged.

| Panel | Farthest tip overall | Crossing beyond final row | Drawings that changed crossing result |
| --- | ---: | ---: | ---: |
| Original | 0.61 mm | 29 | 3 |
| One scale | 7.98 mm | 32 | 2 |
| Width and length | 5.34 mm | 32 | 1 |

The two settings still gave the smaller overall maximum. Their worst distance on an individual drawing changed by up to 0.89 mm when we resampled. These measurements describe zero-thickness virtual surfaces. We tested the five tip vertices per panel for height and distance and the complete panel triangles for crossings. We have no physical tolerance, attachment model or observed motion of a free upper edge.

**Next comparison.** Check the existing edge-to-edge Direct join during the same four entry motions. Compare against both versions of the overlap and track belt crossings and changes in edge lengths separately.

## Reproduce

The [calculation](../scripts/panel_chest.py) checks the reconstructed targets against every pilot edge. A horizontal ray through each tip independently checks the rim-height classification. The [crossing check](../scripts/panel_chest.js) verifies both original-panel controls against the earlier inspection code. All 64 drawings completed and only aggregate results were saved.

Use Node and the simulation environment. The full calculation reads the pinned survey in memory and requires network access. Use a fresh output path.

```sh
python -B -m scripts.panel_chest --output tmp/check-panel-chest.json
python -B -m unittest scripts.test_panel_chest
```
