# Can a standing drawing predict the better setting in motion?

**Sometimes. The choice made upright missed the better moving setting on 18 of 64 drawings.** Always using separate width and length settings missed on 12. Keep separate settings as the baseline for comparisons. Keep one scale for exceptions. The [chest comparison](panel-chest.md) checks where the resized panels meet the band.

[Dashboard](http://127.0.0.1:8765/#overview) · [Aggregate results](../project/panel-pilot.json) · [Frozen rule and calculation](../scripts/panel_pilot.py) · [Drawing replay](../scripts/panel_pilot.js)

## One decision per drawing

For each alternative we selected the scale or scales upright and [matched the waist](panel-waist.md). We chose the alternative with the smaller upright peak edge error, choosing one scale on ties within 0.000001 percentage points. We froze that choice for all four movements. It picked separate width and length on 49 drawings and one scale on 15.

Each replay gives one peak error, the largest absolute percentage deviation from the chosen target across 560 upper-panel edges and 121 moving samples. The average below gives each of the 256 drawing and motion pairs equal weight. A miss means the other method produced a lower peak by more than the tie tolerance. Loss is the difference from the better peak on that same replay, in percentage points.

| Method | Mean peak | Worst peak | Missed replays | Drawings with any miss | Mean loss | Worst loss |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| One scale | 17.91% | 33.62% | 220 | 58 | 4.26 | 15.21 |
| Separate width and length | 13.85% | 24.67% | 36 | 12 | 0.19 | 6.27 |
| Choose upright | 14.03% | 24.41% | 60 | 18 | 0.38 | 5.41 |

Compared with separate settings, choosing upright improved all four replays on three drawings and made at least one replay worse on 12. The largest gain was 6.27 points and the largest penalty was 5.41 points. Compared with one scale, it improved all four replays on 43 drawings and made at least one worse on six. A lower average and a lower worst error favour different choices here. There is no established physical tolerance for this score.

## What changed outside the 13 examples?

On the [13 original group medians](panel-range.md), the same alternative won or tied for every movement of a given drawing. Here **six drawings switched winners**. On those six, even a perfect choice of one fixed method per drawing would miss on at least one replay.

| Wearer | Sole | One scale misses | Separate misses | Upright choice misses |
| ---: | --- | ---: | ---: | ---: |
| 60 kg | Short | 55 | 9 | 14 |
| 60 kg | Long | 55 | 9 | 14 |
| 120 kg | Short | 55 | 9 | 16 |
| 120 kg | Long | 55 | 9 | 16 |

These counts describe four repeated movements per drawing. The same nine drawings need not account for every row. All replays assumed 30 kg of carried equipment. Wearer mass and sole geometry determine the replay. Neither selects the survey drawing.

## Checks and limits

- The [survey loader](../scripts/path_run.py) checks the pinned files and reproduces the original medians. We sorted the 5,428 eligible zero-based row positions by the SHA-256 digest of `ODM-414:` followed by the decimal position and used the first 64. Dimensions stayed paired. Only aggregate results were saved.
- We reproduced the original 13 drawings' upright and moving errors for both settings on all four fine replays within 0.0000001 percentage points. All 64 sampled drawings produced both joined grids and passed the existing projection checks. No failed drawing was replaced.
- The rule came from group medians in this same survey. The sample tests other combinations of measurements from that source. It cannot estimate population coverage. The replays use the first three seconds of simulated torso movement with 25 ms sampling. They do not establish chest overlap, physical adjustment, material strain or safe use.

## Reproduce

The full replay reads the pinned public survey in memory and requires network access, Node and the simulation environment. The tests can run offline.

```sh
python -B -m scripts.panel_pilot --output tmp/check-panel-pilot.json
python -B -m unittest scripts.test_panel_pilot
```
