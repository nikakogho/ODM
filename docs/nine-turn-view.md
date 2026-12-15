# Where the equipment sits during a turn

[Open the model](http://127.0.0.1:8765/#turn-view) and select Standing, Left turn or Right turn. Use Rotate view to look around the body. Hide the equipment to see the back of the harness. The camera angle does not change the simulated pose or the counts.

The blue surfaces show the harness. Orange highlights the curved right hip panel. The left panel retains its original shape. The nine teal boxes represent space set aside for the carried equipment. The model uses the synthetic middle profile with the revised row order (LBD), the 10 mm shift and a 155 mm rear plane. It illustrates that arrangement on one body. The [comparison](nine-turn-joint.md) covers a separate set of 128 drawings.

## How the poses were chosen

The [exporter](../scripts/nine_turn_view.py) uses the [same panel and pose code](../scripts/nine_turn_pair_cases.py) as the turn checks. Within each turn direction it chooses the scheduled sample with the greatest absolute horizontal rotation of the torso's right vector. In recording 01_04 those samples have zero-based indices 24 on the left and 21 on the right within their respective schedules. Their angles differ. The display uses a grid size of 28. The [geometry study](nine-turn-pair.md) also uses finer meshes.

These are three static snapshots. The model cannot show what happens between poses, whether material stretches or presses into the body, or how the equipment behaves under load. Box colours identify parts and do not signal a pass. The drawing gives no evidence of strength or suitability for human use.

## Reproduce

With Node.js and Python available, run from the repository root, using a fresh output path. The exporter checks box sizes, mesh geometry, joins and rendered silhouettes. Compare the result with [the dashboard data](../project/nine-turn-view.json).

```powershell
python -B -m scripts.nine_turn_view --output tmp/repeat-view.json
python -B -m unittest desk.test_server.DeskTests.test_turn_view
```
