# What does an edge-to-edge chest join change during entry?

**The shared edge removed detected chest crossings in all 256 virtual replays.** It also reduced the largest edge change in drawing millimetres in 254 replays. The percentage change increased in every replay. The starting lengths explain why those measures disagree.

[Compare movements on the dashboard](http://127.0.0.1:8765/#overview) · [Aggregate results](../project/chest-entry.json) · [Earlier join comparison](chest-rim.md)

## Isolate the join

We used the [same 64 survey drawings](panel-pilot.md) and the four [entry motions](panel-range.md). Each movement starts in a tilted stance and lasts three seconds. The simulation assumes 30 kg of carried equipment in addition to the wearer. At each mass only sole geometry changes in the motion model.

The **overlap** keeps the original panel ends. **Resampling** changes the chest mesh while keeping those same panels. **Direct** connects the existing waist points to matching points along the lower edge of the resampled chest band. The calculation checked the waist matches and all 20 Direct chest points at every pose. The largest mismatch was zero.

| Wearer | Sole | Overlap crossings | Resampled crossings | Direct crossings | Worst change, overlap → Direct | Worst percentage, overlap → Direct |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 60 kg | Short | 36 | 37 | 0 | 3.161 → 3.045 mm | 11.18% → 13.51% |
| 60 kg | Long | 36 | 37 | 0 | 3.179 → 3.062 mm | 11.25% → 13.59% |
| 120 kg | Short | 50 | 52 | 0 | 5.892 → 5.668 mm | 20.93% → 25.28% |
| 120 kg | Long | 50 | 52 | 0 | 5.869 → 5.646 mm | 20.85% → 25.18% |

Crossings count drawings out of 64 with at least one panel crossing the chest band beyond its final row of triangles. Across the four motions this happened on 50 distinct drawings for the original mesh and 52 for the resampled mesh. Even including the final row, Direct had zero. No upper panel crossed the belt in this sample. The [earlier right-step failures](chest-rim.md) still stand.

## Why the percentages rise

We froze each version’s own upright lengths and measured the absolute change in each of 560 upper-panel edges. For the percentage we divided by that edge’s upright length. Resampling alone kept every length unchanged. Direct shortens the route to the chest, so even a smaller change can be a larger share of the starting length. The two peak measures can come from different edges or drawings.

As a check, we kept each version’s own change in millimetres but used the original upright edge as the divisor for both. The overall peaks then differed by less than 0.004 percentage points in each motion. Individual comparisons still differed. Direct had the smaller peak with this common divisor on 96 of 256 replays and the larger on 160. The two increases in raw millimetres both occurred at 60 kg and were below 0.0005 drawing mm.

## Decision and limits

The [full-body comparison](chest-turn.md) checks the shared edge through a step and turn. The earlier right step exposed belt crossings that a symmetric torso tilt can miss. Preserve the overlapping version as a control.

This comparison redraws each pose with prescribed ends. It leaves the [resized free ends](panel-chest.md) unresolved. There are 121 samples per replay, 25 ms apart. The 30,976 moving samples per version include repeated movements of the same drawings. They cannot establish continuous clearance, material strain, human fit or load capacity. Body, shoulder and equipment crossings were outside this check.

## Reproduce

The [driver](../scripts/chest_entry.py) checks standing counts against the two original-panel controls from the previous study. The [geometry calculation](../scripts/chest_entry.js) checks the combined mesh against separate panels at standing and at both ends of each replay. Use Node and the simulation environment. The full replay reads the pinned survey in memory, requires network access and writes only aggregates to a fresh destination.

```sh
python -B -m scripts.chest_entry --output tmp/check-chest-entry.json
python -B -m unittest scripts.test_chest_entry
node --test scripts/test_chest_entry.js
```
