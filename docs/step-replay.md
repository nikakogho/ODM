# What happens when the thighs stay apart?

**Keep the original drawing as the reference. Keep the full shift for comparison.** The smaller adjustment cleared fewer turn drawings and introduced a left hip panel fold at a different time from the [previous right hip crossings](turn-check.md). We have no basis to replace the main design from these checks.

We [replayed the full model](../project/step-replay.json) on 228 of the 5,428 builds selected by the [standing rule](hip-origin.md). The smaller option takes the first clear setting in five positions, while the full shift takes the last. We froze each at standing and compared both with the current drawing. All three use the curved belt, inward shoulder strips, original wrists and their own standing panel references and equipment boxes. The study covers 228 × 42 poses × three settings × two grids, or 57,456 drawings.

## Cases where the model thighs stayed apart at both resolutions

| Group | Drawings per setting and grid | Clear after smaller shift on both grids¹ | Clear after full shift on both grids¹ |
| --- | ---: | ---: | ---: |
| Standing | 228 | 223 | 223 |
| 16 representative poses | 3,624 | 1 | 1 |
| 25 sampled left turns | 4,131 | 73 | 116 |

¹ A drawing must start with a harness flag on both grids and finish clear on both. No new harness flag or body contact pair appeared in this subset at either resolution. The equipment boxes registered no overlap in the replay. Box dimensions remain illustrative.

On the full two-pose survey, both alternatives reduced flagged builds from 956 to 733 on the original grid and from 960 to 737 on the finer grid. Only the 228 changed builds were replayed. The remaining 5,200 retain their original results.

## Keep disagreements visible

The 28 and 56 point grids disagreed about thigh overlap in 24 representative drawings and 523 turn drawings. Another 1,046 turn drawings had overlapping thighs at both resolutions. We report these separately because the mannequin can intersect itself in a way that a physical body cannot.

| Left turns | Drawings | Current flags | Smaller shift | Full shift |
| --- | ---: | ---: | ---: | ---: |
| 28 points, thighs apart | 4,654 | 354 | 210 | 104 |
| 28 points, thighs overlap | 1,046 | 605 | 430 | 141 |
| 56 points, thighs apart | 4,131 | 233 | 141 | 98 |
| 56 points, thighs overlap | 1,569 | 784 | 572 | 188 |

The smaller shift added eight right hip and thigh pairs at 28 points and 11 at 56. The full shift added 54 and 86 respectively. Those all occurred on drawings that already had another flag. The smaller shift also introduced one newly flagged drawing at both resolutions. The grids disagreed about whether its thighs crossed.

## Investigate that fold

The [same left hip panel folded](../project/step-fold.json) in one sample from clip 01_02 at the first intermediate position. The original right hip crossing was in 01_04. The left panel folded at 6, 12, 24, 48 and 96 relaxation passes on all four grids (28, 56, 112, 224). With no relaxation it stayed clear. The other four positions showed no left hip fold in that sample. The thighs crossed on all but the coarsest grid.

The body ring resolution changed while panel topology stayed fixed. This isolates a dependence on the projection algorithm at one virtual position. It cannot establish that a material would fold under load. Disabling the algorithm would change the comparison and would not validate that position. The screen tests sampled surface crossings, with no containment check or physical clearance model. It cannot establish human fit or safe use.

## Repeat

Use the [motion](rig-replay.md) and [survey](rig-profiles.md) sources with Python, NumPy, ezc3d and Node. Use a fresh output path. The fold check independently regenerates the full replay before selecting the single exception.

```text
python -B -m scripts.step_replay --output tmp/step-replay-repeat.json
python -B -m scripts.step_fold --output tmp/step-fold-repeat.json
node --test scripts/test_path_axis.js scripts/test_turn_steps.js
python -B -m unittest scripts.test_path_axis desk.test_server
```
