# Can we keep adjustment simple?

**Keep the nine existing size settings as a comparison. Test two extra settings against recorded motion before adopting them.** Of 5,428 virtual builds, 1,009 improved on both standing checks with these options. Through 16 poses, 772 retained both improvements and 237 got worse on at least one check. All 178 that got worse on both had selected the shorter option.

[Compare the shorter and longer choices](http://127.0.0.1:8765/#sizes). The question is how much the drawn panels would have to change length from one fixed reference. This calculation leaves the mannequin, equipment and harness surfaces unchanged. It cannot establish physical fit, how to make an adjustment, how many adjustments a person can operate, cost, load capacity or safety.

## Why look beyond nine settings?

The [earlier comparison](band-settings.md) used 13 synthetic examples. We evaluated the current drawing with the curved belt and current thigh position on the [5,428 paired survey builds](rig-profiles.md) in the 60–120 kg range. Each build uses one standing pose and [16 representative poses](rig-poses.md). The survey provides proportions. No equipment mass enters this calculation.

There are six panels. Each has five lengthwise paths of eight segments each. We compare all 30 paths and, separately, all 840 mesh edges including diagonals. For each length we calculate the absolute difference from the target as a percentage of that target. Each build contributes its largest error while standing and its largest error over the 16 other poses. Shortening and lengthening both count. A panel can have the right total length and still have distorted sections.

We use the middle example as the reference and undo the common drawing height by scaling all distances by stature divided by 640. This also scales arbitrary offsets. A setting is a set of target lengths, held fixed after standing. We select the smallest maximum standing error for the stated check. Ties prefer the earlier, smaller setting. With independent choices we minimize each family's error separately. The motion score never enters the choice.

| Nine combinations | Median standing path error | Median standing edge error |
| --- | ---: | ---: |
| Nine linked upper and lower sizes | 4.79% | 8.42% |
| Three upper by three lower sizes | 4.16% | 9.86% |

[Each column selects for its own check](../project/path-menu.json). Both ranges span 90–110% of the reference. Splitting helped path error on 1,898 builds and hurt 1,613. It helped edge error on just 421 and hurt 3,249. The two ways of measuring the drawing point in different directions.

## Change the two regions at different rates

For one family of panels, the best unlimited uniform scale is the midpoint of the lowest and highest observed ratios to the reference. That midpoint fell outside the old range on **2,484** builds for upper paths and **213** for hip paths. Upper panel height in this drawing depends on the difference between chest and navel landmark heights. The distance to the thigh bands depends partly on fixed proportions in the model. These counts describe the model and do not tell us how much adjustment a real harness needs.

We [compared 20 menus](../project/path-span.json) of nine choices each. The upper range varied from ±10% to ±40%. We moved the lower target by the same fraction, half, a quarter or zero. A fifth option independently paired three upper choices with three lower choices spanning ±10%. With upper ±20% and lower ±5% linked, selecting for path error cut the 95th percentile from 19.74% to 10.70%. But the edge error at that percentile rose from 25.14% to 32.35%.

To see whether the extra width change explained the tradeoff, we [changed the lengthwise component](../project/path-axis.json) of each reference panel only. Its axis runs between the ends of the middle column. Each vertex moves along that axis in proportion to its projection. We then recompute all path and edge targets from the same changed grid. The uniform control reproduced the earlier summaries. Here all choices minimize standing path error.

| Setting | Standing paths, 95th percentile | Standing edges, 95th percentile | Moving paths, 95th percentile |
| --- | ---: | ---: | ---: |
| Original linked sizes | 19.74% | 25.14% | 61.24% |
| Lengthwise ±20% upper, ±10% lower | 11.23% | 21.06% | 56.64% |
| Lengthwise ±20% upper, ±5% lower | 10.71% | 21.06% | 57.29% |
| Lengthwise ±30% upper, ±7.5% lower | 8.16% | 19.78% | 58.46% |

The aggregate improvement hides losses on individual builds. Even the first lengthwise alternative worsened at least one standing check on 2,384 builds. Choosing for edges instead changes the comparison. For example, the first lengthwise alternative increases median standing edge error from 8.42% to 9.46% with that choice rule.

## Offer two alternatives only when both checks improve

Start from the original linked choice that minimizes standing path error. Switch only if both standing checks improve strictly. If more than one alternative qualifies, use the one with the smallest path error. The [paired comparison](../project/path-fallback.json) also reports what happened when all nine extra positions were available.

| Two additional lengthwise targets | Switched | Both better in motion | Either worse | Both worse |
| --- | ---: | ---: | ---: | ---: |
| ±20% upper, ±10% lower | 1,009 | 772 | 237 | 178 |
| ±20% upper, ±5% lower | 1,238 | 879 | 359 | 279 |
| ±30% upper, ±7.5% lower | 673 | 358 | 315 | 299 |

The first pair has the fewest reversals of these three. Of 799 shorter choices, 213 got worse in motion on at least one measure. Of 210 longer choices, 24 did. Errors across all poses can still be large. The largest increase in peak edge error relative to the original choice was 14.57 percentage points.

**Next comparison.** Keep the first pair as a candidate. Check shorter and longer separately on recorded motion with a fixed standing choice and a matched original control. Preserve losses on individual builds. These options were explored on the same survey, and the representative poses came from the same clips. This is an exploratory model comparison without independent validation.

## Reproduce

Use the [verified survey sources](rig-profiles.md), Node and Python with NumPy. The short commands below use fresh destinations. Each regenerates the inputs it needs. The later studies check the earlier reports. The 95th percentile uses nearest rank. Extremes over the 16 poses give the same maximum relative error as scoring every observation with the same positive target. The tests also compare the two mesh resolutions on all 13 synthetic builds.

```text
python -B -m scripts.path_menu --output tmp/path-menu-repeat.json
python -B -m scripts.path_span --output tmp/path-span-repeat.json
python -B -m scripts.path_axis --output tmp/path-axis-repeat.json
python -B -m scripts.path_fallback --output tmp/path-fallback-repeat.json
node --test scripts/test_path_axis.js
python -B -m unittest scripts.test_path_axis
```
