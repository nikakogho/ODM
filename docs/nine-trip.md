# Back to the same height, with the feet still unloaded

**The body returned within 6 mm of its starting height in all eight simulations.** All four contacts on the wall stayed loaded. The lines still carried the weight. To tell whether the feet could take it back, the floor needs to push on the model.

[Dashboard](http://127.0.0.1:8765/#overview) | [Results and curves](../project/nine-trip.json) | [Verified ascents](nine-rise.md)

## What the return actually checked

Each simulation starts with a taut line on each side. We kept the 30 kg equipment assumption separate from the tall 60 kg and short 120 kg virtual wearers. Each case used both upper connection layouts. The [simulation](../scripts/nine_trip_cases.py) continues the earlier half-metre climb without resetting the body, lines or drives at the top. The controller changes its target over 6.25 seconds. The two moving body segments determine the actual height.

The [audit](../scripts/nine_trip.py) matched every saved frame through the top hold to the earlier ascent. The ascent-only check still expects the final height to be half a metre up, so we retain its failure separately. The round trip checks one second of holding at the top and again near the start, each within 10 mm of its own target. It keeps the existing numerical, contact, speed and stopping checks. Each return must finish within 14 seconds of the top hold.

The 0.5 ms and 0.25 ms steps agreed in all four comparisons. Their largest differences were 0.0100 mm in final height and 0.1630 N in peak line tension. We recorded 2,548,024 evaluations of all four wall loads, including intermediate solver stages. An independent reconstruction of the total from 8,506 saved poses agreed within 0.000001 N. The two finer 120 kg runs recorded an identical terminal frame twice at 20.38 seconds. We preserved both in the raw traces and counted the pose once.

## Where the feet would be

The table uses the finer time step. Heights are in millimetres. The body column measures the change in centre of mass at the end. The foot columns show the lowest point on either sole during the return, measured from the original standing floor. Negative means below it.

| Model | Upper connection | Body at end | Standing soles | Step held | First standing crossing |
| --- | --- | ---: | ---: | ---: | --- |
| Tall 60 kg | Original | -4.15 | -11.29 | +16.34 | 18.76 to 18.78 s |
| Tall 60 kg | Near wall | -4.15 | -11.30 | +16.22 | 18.76 to 18.78 s |
| Short 120 kg | Original | -5.69 | -5.85 | +16.62 | 18.16 to 18.18 s |
| Short 120 kg | Near wall | -5.69 | -5.85 | +16.51 | 18.16 to 18.18 s |

We attached both standing foot drawings to the lower segment and replayed the same movement with the [earlier left-step pose](sole-return.md) held during descent. Only the drawing changes. Both use the floor through the starting standing soles. The model does not simulate changing leg position or its effect on balance. The brackets show consecutive recorded samples. They do not give the time or force of a landing.

Both mesh resolutions agree on the standing floor conflict at both time steps. Changing leg pose reverses the conclusion. The comparison is too sensitive to foot position to infer a landing from returned body height.

## Next decision

Repeat the comparison with floor contact enabled. Track how much weight the feet recover, whether they lose it again and how far they move across the floor. The [older stance test](stance-return.md) saw brief contact loss even when the final load looked good. The [arm conflicts](nine-branch.md) remain open. This study does not establish fit or authorize human use.

## Reproduce

Use fresh local paths. The local folder stores the four load histories, controller logs and motion samples. The public result includes the checksums, extremes and selected curves.

```powershell
$env:PYTHONPATH="tmp/pose-study"
python -B -m scripts.nine_trip_cases --folder tmp/trip-repeat
python -B -m scripts.nine_trip --folder tmp/trip-repeat --output tmp/trip-repeat.json
python -B -m unittest scripts.test_nine_trip
```
