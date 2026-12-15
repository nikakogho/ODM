# Can the virtual climb start with one setting?

**One shared request got the models off the floor, but it changed the landing.** All eight round trips finished. At 120 kg the feet stayed in contact after landing, yet the floor delivered three to four times the impulse in the first 50 ms. We are keeping the individually calculated requests as a comparison.

[Dashboard](http://127.0.0.1:8765/#overview) · [Round trips](../project/shared-trip.json) · [Individual starts](continuous-climb.md) · [Earlier returns](stance-return.md)

## What was shared

The earlier runs looked up a different line length for each drawing and wearer mass at the end of the initial transfer. We measured how much line the [90 kg middle model](../project/continuous-climb.json) took in from its own starting position. We reused that one difference in every case. Absolute lengths still differ because the simulations solve separately for a balanced pose and taut lines with 40 N on each side. These are unoccupied numerical examples. The 60 and 120 kg wearer masses each have 30 kg of assumed equipment on top.

The first comparison preserved the earlier timing. The model requests about 2.349 mm of take-up, pauses and then requests another 10 mm. At 1.5 s none of the three 60 kg drawings carried floor load. All three 120 kg drawings still did, with 346–388 N on the floor. By three seconds the feet were clear in all twelve runs.

## Does the pause matter?

We compared three ways to request the same total movement in the same time. Each ends with a half-second pause. The ranges cover all three sole geometries and both time steps. Battery energy covers only the first three seconds.

| Motion | Wearer | First loss of floor force | Peak force per line | Battery energy |
| --- | ---: | ---: | ---: | ---: |
| [Pause midway](../project/shared-pickup.json) | 60 kg | 0.624–0.657 s | 458 N | 138–139 J |
| [One motion](../project/smooth-pickup.json) | 60 kg | 0.697–0.711 s | 464–465 N | 151–152 J |
| [Pause first](../project/pause-pickup.json) | 60 kg | 1.124–1.157 s | 458 N | 129–130 J |
| Pause midway | 120 kg | 1.702–1.715 s | 775 N | 266–271 J |
| One motion | 120 kg | 0.851–0.873 s | 765–766 N | 336–337 J |
| Pause first | 120 kg | 1.702–1.716 s | 775 N | 250–254 J |

- The single motion brought release times closer together. It also more than halved peak line speed and increased battery energy in every matched pair. At 120 kg it cost an additional 66–71 J, of which 65–71 J appeared in modelled drive losses. This changes speed and timing together.
- Moving the intermediate pause to the start kept both ramps intact. Compared with pausing midway, energy dropped by about 9 J at 60 kg and 15–17 J at 120 kg. Peak line force differed by less than 0.5 N in each pair. This is a small difference for one start. The calculation excludes the separate source of tail tension.
- All 36 transfers finished. The weaker wall row carried over 24% of the wall force after release. During the last half-second every saved sample showed over 9.53 mm of clearance. This check used 25 ms samples, so it can miss shorter events. Peak mechanical energy discrepancy stayed below 0.002 J.

## What happened on the full trip

We kept the midway pause to isolate the effect of replacing the lookup. We removed the individual endpoint from both the climb and the reverse request. At 22 and 22.8 s the same [two-reading correction](stance-return.md) uses current simulated length and tension. No previous landing position enters the request.

Each case replayed its own first 121 recorded samples through three seconds, then checked a separate ascent against the round trip at 481 saved points through 12 seconds. All reached a rise of 505–508 mm at the top and finished with over 99% of the starting floor load. The table compares the new trips with the [earlier 60 kg](../project/shape-return-light.json) and [120 kg](../project/shape-return.json) two-reading returns. Impulse sums floor force times elapsed time over the first 50 ms from touchdown. The error column shows the largest floor load difference from the start throughout the final second of the shared trip.

| Wearer | Drawing | Touchdown | Earlier impulse | Shared impulse | Final pause error |
| --- | --- | ---: | ---: | ---: | ---: |
| 60 kg | Shorter | 22.546 s | 2.35 N·s | 2.02 N·s | 1.06 N |
| 60 kg | Taller | 22.550 s | 2.42 N·s | 2.00 N·s | 7.79 N |
| 120 kg | Shorter | 21.325 s | 1.74 N·s | 5.31 N·s | 1.03 N |
| 120 kg | Taller | 21.297 s | 1.72 N·s | 7.05 N·s | 1.27 N |

These figures use 0.25 ms steps. Both grids showed the same tradeoff. At 60 kg the first reading now occurs while the feet are still in the air. At 120 kg touchdown comes earlier and the contacting edge is moving down at about 6.7–8.4 mm/s, compared with 2.7–2.8 mm/s before. We saw no subsequent loss of floor contact in any new run. The model still pressed on the wall with about 76–127 N at the end.

**Peak force remains unresolved.** With the taller 120 kg drawing, halving the time step raised the first-window peak from 2,267 to 4,145 N in the rigid floor model, while impulse changed from 7.00 to 7.05 N·s. A time-step dependent peak cannot determine an actual impact load. The impulse also includes the changing share of weight carried by the feet.

## Limits and next decision

Keep one relative request as a candidate for ascent only. Compare requests chosen by wearer mass alone, using the middle drawing at each mass as the reference. Check whether they avoid the higher landing impulse without needing a separate setting for each foot geometry. Retain failures, wall pressure, renewed loss of floor contact and final support as separate outcomes.

These cases vary sole geometry. They do not vary torso inertia at a fixed mass or demonstrate physical adjustment, a transition from slack, sensor accuracy, power-loss recovery or human suitability.

## Reproduce

Use the [existing environment](posture-path.md) with fresh output paths. The generators verify their tracked inputs. The round trip recalculates its own ascent before checking the return.

```sh
python -B -m scripts.shared_pickup --output tmp/check-shared-pickup.json
python -B -m scripts.smooth_pickup --output tmp/check-smooth-pickup.json
python -B -m scripts.pause_pickup --output tmp/check-pause-pickup.json
python -B -m scripts.shared_trip --output tmp/check-shared-trip.json --cache tmp/shared-trip-cases
python -B -m unittest scripts.test_shared_pickup
```
