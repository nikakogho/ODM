# How belt width changes the drawings

**Keep the full-width rim as the control.** [Compare the belt widths](http://127.0.0.1:8765/#width). Narrowing the belt from both sides reduced crossings at the waist and introduced new ones at the hip panels. Keeping the lower edge in place prevented those changes at the hips. The apparent improvement in relative edge length also hides larger changes in drawing units.

## Test design

The [direct rim comparison](waist-rims.md) ends four upper panels at the top of the belt and two hip panels at the bottom. We narrowed that belt from 36 to 27 or 18 drawing units, first [keeping the middle fixed](../desk/waist-width.js), then [holding the lower edge](../desk/waist-anchor.js). The latter keeps both hip meshes identical to the control in every pose. We verify all 30 waist ends and use a separate standing reference per build and version. The belt width refers to the vertical span before contouring. These are virtual proportions with 640 units per stature.

All options cleared the standing screen on 13 builds. The two centred options and the 27-unit lower-edge option matched the 13 flagged drawings in the 208 grouped poses. The 18-unit lower-edge option had 15, including two newly flagged drawings with back panel crossings. We kept that failure in the recording comparison.

## Two recordings on 13 builds

| Belt change | Flagged drawings | Cleared | New | Finer model flagged | Finer model new |
|---|---:|---:|---:|---:|---:|
| Full width | 588 | 0 | 0 | 596 | 0 |
| 25% narrower, both edges | 505 | 85 | 2 | 516 | 2 |
| 50% narrower, both edges | 503 | 88 | 3 | 517 | 6 |
| 25% narrower, top only | 576 | 12 | 0 | 587 | 3 |
| 50% narrower, top only | 839 | 17 | 268 | 879 | 300 |

The counts cover separate harness checks on 8,606 drawings. Added and cleared compare each drawing to the full width at the same resolution. Equipment overlaps and panel-to-belt crossings are checked separately. Neither was detected in any of these width comparisons. At 25% narrower with the top moved alone, the original grid suggested a clean improvement. The finer model found three new intersections between the left back panel and the trunk. None of the four alternatives avoided new problems at both resolutions.

[Centred results](../project/waist-width.json) and [lower edge held](../project/waist-anchor.json) use 28 angular samples. [Centred refinement](../project/width-check.json) and [lower edge refinement](../project/anchor-fine.json) use 56. These settings change body tubes and band grids outside the contact arcs. The panel grids, five points per contact arc and four rows per belt stay fixed. The finer check also identifies the body surface involved when a panel or the belt crosses the body. The 25% centred option cleared all 73 left thigh to waist crossings at 56 points, but added hip panel intersections with forearms, hand or thumb. Several flagged surface pairs can occur in one drawing.

## How much can moving interior points help?

A column consists of eight edges. Let S be their total standing length and D the distance between the posed endpoints. The posed path must reach at least D. If D exceeds S, at least one edge has to grow by at least 100 × (D / S − 1) percent. We take the largest positive bound across 30 columns per drawing, or zero if none need to grow. This bound omits shortening, transverse edges, diagonals and obstacles. The observed peak counts absolute percentage changes across all panel edges and diagonals.

| Belt change | Worst lower bound | Observed 95th percentile | Observed worst | Largest absolute length change |
|---|---:|---:|---:|---:|
| Full width | 62.60% | 50.04% | 72.55% | 7.53 |
| 25% narrower, both edges | 57.31% | 47.68% | 71.88% | 8.69 |
| 50% narrower, both edges | 52.73% | 47.77% | 69.64% | 9.54 |
| 25% narrower, top only | 52.73% | 47.77% | 69.64% | 9.54 |
| 50% narrower, top only | 45.21% | 48.04% | 85.61% | 10.19 |

Each column has its own maximum or percentile. The edges and poses can differ. The two middle designs with a 52.73% bound put the upper rim at the same height and have identical upper panels. Hip panel geometry differs. The 25% centred option reduced the relative peak in 8,367 drawings, yet the largest absolute change grew in 2,305. A longer standing edge can reduce the percentage even when the absolute change increases. We keep both measurements.

The [motion sample](rig-replay.md) includes 662 usable times out of 722 scheduled times from one performer. Applying those poses to 13 builds gives correlated drawings. Neither the percentages nor the drawing units establish physical strain, fit, load capacity or coverage across the entire intended wearer range.

## Repeat

The first command works offline. The remaining commands require the local recordings and dependencies described in the replay study. Use fresh output paths. Tests verify source hashes, reproduce the grouped comparisons and reconcile both resolutions against saved controls by build and clip.

```text
node --test scripts/test_waist_width.js
python -B -m scripts.waist_width --output tmp/width-repeat.json
python -B -m scripts.width_check --output tmp/width-check-repeat.json
python -B -m scripts.waist_anchor --output tmp/anchor-repeat.json
python -B -m scripts.anchor_fine --output tmp/anchor-fine-repeat.json
```
