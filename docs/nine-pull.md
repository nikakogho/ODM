# The rear equipment can balance, but the supports cross it

**Keep the shallower rear layout, Flat, for the next simulation.** Moving where the lines pull recovered static balance in all nine baseline cases. The old rear supports pass through the equipment in every case.

[Dashboard](http://127.0.0.1:8765/#overview) | [Balance data](../project/nine-pull.json) | [Intersections](../project/nine-brace.json) | [Original failures](nine-balance.md)

## What changed

The boxes stayed in the [positions that cleared the recorded climbs](nine-regression.md). That screen included body and harness surfaces. This comparison adds the rear support centrelines.

Both line origins move back along the lower segment depth axis. Their height, lateral separation and far endpoints stay fixed. The model recalculates line directions, wall reactions and body pitch. At full support both soles still touch the floor with zero reaction. Each wall row must carry at least 10% of wall force at that endpoint.

The nine cases cross three shapes with 60, 90 and 120 kg wearers. Of the separate 30 kg equipment comparison, 19.30 kg sits in nine upper boxes, 7.01 kg on the lower segment and 3.69 kg at an uncertain upper position. The heavier listing exceeds 30 kg before a harness and stays excluded.

| Layout | Other 3.69 kg | Common shift at full support in model mm | Flat start through full support at 80 mm | Smallest heel margin in mm |
| --- | --- | ---: | ---: | ---: |
| Flat | Centred | 50.2 to 110.9 | 9 of 9 | 1.30 |
| Stack | Centred | 54.4 to 116.7 | 8 of 9 | -4.03 |
| Flat | Rearward | 58.9 to 121.5 | 5 of 9 | -9.15 |
| Stack | Rearward | 62.6 to 126.2 | 4 of 9 | -13.79 |
| Flat | Forward | 41.4 to 99.9 | 9 of 9 | 11.89 |
| Stack | Forward | 46.2 to 106.9 | 9 of 9 | 5.87 |

The 80 mm trial lies inside all six estimated intervals. We chose it to compare one shared change. The upper mass variations use the previous planes, 155 or 160 mm from centre.

## Why standing matters

When the lines carry no weight, moving their origins has no effect. A negative heel margin means the model needs floor support behind the heel to stand flat. We stopped those paths there. Tilted starts remain open. On the short 60 kg case, moving the other 3.69 kg just 19.2 mm rearward from centre consumes the 1.3 mm margin after the torso settles. That mass includes the frame, whose actual centre remains unknown.

The [calculation](../scripts/nine_pull.py) reproduced the original endpoint moments for both layouts and all three mass assumptions. It sampled shifts every 10 mm from 0 to 180, refined both wall-share boundaries and checked 129 inclinations plus the flat stance at both limits and the shared trial. For the 44 viable flat starts we sampled 201 separate static states, allowing the feet to rock and translate. The second wall row engages partway through. Both rows need to meet the 10% criterion only at full support.

The [original two-segment calculation](posture-path.md) independently checked 9,006 states including bounds and endpoints, using both shifted origins. Residual linear and angular accelerations stayed below 3e-11 in m/s² and rad/s². These are static comparisons. Movement and stability remain open.

## What blocks the drawing

The [geometry check](../scripts/nine_brace.py) uses the [previous frame](frame-fit.md) with its shared joint and rear waist landmarks from both meshes. It clips each rear support against each upper box and checks an interior point again in world coordinates. At full support every Flat case crosses the controller and miscellaneous boxes. Some also cross the drives. Stack crosses the brake boxes. The flat starting poses show the same main conflicts even without the shift. Failed starts are included as drawings only.

Next, test a revised rear path against body surfaces and all nine boxes throughout the transfer, accounting for the frame mass centre. These are zero-thickness lines and approximate solids. The result excludes the unchanged drawing. It leaves fit, adjustment and human use unresolved.

## Reproduce

Use the existing replay inputs and fresh output paths. The second script reads the tracked transfer result.

```powershell
$env:PYTHONPATH="tmp/pose-study"
python -B -m scripts.nine_pull --output tmp/pull-repeat.json
python -B -m scripts.nine_brace --output tmp/brace-repeat.json
python -B -m unittest scripts.test_nine_pull
```
