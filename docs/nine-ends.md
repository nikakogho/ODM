# Why going wider has limits

**The 1.44 m wide frame cleared the arm positions used to choose it. The other climb still exposed conflicts.** Across all nine body and wearer combinations, some arm positions intersected the upper supports at every tested support level. Keep the wide frame as a comparison and revisit how the supports connect.

[Dashboard](http://127.0.0.1:8765/#overview) | [Endpoint results](../project/nine-ends.json) | [Path comparison](../project/nine-via.json) | [Five load levels](../project/nine-persist.json)

## What blocked the old layout?

The [previous check](nine-spacing.md) found 456 arm positions crossing a lower support on the tall 120 kg model in the second clip. Four of those positions placed a line origin inside an arm. No change to the path between unchanged endpoints can remove those four. Both meshes found the first example at index 2552, with the point more than 6 mm inside the left upper arm. The [cross-section and winding checks](../scripts/nine_ends.js) agreed. Neither wall endpoint convention placed a tip inside an arm in the wall-clear drawings.

We [compared nine lateral spacings](../scripts/nine_ends.py), keeping the remote line ends and wall points fixed. The first sampled spacing to clear both lines and the upper links on the tall drawing in this clip moved each origin 110 mm outward from the earlier reference. This gave 1.035 m between origins. Even the widest straight layout still crossed arms.

## Did a bend help?

At that spacing, the [comparison](../scripts/nine_via.py) tested 18 bent lower paths and a straight control. Only one cleared the tall model on the second clip at mesh 32. It also won when limited to positions where the arms cleared the wall in all 19 comparisons. We froze the path and used the first clip as a separate check. Both recordings come from one performer.

| Shape at 120 kg | Arm directions from | Comparable positions | Straight conflicts | Bent conflicts |
| --- | --- | ---: | ---: | ---: |
| Tall | Second clip | 3,077 | 275 | 0 |
| Tall | First clip | 1,990 | 169 | 19 |
| Middle | Second clip | 3,377 | 138 | 0 |
| Middle | First clip | 2,406 | 83 | 20 |

The table uses mesh 64 at 25% vertical support. Each row uses the same wall-clear positions for both paths. For the first clip we count the paired positions once, then add the single-estimate positions. Both waist estimates gave the same totals. The [geometry check](../scripts/nine_via.js) includes both wall tip conventions. A frame counts once even if multiple objects intersect the arms.

On the tall model, the bent layout still had four lower and 15 upper support conflicts on the first clip. One right-hand conflict at frame 1283 occurred with 160 mm of clearance to the wall. Holding the arms clear of the wall alone does not solve the problem.

## How much depended on posture?

We [repeated the first clip comparison](../scripts/nine_persist.py) at 5%, 25%, 50%, 75% and 100% vertical support, using three shapes crossed with 60, 90 and 120 kg wearer mass. The [matched check](../scripts/nine_persist.js) keeps arm positions clear of the wall at all five levels. Even the case with the fewest persistent upper conflicts had four among the paired positions. On the tall 120 kg model, 17 of 1,790 paired positions still hit a support at all five levels.

Scaling the historical frame allowance by path length leaves only 0.54 kg unassigned in the separate 30 kg equipment comparison. The short 60 kg shape has 0.93 mm of standing heel margin with that mass centred. Placing it at the rear plane loses the flat start. All nine estimates reached the static full-support criterion. Width is the span of the virtual centrelines. The supports have no thickness. The straight lines use the nominal 11 mm diameter.

These checks transfer arm directions to fixed stances. They do not replay a loaded climb, predict injury or establish fit. The next question is whether the upper crossings involve the wall points themselves or the assumed direct links. This matters before spending more of the mass allowance on extra bends.

## Reproduce

Use the previous replay inputs and fresh paths. Each calculation checks the preceding tracked results.

```powershell
$env:PYTHONPATH="tmp/pose-study"
python -B -m scripts.nine_ends --output tmp/ends-repeat.json
python -B -m scripts.nine_via --output tmp/via-repeat.json
python -B -m scripts.nine_persist --output tmp/persist-repeat.json
python -B -m unittest scripts.test_nine_ends
```
