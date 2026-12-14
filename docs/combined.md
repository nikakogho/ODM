# Lower chest and thigh bands together

**Use Lower bands as the next virtual reference.** Changing both parts cleared 798 of the 1,389 previously flagged drawings and introduced zero newly flagged drawings at the original wrist direction. In a separate two-pose survey comparison, the number of builds with a crossing fell from 3,338 to 943. Problems remain in every mass group.

On the [dashboard](http://127.0.0.1:8765/#overview), choose **Lower bands**, **Right knee raised** and **Upper 5% by mass**. Select **See original** to reveal the pelvis crossing on the same build. Switch back with **Try lower chest and thigh bands together**. The wrist checkbox tests how the mannequin is drawn. Keep the original direction as the control.

## What changed

The [chest band](chest-edges.md) narrows near the arms and both edges dip at the sides. The [thigh bands](leg-gap.md) sit a quarter of a drawn band lower, resized to retain the original gaps along two axes. Each version uses its own standing reference. The closer shoulder strips, waist position, body assumptions and fixed-size equipment using [Turn only](fixed-motion.md) stay the same. The scores count drawings with any tested body crossing, panel overlap, fold, degenerate surface or intersection between the thigh bands. Repeated issues count once per drawing. Equipment overlaps are scored separately.

## Same two recordings, four layouts

Each row uses [662 sampled poses](rig-replay.md) from one performer on 13 synthetic builds. Each wrist assumption has its own baseline. The alternatives have zero equipment overlaps in this comparison.

| Forearm direction | Original | Chest only | Thighs only | Both | Cleared vs original | Added vs original |
|---|---:|---:|---:|---:|---:|---:|
| Original | 1,389 | 1,164 | 829 | 591 | 798 | 0 |
| Wrist midpoint | 1,293 | 1,033 | 734 | 463 | 830 | 0 |

With the original arms, 13 drawings cleared only when both changes were present. The isolated improvements of 225 and 560 would miss those 13. All 13 builds improved in both wrist comparisons. The original-arm counts fell from 607 to 153 in clip 01_02 and 782 to 438 in 01_04. The left and right shoulder strips still crossed the body in 319 and 124 drawings respectively. These categories can overlap.

**The 16 typical poses hide failures.** With both changes and midpoint arms all 208 viewer drawings were clear, yet 463 sampled drawings had issues. The viewer interpolates poses for inspection. Its playback cannot stand in for the recorded comparison.

### The five new wrist cases

Changing just the wrist direction on Lower bands cleared 133 drawings and flagged five others. In three, the left thumb crossed the left hip panel. In two, the right forearm crossed the waist. All five crossings persisted at 56 and 84 samples per ring. At those finer resolutions the original wrist also showed one of the two waist crossings, so its classification as new depends on resolution.

In the heavy example the midpoint thumb cleared the hip panel with the chest change alone, then crossed it with both changes. This is the one new issue relative to chest only. The original bands already crossed the chest in that drawing. This explains why the zero added count against the original can hide a new local problem. Keep [wrist direction](hand-replay.md) as an assumption.

## Paired body dimensions

Each of the [5,428 survey builds](rig-profiles.md) was drawn standing and taking the same right step, using the original arms. A build counts once if either pose has an issue. Standing went from 3,087 to 934 flagged, and stepping went from 1,079 to 44. Neither pose gained a newly flagged build or a block overlap.

| Wearer kg | Builds | Original | Lower bands |
|---|---:|---:|---:|
| 60–64.9 | 497 | 221 | 36 |
| 65–74.9 | 1,404 | 714 | 139 |
| 75–84.9 | 1,469 | 866 | 222 |
| 85–94.9 | 1,121 | 773 | 254 |
| 95–104.9 | 613 | 476 | 159 |
| 105–114.9 | 266 | 236 | 105 |
| 115–120 | 58 | 52 | 28 |
| All | 5,428 | 3,338 | 943 |

The thigh bands intersected each other in 694 standing drawings. First check how often the mannequin's own thighs intersect and how that changes with the assumed thigh outline. Choosing an outline to make the intersections disappear would hide uncertainty.

Mass groups describe the sample. The model uses paired dimensions and assumes continuous resizing. It does not establish real adjustment range, pressure, strength, equipment dimensions or fit. The [separate 120 kg balance check](carried-peak.md) still fails. Nothing here supports occupied use.

## Reproduction

With the [local motion inputs](rig-replay.md) and access to the pinned [survey](rig-profiles.md), run `python -B -m scripts.combined`. The [runner](../scripts/combined.py) verifies prior motion and survey counts and the [worker](../scripts/combined.js) shares the dashboard setting. The [report](../project/combined.json) contains counts and synthetic build diagnostics. Run `node --test scripts/test_combined.js` offline to repeat the viewer comparison and reconcile totals.
