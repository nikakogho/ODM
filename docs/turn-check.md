# The standing choice in a left turn

**Keep the current drawing as the reference.** The [wider replay](step-replay.md) found a separate left hip panel fold with the smaller shift. It cleared every standing band crossing in the selected group with fewer new hip crossings than the full shift at one difficult moment. But the model's own thighs crossed in all 228 drawings there with the original motion estimate. We can't tell from those drawings whether a person would have this conflict.

[Compare the results](http://127.0.0.1:8765/#legs). These are virtual, unoccupied checks. They do not assess pressure, loading, movement under a carried load, physical fit or suitability for human use.

## Recover the missed case first

The [standing rule](hip-origin.md) selected 228 of 5,428 survey builds in the 60–120 kg range. It used paired dimensions to choose once before motion. Both options resize the bands with the drawn thigh taper. The earlier 16 representative poses had missed an issue from [the original replay](leg-gap.md).

We [repeated the historical comparison](../project/turn-check.json) for 13 synthetic builds at all 25 scheduled left-turn samples. The four earlier right hip panel crossings occurred at the same instant in clip 01_04. All four reproduced with both wrist estimates and 28, 56 and 84 points around each body ring. None of those example builds would actually switch under the standing rule. Forcing the change with the current panel and belt geometry added no new hip pairs on those four builds.

We then froze the original standing choice and compared the whole model at that instant on the 228 survey builds that would switch. The table counts builds with any harness flag. The last column counts a particular newly crossing pair, the right hip panel and right thigh.

| Points per ring | Before | After full shift | Newly flagged | Cleared | New hip pairs |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 28 | 216 | 91 | 0 | 125 | 54 |
| 56 | 217 | 118 | 0 | 99 | 86 |

Both wrist estimates gave the same counts. The virtual equipment check flagged none. Every new hip pair was on a model already flagged for another reason. Looking only at totals would conceal that tradeoff.

## Is this one instant unusual?

We [screened 5,700 drawings](../project/turn-panel.json), the same 228 builds at all 25 scheduled left-turn samples. This narrower check covers hip panels and thigh bands against the body, plus one thigh band against the other. It repeats the wrist and mesh comparisons. It uses the original arm model or aims each forearm at the midpoint of the two wrist markers, reusing only unchanged surfaces.

All new pairs were concentrated at that one instant. The same 54 builds acquired the new hip pair under both wrist estimates and both grids. In the other 5,472 drawings, neither wrist estimate added a pair at either resolution. The two clips feature one performer. Adjacent samples are correlated, and the screen omits motion between samples.

## Try a smaller shift

The [intermediate settings](../project/turn-steps.json) divide the distance between the two existing virtual positions into four equal intervals. Zero means the current position. The full shift takes the band from one quarter to one half of a drawn band height below its original location. We interpolate the band surfaces and the starting hip panel grids within a single linear section of the taper. Each candidate gets its own standing reference, 12 relaxation passes and the same belt alignment.

Within the 228 selected builds, use the first position that clears the standing band checks with thighs apart at 28 points. Hold it fixed. With three choices every build picked halfway. With five, 202 picked a quarter of the interval and 26 picked halfway. All stayed clear in the standing band checks at 56 and 112 points too.

| Standing choices | New hip pairs at 28 | At 56 | At 112 | On any grid | On all grids | Drawings still flagged at 112 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Two | 54 | 86 | 90 | 93 | 51 | 118 |
| Three | 16 | 28 | 29 | 32 | 13 | 164 |
| Five | 8 | 11 | 11 | 14 | 5 | 188 |

This is a narrower comparison at the same recorded instant with the original wrists. It covers the hip panels and bands against the body, band against band, hip against belt, and panel folds or overlaps. Shoulder strips and equipment are outside this count. The last column starts from 216 flagged drawings. Smaller changes leave more existing issues in place. The new hip counts vary with resolution, so a single grid cannot give a stable ranking for an individual build.

## Can another motion estimate separate the thighs?

We [repeated that instant](../project/turn-direction.json) with the [four direction estimates and two rotations](hip-origin.md) at both 28 and 56 points per ring. The model thighs crossed on all 228 builds under all 16 combinations. No build gained a right hip and thigh pair under every combination. With separate fitted origins and fixed rotation, the smaller adjustment instead introduced two right hip and pelvis crossings on the original grid and four on the finer one. The fitted origins change the estimated leg directions while the model's hip locations stay fixed.

**Follow-up design.** Compare the smaller adjustment and full shift across the whole harness. Separate poses with overlapping thighs from poses where the thighs stay apart and preserve both sets of failures. Check the frozen standing choice on the 16 representative poses and the scheduled turns. A reduction confined to self-intersecting drawings would give little reason to change the reference design. All comparisons reuse existing data, with no independent validation of the selected settings.

## Repeat

Use the pinned [survey](rig-profiles.md) and [motion](rig-replay.md) inputs with Python, NumPy, ezc3d and Node. Run from the repository root with fresh output paths. Each study checks earlier controls in the project folder. Compare the aggregates with the archived reports before changing those controls.

```text
python -B -m scripts.turn_check --output tmp/turn-check-repeat.json
python -B -m scripts.turn_panel --output tmp/turn-panel-repeat.json
python -B -m scripts.turn_steps --output tmp/turn-steps-repeat.json
python -B -m scripts.turn_direction --output tmp/turn-direction-repeat.json
node --test scripts/test_turn_steps.js
python -B -m unittest desk.test_server
```
