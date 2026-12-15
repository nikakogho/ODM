# Where the equipment sits during a turn

[Open the model](http://127.0.0.1:8765/#turn-view) and choose the short, middle or tall drawing. Select Standing, Left turn, Right turn or Reach. The storage menu compares five pelvis positions and one chest position. Use Rotate view to look around the body. Hide the equipment to see the back of the harness. The camera angle does not change the simulated pose or the counts.

The blue surfaces show the harness. Orange highlights the curved right hip panel. The left panel retains its original shape. The nine teal boxes represent space set aside for the carried equipment. All three synthetic profiles use the revised row order (LBD) and the 10 mm shift. The short and middle drawings use a 155 mm rear plane. The tall drawing uses 160 mm. These settings match the [named profile check](nine-profile-link.md). The nine boxes exclude [line storage](nine-volume.md). The [comparison](nine-turn-joint.md) covers a separate set of 128 drawings.

The purple box starts at the chest. Select Both sides to see the red blocks from the [side storage comparison](nine-reserve.md). They represent the same total volume on every drawing. Toggle Show storage test to remove them. The [overlay exporter](../scripts/nine_reserve_view.py) matches the original mesh coordinates and checks that adding the two volumes leaves every earlier surface unchanged. The [standing sensitivity](nine-reserve-moment.md) moves part of the existing line allowance to the same centres.

## How the poses were chosen

The [exporter](../scripts/nine_turn_view.py) uses the [same panel and pose code](../scripts/nine_turn_pair_cases.py) as the turn checks. Within each turn direction it chooses the scheduled sample with the greatest absolute horizontal rotation of the torso's right vector. In recording 01_04 those samples have zero-based indices 24 on the left and 21 on the right within their respective schedules. Their angles differ. The display uses a grid size of 28. The [geometry study](nine-turn-pair.md) also uses finer meshes.

Reach shows a fourth static snapshot, frame 636 in recording 01_04. The [hand comparison](nine-location-link.md) explains why that pose was selected. The model cannot show what happens between poses, whether material stretches or presses into the body, or how the equipment behaves under load. Box colours identify parts and do not signal a pass. The drawing gives no evidence of strength or suitability for human use.

## Reproduce

With Node.js and Python available, run from the repository root, using a fresh output path. The exporter checks box sizes, mesh geometry, joins and rendered silhouettes. Compare the result with [the dashboard data](../project/nine-turn-view.json).

```powershell
python -B -m scripts.nine_turn_view --output tmp/repeat-view.json
python -B -m scripts.nine_named_views --output tmp/repeat-named-views.json
python -B -m scripts.nine_reserve_view --output tmp/repeat-reserve-view.json
python -B -m unittest desk.test_server.DeskTests.test_turn_view desk.test_server.DeskTests.test_named_views desk.test_server.DeskTests.test_reserve_view
```
