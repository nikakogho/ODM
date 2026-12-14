# Can the front and back share length?

**Keep half of the estimated change as a virtual comparison.** Across 86,848 drawings from typical poses, it reduced both upper-panel errors every time. A turn from the recorded climbs exposed a weakness. At that one instant, the model got worse on one or both measures for 1,783 of 5,428 builds with the original torso estimate.

[Compare the results](http://127.0.0.1:8765/#sharing). We changed only the target lengths used to score an existing drawing. The surfaces, their intersections and the carried equipment boxes stay where they were. This calculation assumes knowledge of the current pose. It supplies no mechanism, material behavior, force calculation or evidence of fit under load.

## What changes in this comparison?

The [fixed-size replay](path-clips.md) found that the back sometimes needed a longer target while the front sometimes needed a shorter one. Here each drawing starts with its own individual standing lengths. That ideal baseline differs from the nine linked sizes. The percentages below cannot be compared directly with the previous sizing experiment.

On each upper panel we track five paths between the waist and chest. We measure the straight distance between the endpoints of each path, then average its change from standing over the five columns. For a pair of panels, we take half of the difference between their average changes. We add that amount to each standing path on the first panel and subtract it from each on the second. This preserves the combined target length. The **half change** option applies half that amount. The two hip panels keep their standing references throughout.

The diagonal comparison pairs the left front with the right back and the right front with the left back. The same-side comparison pairs each front with the back on that side. These are mathematical pairings. No physical connection is implied.

## How much could different pairings help?

First we allowed the comparison to see the exact posed path lengths. We used interval bisection to find the smallest possible maximum error under equal and opposite target changes. For relative error e below one and posed length b, an acceptable target lies between b / (1 + e) and b / (1 − e). For e at least one, there is no upper bound. We intersected the allowed changes over all paths in a group. This gives an optimistic bound per pose.

The [pairing study](../project/panel-share.json) used 13 synthetic builds at all 662 retained times. Values are the 95th percentile of the largest upper path error per drawing. The three [torso estimates](torso-markers.md) keep the limb directions fixed.

| Pairing | Shoulders | Chest | Chest with offset correction |
| --- | ---: | ---: | ---: |
| Fixed standing lengths | 46.51% | 48.90% | 47.03% |
| One common front and back change | 12.57% | 14.93% | 13.98% |
| Independent change on each side | 12.15% | 13.88% | 12.97% |
| Left and right, front and back separate | 45.33% | 46.94% | 45.21% |
| Diagonal pairs | 9.41% | 10.51% | 9.83% |
| Diagonal pairs using only endpoint changes | 15.30% | 16.69% | 15.54% |

The last row uses the distance estimate instead of optimizing on posed paths. It improved all 8,606 upper path scores across all three torso estimates. Under the original estimate, the hip paths then dominated the whole-panel score in 6,527 drawings. Upper panels still need a separate test.

## Do the small sections also improve?

For the [grid check](../project/share-grid.json) we rescale each column of standing reference points about its waist end, so the path reaches its new target. This also changes transverse edges and diagonals. We recomputed all edge lengths and separately checked the upper panels and the full model. The whole-path comparisons reproduce the preceding calculations with the original torso estimate.

| Largest upper edge error | 5,428 survey builds × 16 poses | 13 example builds × 662 samples |
| --- | ---: | ---: |
| Fixed | 111.62% | 72.55% |
| Same side | 173.12% | 56.87% |
| Full diagonal change | 226.03% | 57.08% |
| Half diagonal change | 82.74% | 61.43% |

Full diagonal changes improved both upper measures in 86,843 of the 86,848 survey drawings, but more than doubled the largest edge error. The half change improved both measures in all 86,848 and in 8,603 of the 8,606 recorded drawings. The three remaining upper edge errors grew by up to 0.42 percentage points. Larger hip errors masked these changes when taking the maximum over all panels.

## Challenge the exception

All three exceptions and both additional full-change exceptions came from one left turn in the second recording. We [replayed this instant](../project/share-exception.json) on all survey builds under each torso estimate. Both grids identified the same affected builds for each estimate.

| Torso estimate | Half change, either upper error worse | Full change, either worse |
| --- | ---: | ---: |
| Shoulders | 1,783 | 2,463 |
| Chest | 0 | 0 |
| Chest with offset correction | 1,819 | 2,729 |

With the shoulder estimate and half change, 143 builds had increased path errors and 1,675 had increased edge errors. The largest increases were 0.51 and 0.47 percentage points respectively. The counts overlap. No build regressed under every torso estimate. Selecting the chest model because it happens to remove these failures would ignore [prior marker evidence](torso-markers.md).

This is an intentionally difficult sample. Its frequency in other movements or among wearers is unknown. The next question is whether the paired endpoints actually move in opposite directions at this instant, and whether leaving the targets unchanged when they move together helps elsewhere.

## Repeat

Use Node and Python with NumPy and ezc3d, the [verified survey](rig-profiles.md) and [motion sources](rig-replay.md). Supply fresh output paths. Later comparisons check earlier aggregate reports.

```text
python -B -m scripts.panel_share --output tmp/panel-share-repeat.json
python -B -m scripts.share_grid --output tmp/share-grid-repeat.json
python -B -m scripts.share_exception --output tmp/share-exception-repeat.json
node --test scripts/test_panel_share.js
python -B -m unittest scripts.test_panel_share
```
