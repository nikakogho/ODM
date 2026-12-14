# The pull points cleared the arms, but the supports still cross them

**[A wider search found two clear centrelines](end-routes.md) and [startup has since been repeated](high-start.md).** Moving the endpoints up reduced arm crossings by about a third for the best bend in the wider replay. Every one of the twelve routes still crossed an arm. The next comparison needs to change both how the route leaves the waist and how it reaches the pull point.

[Compare the routes on the dashboard](http://127.0.0.1:8765/#overview) | [Results](../project/high-paths.json) | [Endpoint comparison](pull-locations.md)

## The two checks favour different bends

Each pair gives the number of drawings with a crossing at the 60 kg and 120 kg wearer starts respectively. Gear stays at a hypothetical 40 kg in the reference starts. All heights are relative to the original waist points.

| Virtual path | Supports against arms, all usable motion | Complete path against body, matched at wall |
|---|---:|---:|
| 30 cm pull, low bend | 1,184 / 1,184 | 40 / 56 |
| 45 cm pull, low bend | **791 / 793** | 43 / 56 |
| 45 cm pull, high bend | 1,155 / 1,158 | **8 / 12** |
| Drawings compared | 100,984 / 100,984 | 15,173 / 15,913 |

Both bends shown here are 30 cm behind the original lower point in the virtual drawing. One stays at waist height and the other is 30 cm higher. Choosing only by the wall subset would hide many waist crossings. In the wider check even picking the best fixed bend separately for each body shape still leaves 753 and 755 crossings at the higher pull points.

## What blocks every alternative?

At 45 cm, **147 and 139 drawings** had a conflict for every bend. They split cleanly into two groups.

- In recording 01_02, 54 drawings at each start blocked every first segment from the waist.
- In recording 01_04, 93 and 85 drawings blocked every second segment approaching the pull point.

The best first segment and the best second segment end at different bends. Even ignoring their missing connection leaves 274 and 277 conflicts. Adding a connector between those two bends alone cannot solve this. Check for a clear way out of each end first. Stop searching this family if an endpoint itself is occupied. A finite set of failed directions cannot rule out every possible path.

In the matched wall comparison, four and five drawings blocked every route at the higher points. The free lines had zero detected body crossings there. The remaining conflicts involved the supports and arms. For the low bend, only one and zero of the 43 and 56 flagged drawings respectively showed a conflict under all three shoulder assumptions. The disagreement matters. This is a screen for design alternatives, not a prediction of human injury or a clearance guarantee.

## What was measured

We reused the [waist registration](arm-gaps.md), [corrected remote endpoints](endpoint-review.md) and [twelve bends](fixed-bends.md). Each shape stays fixed in pelvic coordinates. The 30 cm arm check reproduces the earlier results for every option. Each drawing represents one frame on one synthetic build. A crossing on either side in any shoulder model counts once. Models may disagree across options.

- **All motion.** Two recordings of one performer, 7,768 usable frames and 13 synthetic builds. Both support segments are tested against arms, hands and thumbs. No wall, free line or other body parts in this count.
- **Wall subset.** Only 22,009 and 22,932 drawings had wall registration. We retained those with the body and paths on the permitted side of the wall for every shoulder assumption, height and bend. This left 1,336 and 1,412 distinct frames with at least one build. We checked both supports and both free lines against the modelled body. The virtual wall placement is assumed. Excluded scenes are unknown.
- **Synthetic controls.** All 13 standing drawings and the 69 and 79 other wall-compatible pose drawings had zero crossings. Movement supplied counterexamples. Doubling mesh resolution preserved the split by recording, the lowest arm totals, and the two higher-point wall totals shown above. Wall denominators changed to 15,166 and 15,910.

These are zero-thickness line intersections with drawn surfaces. A line entirely inside a volume can evade a surface check. The [point test](pull-occupancy.md) checked containment separately for the pull points. Equipment volume, line deflection, forces during movement, true body shape, fit and feasibility remain unresolved.

## Reproduce

Use the local archives and dependencies in the [arm study](arm-gaps.md). Run `python -B -m scripts.high_paths --original tmp/roll-cases-299 --raised tmp/raised-cases-304 --output tmp/check-high.json`. Repeat with a fresh output and `--resolution 64`. For the recording split, call `scripts.test_high_paths.audit_clips` on the result of `scripts.high_paths.measure` before summarising. Run `python -B -m unittest scripts.test_high_paths` for the published summary checks.
