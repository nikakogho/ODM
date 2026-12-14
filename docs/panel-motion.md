# Why a back panel appeared to double in length

**Keep a second drawing with the points redistributed.** The largest change in a single mesh edge fell from 100.54% to 57.51% when we moved the interior points along their existing paths. We kept the chest and waist endpoints fixed in each pose. The change in the original drawing cannot be interpreted as a requirement for fabric stretch.

[Compare the back panel](http://127.0.0.1:8765/#panels). The three strips show one edge of the left back panel divided into eight sections. Gold marks the section nearest the waist. The example comes from a grouped pose. The larger extremes below come from individual recorded poses.

## What makes up the change?

We drew the same 662 sampled poses on each of [13 synthetic builds](rig-profiles.md). Each upper panel has five lengthwise paths. For a path with endpoint distance C and total length P, any section of length L is the sum of three quantities.

- The average straight distance per section is C / 8.
- The extra distance along the curve contributes (P − C) / 8.
- The local difference from equal spacing is L − P / 8.

We subtract the corresponding standing values, then divide each difference by that section’s standing length. The signed contributions sum to the section’s percentage change. This is an accounting identity. The terms can offset one another and do not represent independent causes.

| Largest absolute change by side | Signed change | Endpoints | Extra distance along curve | Local spacing |
|---|---:|---:|---:|---:|
| Right front, short build | −61.61% | −49.72 | +0.15 | −12.05 |
| Left back, larger waist and shorter back | +100.54% | +42.23 | +11.52 | +46.79 |

The last three columns are percentage points, rounded separately. Both extremes occurred in the right-step group of clip 01_02. On each drawing we selected the section with the largest absolute change at the front and again at the back. The endpoint term was largest in all 8,606 front cases and 8,592 back cases. In the remaining 14 back cases local spacing was largest.

The final adjustment around the torso raised the largest front change from 51.18% to 61.61%. It left the 100.54% back extreme in place. The [diagnostic](../scripts/panel_motion.js) compares each stage with its own standing geometry and retains both winners in the [results](../project/panel-motion.json).

## Test a different drawing

For each column we recorded where the interior points fell as fractions of the standing path. In each pose the [alternative drawing](../desk/panel-spacing.js) puts those points back at those fractions along the posed path. Halfway uses the midpoint between original and target distances along the path. Reconnecting the points can cut corners and change the surface. The standing shape, endpoints, lower panels, bands and body remain unchanged.

The score is the largest absolute change from standing across all 840 panel edges including diagonals. Keep a comparison if it reduces the maximum without raising the 95th percentile or introducing a tracked harness issue or equipment overlap. Both changes met that rule overall, on each build and in each clip.

| Drawing | Median | 95th percentile | Maximum | Smaller peak | Larger peak | Tied |
|---|---:|---:|---:|---:|---:|---:|
| Original | 20.21% | 48.60% | 100.54% | — | — | — |
| Halfway | 20.21% | 43.77% | 77.15% | 3,508 | 1,370 | 3,728 |
| Standing proportions | 20.21% | 40.96% | 57.51% | 3,630 | 1,520 | 3,456 |

The final option reduced the peak by more than one percentage point in 1,037 drawings. One drawing worsened by more than one point, by 1.03 points on the smaller-thigh build. The small differences count as changes above a tolerance of 0.0000001 percentage points. The original drawing remains the viewer control.

## Check the intersections separately

The [paired replay](../project/panel-spacing.json) reproduced the same 591 harness issues and zero Turn only equipment overlaps across the same drawings. A separate [contact check](../project/panel-pairs.json) compared all six connecting panels against the body, themselves and each other with 28 and 56 points per body ring. At each resolution 40 drawings had an intersection involving a panel. The individual surface pairs were unchanged by either spacing choice. All involved hip panels and hands, thumbs or forearms. Those 40 drawings are part of the larger harness count. The finer check only changes body resolution. It does not recheck every band or equipment surface.

**Next address the distance between ends.** The largest shortening anywhere in the respaced mesh was still 49.60%. Test whether the assumed torso motion contributes to these changes before drawing conclusions about a new layout. These are geometric comparisons on two clips of one performer. They do not measure human fit, protection, load or material response.

## Reproduce

Use the [local clip inputs](rig-replay.md) with the [runner](../scripts/panel_motion.py), [spacing worker](../scripts/panel_spacing.js) and [pair worker](../scripts/panel_pairs.js). Each command uses a fresh path and checks its archived dependencies. The last command runs offline.

```text
python -B -m scripts.panel_motion --output tmp/motion-repeat.json
python -B -m scripts.panel_motion --study panel_spacing --output tmp/spacing-repeat.json
python -B -m scripts.panel_pairs tmp/pairs-repeat.json
node --test scripts/test_panel_motion.js scripts/test_panel_spacing.js scripts/test_panel_pairs.js
```
