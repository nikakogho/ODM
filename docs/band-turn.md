# What happened when the thigh bands stayed lower?

**The lower position cleared most of the pelvis crossings. It also introduced a hip panel crossing that the overall count hid.** Keep the lower position as a candidate for the next equipment comparison. Retain the standing rule as the control.

[Compare the two settings](http://127.0.0.1:8765/#overview) · [Aggregate results](../project/band-turn.json) · [Earlier chest comparison](chest-turn.md)

## Same drawing, same pose, two settings

We used 64 survey drawings from the 60–120 kg sample. The [standing rule](hip-origin.md) starts a quarter of a drawn band height below the original position and switches to half a height on two drawings. The alternative uses half a height on every drawing. Both follow the taper of the thigh. Each choice stays fixed from standing through one right step and 25 left-turn samples. The chest panels share an edge with the chest band in both comparisons.

First we recovered the earlier step and turn counts on each mesh, including all 45 right thigh-band crossings with the pelvis on both. The table counts samples with any issue only where both meshes show the mannequin’s own thighs apart. Each sample counts once per column, even if several parts cross.

| Movement | Samples | Standing rule, 28 points | Lower, 28 | Standing rule, 56 points | Lower, 56 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Standing | 57 | 2 | 2 | 2 | 2 |
| Right step | 59 | 0 | 0 | 0 | 0 |
| Left turns | 1,428 | 90 | 47 | 96 | 53 |

During turns, the number of body drawings with at least one issue on both meshes at the same instant fell from **49 to 19**. Both standing issues involved the arms. The [wider step check](chest-turn.md) still matters because this sample missed two belt crossings introduced by the chest join.

## What the total misses

| Crossing in left turns | Standing rule → lower, 28 points | Standing rule → lower, 56 points |
| --- | ---: | ---: |
| Right thigh band and pelvis | 45 → 5 | 45 → 6 |
| Between thigh bands | 5 → 0 | 6 → 0 |
| Left hip panel and left hand | 4 → 3 | 4 → 3 |
| Right hip panel and right thigh | 0 → 0 | 0 → 1 |

No previously clear turn sample became flagged on either mesh. The new hip crossing occurred in a sample where the thigh band still crossed the pelvis. We repeated that case with **84 and 112 points per ring**. The new hip crossing appeared on both, with the mannequin’s thighs still apart. Ring refinement keeps the panel grid fixed. This check covers only that exception.

The result file separates the remaining turn samples. In 163 the mannequin’s thighs crossed on both meshes, and in nine the two meshes disagreed. The first group gained three right hip panel crossings on both meshes. Standing and stepping also have separate counts for intersecting thighs and mesh disagreement. The [earlier study](turn-check.md) selected only drawings that switched positions when standing. Its findings cannot substitute for this comparison.

## Limits and next decision

These are unoccupied surface checks with motion from one performer. They omit thickness, equipment, loading, pressure and movement between samples. They cannot establish physical fit or support human use. Before testing either setting with carried equipment, compare the [current mass inventory](layout-split.md) with the [earlier equipment boxes](packed-study.md). Unknown dimensions must remain visible.

## Reproduce

The [driver](../scripts/band_turn.py) and [geometry check](../scripts/band_turn.js) use the same pinned motion and survey inputs as the chest comparison. Use Node, the simulation environment, network access and a fresh output path. Only aggregate results are written.

```sh
python -B -m scripts.band_turn --output tmp/check-band-turn.json
python -B -m unittest scripts.test_band_turn
node --test scripts/test_band_turn.js
```
