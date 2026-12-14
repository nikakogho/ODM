# What catches under the arm?

**Lower both edges at the sides in the next full-body comparison.** Two virtual shapes cleared all 261 remaining chest crossings in 8,606 sampled drawings. Lowering the sides preserved more of the band surface than trimming the top. Both shapes still crossed an upper arm on 169 of 5,428 standing survey builds.

Open **What catches under the arm?** on the [dashboard](http://127.0.0.1:8765/#overview). The section cuts through the torso and right upper arm of the middle example. Its arms are five degrees closer to the torso to make the difference visible. The totals below the diagram use the original arm assumptions, independently of the illustration.

## Why narrowing alone had little effect

We traced which triangles crossed the arm, keeping the original mesh connected. Each chest band has a thin upper rim, a broad middle and a thin lower rim. A drawing can appear in several columns.

| Narrowed band | Any | Upper rim | Middle | Lower rim | Upper rim alone |
| --- | ---: | ---: | ---: | ---: | ---: |
| Standing survey | 1,705 | 1,705 | 1,227 | 4 | 478 |
| Sampled motion | 261 | 261 | 55 | 0 | 206 |

Before the model expanded the narrower band around the trunk, it crossed the trunk in every sampled drawing and crossed the upper arms in none. Following the trunk cleared those trunk crossings but brought the top of the band back into the arms in 261 drawings. The same change introduced 1,554 arm crossings in the survey. In 1,550 of those cases the uncorrected band had crossed the trunk.

## Two alternatives at the same upper edge height

The comparison starts with [narrower sides](arm-sections.md). We curved the upper edge down by up to a quarter of the drawn band height at each side, tapering the change to zero before the front and rear panel ends. **Lower sides** moves the bottom edge down by the same amount. **Trim top** keeps the bottom edge in its original position. Both versions still follow the trunk.

| Check | Narrow sides | Lower sides | Trim top |
| --- | ---: | ---: | ---: |
| Standing chest crossings, 5,428 builds | 1,705 | 169 | 169 |
| Median change in standing band area | Reference | −1.06% | −7.28% |
| Chest crossings in sampled motion | 261 | 0 | 0 |
| Any harness issue in sampled motion | 1,375 | 1,164 | 1,164 |
| Equipment overlap in sampled motion | 0 | 0 | 0 |

Both alternatives cleared 211 whole-harness flags and introduced none. The other 50 drawings with an original chest crossing still had another issue. The motion comparison used closer shoulders, original thigh bands, no waist shift and the fixed equipment in **Turn only**. The areas sum the triangles on the chest band. They do not measure contact area, pressure or support.

## Two checks on the zero count

**Every complete recorded frame.** We checked the chest band against the upper arms at all 7,910 complete frames of the same two clips on 13 example builds. Narrow sides had 3,147 crossings across 102,830 drawings. Both alternatives had zero. This additional check covers upper arms only. Both clips come from one performer.

**Different arm assumptions.** The standing survey gives a different result. The two alternatives flagged exactly the same records within each comparison. Neither introduced a new arm crossing relative to narrow sides at that size and pose.

| Arm size assumption | 5° closer | Original angle | 5° wider |
| --- | ---: | ---: | ---: |
| Original | 1,178 | 169 | 19 |
| Relative arm sizes | 1,442 | 314 | 47 |
| Survey median | 307 | 25 | 4 |
| Individual flexed measurements | 477 | 50 | 10 |

Keep the [arm assumptions](arm-sections.md) visible. The results do not establish physical fit across 60–120 kg. The next comparison should include the [resized thigh bands](leg-gap.md) and both arm directions before selecting a combined drawing. The separate [120 kg balance check](carried-peak.md) still fails.

## Reproduction

Use the pinned [survey](rig-profiles.md) and [replay dependencies](rig-replay.md). The four commands below write [crossing locations](../project/chest-edges.json), [paired shape comparisons](../project/chest-shapes.json), [all-frame upper arm checks](../project/chest-between.json) and [arm size sensitivity](../project/chest-sizes.json). Raw trajectories and survey records stay out of the exports.

```powershell
python -B -m scripts.chest_edges
python -B -m scripts.chest_shapes
python -B -m scripts.chest_between
python -B -m scripts.chest_sizes
node --test scripts/test_chest_edges.js scripts/test_chest_shapes.js
```
