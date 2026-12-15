# Choosing the adjustment in a tilted stance

**The choice that improved motion made upright agreement worse on every drawing.** Choosing one upper-panel scale from the tilted starting pose reduced the largest error during movement from 27.17% to 21.40% with the original weight split. The largest error upright rose from 11.58% to 20.41%. Keep both choices for comparison.

[Compare on the desk](http://127.0.0.1:8765/#overview) · [Individual drawing results](../project/stance-scale.json) · [Calculation](../scripts/stance_scale.py)

## One choice, held fixed

We used the same [13 drawings and recorded rotations](entry-panels.md). The simulated 120 kg wearer had the shorter sole geometry and carried 30 kg in both cases. The first recorded stance already leans about 13°. We compared that pose with a separate upright drawing. No movement from upright into this stance or back was recorded.

Each drawing gets a single scale for all 560 upper-panel edges. For each edge, divide its length in the chosen pose by its length on the upright middle drawing. The midpoint of the smallest and largest ratios minimises the maximum percentage error for that pose. We fixed the scale before scoring the three seconds of motion. Setting it from the first frame uses no later observations.

| Gear below | Pose used to choose scale | Worst upright | Worst in motion | Worst across both |
| ---: | --- | ---: | ---: | ---: |
| 7.010 kg | Upright | 11.58% | 27.17% | 27.17% |
| 7.010 kg | Tilted start | 20.41% | 21.40% | 21.40% |
| 8.041 kg | Upright | 11.58% | 26.72% | 26.72% |
| 8.041 kg | Tilted start | 20.15% | 21.09% | 21.09% |

With 7.010 kg below, the median change per drawing was **2.60 percentage points better in motion and 3.09 points worse upright**. The gain in motion ranged from 0.08 points on the broad-chest drawing to 5.86 points on the broad-hip drawing. With 8.041 kg below, the corresponding medians were 2.60 better and 3.07 worse. The upright choice already minimises its own error, so it could only tie or lose upright agreement when replaced. All 13 also improved on the combined maximum, since movement set the maximum for both choices.

## Why the remaining gap matters

The short drawing set the largest error. In the original split, one lengthwise front edge reached 0.664 of its reference length at 1.9 s. A transverse front edge reached 1.017 of its reference. For any common front scale, even with advance knowledge, the lowest possible worst error for these two ratios is their difference divided by their sum, or **21.01%** using unrounded inputs. This equals the earlier best single-scale result. Giving the back its own scale cannot lower that worst case while all front edges still share a scale. The corresponding bound is 20.72% in the second split.

Both grids identified the same pair of directions, though the limiting lengthwise edge changed from index 38 to 106 in the [panel mesh](../scripts/fixed_targets.js). Neither index identifies a measured physical stress point. The two grids changed individual scores and paired differences by less than 0.00008 percentage points. All upright controls reproduced the earlier moving and combined errors.

**Next decision.** Compare a change in width and length together with the single scale. Keep diagonal lengths consistent with the new geometry. The [earlier length-only menu](path-menu.md) found losses on standing drawings, so retain the upright results and the alternatives that lose.

The model scores target lengths against unchanged drawn surfaces. It does not predict deformation, forces, range of adjustment, usability or safety. These are virtual comparisons only.

## Reproduce

Use the simulation environment, Node and a fresh destination. Tests repeat the [edge measurements](../scripts/stance_scale.js) and verify the front-edge bound against the original results.

```sh
python -B -m scripts.stance_scale --output tmp/check-stance-scale.json
python -B -m unittest scripts.test_stance_scale
```
