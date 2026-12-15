# The wider frame left most of the weight on the lines

**The feet regained only about a third of their starting support.** Returning to the right height had hidden this problem. Pause the layout choice until we understand why the load stayed on the lines.

[Dashboard](http://127.0.0.1:8765/#overview) | [Results](../project/nine-floor.json) | [Earlier comparison](stance-return.md) | [Height without a floor](nine-trip.md)

## What changed

We reproduced the two earlier floor cases at both time steps, matching their saved data exactly. We then [transferred the revised geometry](../scripts/nine_floor_cases.py) into that same floor simulation. The line origins, segment mass distribution and corresponding starting lengths changed together. The comparison cannot assign the failure to any one of them.

This model starts standing with tension already in the lines. It simulates symmetric motion in a vertical plane with friction at the feet and two ideal observations during the return. It runs a separate 24-second command, so it does not simply add ground forces to the earlier three-dimensional height replay. Both assume 30 kg of carried equipment in addition to the wearer.

## Results

The table shows the 0.25 ms runs. Recovery divides final floor force by starting floor force. The error is the largest difference from that starting force over the entire last second. Later loss counts time without floor contact after the first 50 ms of touchdown. Shift follows the front edge of the foot drawing.

| Model | Comparison | Recovery | Worst error | Later loss | Shift |
| --- | --- | ---: | ---: | ---: | ---: |
| Tall 60 kg | Earlier frame | 99.9% | 1.5 N | 0.00 ms | 9.73 mm |
| Tall 60 kg | Wider, original connection | 29.9% | 618.0 N | 36.00 ms | 4.48 mm |
| Tall 60 kg | Wider, near wall | 30.2% | 624.1 N | 36.25 ms | 3.27 mm |
| Short 120 kg | Earlier frame | 99.9% | 1.3 N | 57.00 ms | 10.17 mm |
| Short 120 kg | Wider, original connection | 32.6% | 1139.0 N | 64.50 ms | 3.84 mm |
| Short 120 kg | Wider, near wall | Stopped | Unknown | Unknown | Unknown |
| Short 120 kg | Near wall, earlier lift | 32.9% | 1136.6 N | 64.50 ms | 2.82 mm |

## Why one trip stopped

Both time steps caught the short 120 kg model touching the floor again during lift-off with the near-wall connection. The feet rose less than 0.18 mm and returned at about 1.219 s. The original check stopped both runs at that point. There is no landing result for those runs.

We [removed the half-second outbound pause](../scripts/nine_pause.py) on that combination only. The first 41 recorded points matched through one second. The same ramp then began earlier, leaving the later ascent and return requests unchanged. This let the simulation complete without resolving the loss of foot support.

## What remains uncertain

The 0.5 ms and 0.25 ms runs agree on which trips stopped and on the large loss of recovered support. The later separations were below 0.02 mm. Their precise timing and individual force peaks depend on the contact model. The lines and wall were still loaded at the end. These results cannot establish physical fit, landing forces or safety.

The return calculation estimates a resting length from a moving system. Across the revised completed cases that estimate changed by more than 0.65 mm between observations. Next, check whether the final foot position admits a balanced stance at the original line tension. Separate changes in geometry from an inaccurate estimate before trying a different return. Arm clearance remains open.

## Reproduce

Run with the previous study dependencies and fresh paths. The local case folder retains the traces for the [audit](../scripts/nine_floor.py).

```powershell
$env:PYTHONPATH="tmp/pose-study"
python -B -m scripts.nine_floor_cases --folder tmp/floor-repeat
python -B -m scripts.nine_pause --folder tmp/floor-repeat
python -B -m scripts.nine_floor --folder tmp/floor-repeat --output tmp/floor-repeat.json
python -B -m unittest scripts.test_nine_floor
```
