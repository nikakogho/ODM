# The straight lift misses the hardest movements

**Pause size optimization. Check how the model gets into its supported start.** We replayed the upper body from the [latest half-metre climbs](lower-ascent.md) on 13 drawings. Torso inclination relative to drawing vertical changed by less than 0.54° during each lift. This measures tilt alone. The model begins already tilted and supported. It skips the movement from standing into that position.

[Dashboard](http://127.0.0.1:8765/#overview) · [Replay data](../project/ascent-panels.json) · [Target bounds](../project/fixed-targets.json) · [Nine choices](../project/setting-motion.json)

The [floor transfer replay](entry-panels.md) follows the first three seconds of a moving start. It separates the difference between the upright drawing and the initial simulated stance from motion after that first stance.

## What the half-metre lift exercises

Each entry is the largest upper-panel edge length error across the same 13 drawings. The first column of errors uses one uniform upper scale chosen while standing. The last two use the best fixed target for every edge independently after seeing every posture in the comparison. The first two error columns include standing. The last removes it to isolate the motion during the lift.

| Motion | Torso angle to drawing vertical | Standing scale | Ideal edges with standing | Ideal edges during lift only |
| --- | ---: | ---: | ---: | ---: |
| 16 representative poses | Varies | 51.45% | 34.12% | — |
| 60 kg wearer | 7.11–7.23° | 19.94% | 4.97% | 0.09% |
| 90 kg wearer | 9.14–9.40° | 22.38% | 6.52% | 0.19% |
| 120 kg wearer | 13.24–13.77° | 27.15% | 9.67% | 0.39% |

We checked all 1,683 distinct saved times across the three finer-step runs using the existing [joint alignment](frame-fit.md). We transformed the upper segment axes into drawing coordinates relative to the lower segment and replayed them on every drawing. The limbs kept standing directions. Each mass case includes 30 kg of assumed equipment. The drawings have no effect on the simulated motion. Adding a standing observation gives two endpoints and no intervening trajectory. The lift-only ideal targets are different from the targets with standing included.

These errors describe virtual geometry. No fabric strain, force, clearance, fit, physical travel or safe use follows from them. The 16 poses summarize [one performer on two climbs](rig-poses.md). Neither set represents the full intended movement.

## Why stop adding sizes?

We checked [5,428 paired builds](rig-profiles.md) in the 60–120 kg range. Each drawing selected one pair of upper and hip scales while standing and kept them through all 16 poses. Each alternative had nine total choices. Values below summarize each drawing's worst percentage error across the paths and local edges. The last column counts improvements while standing that turned into losses in motion against one base.

| Options by back length | Standing median | Moving median | Moving 95th percentile | Reversals |
| --- | ---: | ---: | ---: | ---: |
| One base, nine choices | 8.46% | 47.62% | 62.41% | — |
| Two bases, four and five | 9.08% | 47.91% | 63.16% | 732 |
| Two bases, five and four | 9.02% | 47.88% | 63.14% | 909 |
| Three bases, three each | 9.40% | 48.05% | 63.82% | 656 |

The three-base rule still improved 2,321 moving drawings and worsened 3,107. Letting every drawing choose freely from the four-plus-five pool gave 62.15% at the 95th percentile. We have no proof that one base is optimal. A base here just restricts which settings are available. A different physical shape could change the result.

We used the same five folds as the [panel span comparison](panel-spans.md). We refitted back-length boundaries on the training folds, holding the previously explored choice of measurement fixed. For each group we recursively split the standing target pairs on the axis with greater log variance in proportion to the remaining choice counts. Each leaf supplies its coordinate medians. Omitted drawings choose the option with the smallest maximum standing error, using the first within 1e-8 percentage points of a tie. This is a heuristic. It assumes full knowledge of standing geometry. No physical selection method is demonstrated.

## Where the fixed targets fail

For each length the error is the absolute difference divided by its target. A complete path ratio is a weighted average of its segment ratios because those edges share a scale. We verified that every path stayed within its family's edge extremes. The joint maximum therefore measures the worst edge. We also calculated separate whole-path bounds.

Give each drawing advance knowledge of standing and all poses. For ratios ranging from low to high, the best fixed scale is their midpoint and the smallest possible maximum error is (high − low) / (high + low). We relaxed which features must share a scale. The following are 95th percentiles across all 5,428 drawings.

| Fixed targets | Edges | Whole paths |
| --- | ---: | ---: |
| Upper and hip separately | 54.77% | 52.24% |
| Each of six panels separately | 54.05% | 38.17% |
| Each edge or path independently | 39.25% | 37.97% |

Independent targets may be geometrically incompatible. Even under this optimistic assumption, an upper panel limited every drawing. The right front supplied the limiting edge 5,395 times. A single diagonal between vertices 3 and 9 accounted for 4,128. Whole paths split almost evenly between the two front panels. The side depends on the metric.

For 5,410 drawings the limiting edge was shortest in the right knee raise and longest in the left elbow bend. Removing both turn poses improved only 17 drawings. Pose names identify observations. They do not establish that knee or elbow motion caused the change.

## Reproduce

Use the [survey dependencies](path-menu.md), Node, NumPy and the fine traces from [the lower allocation replay](lower-ascent.md). Use fresh output files. Only aggregate survey results and results for the 13 synthetic examples are saved.

```sh
python -B -m scripts.setting_motion --output tmp/check-setting-motion.json
python -B -m scripts.fixed_targets --output tmp/check-fixed-targets.json
python -B -m scripts.ascent_panels --folder tmp/check-lower-ascent --output tmp/check-ascent-panels.json
python -B -m unittest scripts.test_setting_motion scripts.test_ascent_panels
node --test scripts/test_fixed_targets.js
```
