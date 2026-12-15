# Can a change in height clear the front volume?

**Every one of the 20 controls clears standing and fails during turns on all three drawings.** The compact box that follows the torso at chest height has the fewest affected poses across the drawings. It misses the harness and existing equipment but intersects moving hands or forearms. The larger volume comparison was conditional on a clear result, so it was skipped.

[Recorded crossings](../project/nine-elevation.json) | [Calculation](../scripts/nine_elevation.py) | [Original frame comparison](nine-follow.md)

## Poses with at least one crossing

Each cell lists the short, middle and tall counts in that order, each out of 51 sampled poses. A crossing at either mesh resolution counts. The two frames describe how the same box moves with the drawing.

| Standing centre height | Pelvis compact | Pelvis wide | Torso compact | Torso wide |
| --- | --- | --- | --- | --- |
| Pelvis origin | 28 / 25 / 22 | 39 / 35 / 32 | 50 / 50 / 50 | 50 / 50 / 50 |
| Original | 35 / 32 / 32 | 37 / 36 / 36 | 27 / 33 / 33 | 30 / 33 / 33 |
| Between waist and chest | 49 / 43 / 40 | 50 / 44 / 40 | 7 / 4 / 2 | 13 / 7 / 3 |
| Chest | 50 / 50 / 50 | 50 / 50 / 50 | 3 / 2 / 2 | 7 / 3 / 2 |
| Shoulder | 46 / 46 / 43 | 46 / 48 / 48 | 5 / 4 / 2 | 5 / 2 / 1 |

At chest height the compact torso control intersects the left hand twice on every drawing. Both meshes flag indices 18 and 27 in the two turn directions, plus 36 on the short drawing. The only disagreement in affected pose indices across all controls occurs for the tall pelvis frame at the intermediate height. For each shape the finer mesh adds index 17 to the 39 poses on the coarser mesh.

## Controlled change

We chose the five heights before checking the results. Each 4.2386 L box translates as a whole along its own vertical axis. Its original centre height of 62 drawing units and the pelvis origin of zero use the same drawing scale as the [location comparison](nine-place.md). The three higher levels use the drawing's halfway point from waist to chest, chest landmark and shoulder landmark. Each standing pair coincides exactly. The original level reproduces the earlier pose sets and contact summaries at both resolutions.

The result rules out these specific rigid controls in the sampled geometry. The limbs, harness and nine existing boxes follow the original drawing. Clearances between samples, complete containment, realistic packing, physical support, load transfer and human use remain unresolved.

## Repeat with a fresh output path

```powershell
$env:PYTHONPATH='tmp/pose-study'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_elevation --output tmp/elevation-repeat.json
python -B -m unittest scripts.test_nine_elevation
```
