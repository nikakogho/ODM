# The pull point itself can obstruct the arm

**Changing the bend cannot resolve every conflict.** In about 77% of the scenes where all twelve supports crossed an arm, at least one pull point lay inside or on a drawn arm. The rest still need a better path to the point. We are comparing [other point locations](pull-locations.md) before changing the supports again.

[Full results](../project/pull-occupancy.json) | [The twelve bends](fixed-bends.md) | [Movement and wall assumptions](arm-gaps.md)

| Virtual replay | 60 kg start | 120 kg start |
|---|---:|---:|
| Every bend crossed an arm | 631 | 628 |
| Point inside or touching in those scenes | 485 | 484 |
| Both points clear but all bends crossed | 146 | 144 |
| Point blocked under all three shoulder models | 33 | 34 |
| Point blocked or within 10 mm of the arm | 775 | 771 |

Each column covers the same 100,984 scenes from 13 synthetic shapes and 7,768 frames of two climbs by one performer. This is an arm-only check. It excludes the wall and free lines. The 60 and 120 kg labels identify starting geometries with a hypothetical 40 kg carried load. They say nothing about the recorded person's mass. All thirteen shapes had a conflict. The flags span 105 and 104 distinct frames respectively, with more on the left. Counts within 10 mm are sensitivity checks. There is no physical clearance threshold here.

## What counts as inside?

The earlier check found intersections along the support. A point entirely inside an arm can be far from the nearest surface. To distinguish that case we closed the two open ends of each virtual upper arm, forearm, hand and thumb with flat triangles. We tested both endpoints against both arms across all three shoulder models, recording the smallest distance to the closed triangles. A negative distance denotes containment. We counted contact within a numerical tolerance of 0.0000001 mm, or containment under any model, once per scene.

A horizontal slice through the mesh gives a polygon including the diagonal of each triangulated strip. A second calculation sums the solid angles of the triangles to check that every flagged interior point lies inside. Independent tests cover exterior points and contacts with the added caps. Doubling the circumference sampling from 32 to 64 changed the counts from 485 and 484 to 490 and 488. The caps are a modelling choice. The figures remain synthetic and adjacent frames are correlated.

The upper arm was involved in 450 and 449 scenes. The forearm was involved in 43 and 42, with some overlap. Neither hand nor thumb contained a point at these settings. A different model can change these results, and the animation between recorded frames was not tested.

## Reproduction

Use the [local replay dependencies](arm-gaps.md). Run `python -B -m scripts.pull_occupancy --original tmp/roll-cases-299 --raised tmp/raised-cases-304 --output tmp/new-occupancy.json`, then repeat with a fresh output path and `--resolution 64`. Run `node scripts/test_pull_occupancy.js` for the mesh checks. The standard run also reproduces the complete [previous bend table](../project/fixed-bends.json).
