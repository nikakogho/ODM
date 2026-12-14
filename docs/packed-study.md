# Can the short model balance without moving the contacts vertically?

**Yes, at rest, with very little room for error.** On the short 60 kg model the new layout clears the movement drawings and has a static solution under both equipment mass estimates. With the heavier estimate the weaker contact carries at best 10.19% of the wall force against a 10% minimum. The result relies on the hip reference, the assumed position of the remaining upper weight and a setting near the edge of the adjustment range.

[Compare the drawings](http://127.0.0.1:8765/#carried) | [Placement and clearance results](../project/packed-layout.json) | [Static checks](../project/packed-results.json) | [Earlier layout](adjust-study.md)

## What changed

The earlier search placed one group at a time. We now compare the groups together. The battery rises towards the shoulders, the gear pair moves down and the two other pairs turn. The four front boxes stay fixed. Checking the selected footprints directly against the moving triangles lets the rear groups move 0.23 to 1.46 mm closer than the rounded surface map permits.

| Short 60 kg model | 23.26 kg in upper boxes | 23.46 kg in upper boxes |
|---|---:|---:|
| Earlier arrangement | 0.067 mm short | 2.449 mm short |
| Best score on the 2 mm grid | 9 of 9 settings balanced | 0.500 mm short |
| Same footprints, refined depths | 9 of 9 settings balanced | 2 of 9 settings balanced |
| Best weaker contact share after refinement | 12.25% | 10.19% |

Shortfalls measure the upper load centre's distance behind the necessary depth at its height. The count covers nine depth positions at one angle. The two mass estimates describe the same equipment inventory on one synthetic shape. They do not represent opposite ends of the 60–120 kg wearer range.

The test keeps 16 kg centred below and 24 kg above. For the main comparison we assigned the last 0.74 or 0.54 kg to the four front boxes' mass centre without giving it volume. Neither estimate works if that weight sits at the waist. For the heavier estimate, moving just the unassigned 0.54 kg back by 13 mm at unchanged height would move the upper centre back by 0.2925 mm. This exceeds the 0.2816 mm left above the necessary depth. We have no measured placement to support that precision.

## What we verified

**Clearance.** Both arrangements were replayed with and without a 1 mm allowance on every rear face, with the original box sizes in front. The allowance leaves at least 2 mm between rear boxes. Neither mesh resolution showed a surface intersection on the short shape in standing, the 16 selection poses or the 7,910 recorded instants. On both broader shapes the layouts overlapped in every recorded instant. They need their own settings. The two clips come from one performer and also supplied the selection data. This screen misses movement between frames, complete enclosure and anything absent from the drawing.

**Wall adjustment.** The [static solver](../scripts/packed_balance.py) uses the archived rigid contact pair. We sampled world depth from -20 to +20 mm in 5 mm steps at -0.01999 rad, just inside the 0.02 rad rotation limit. At each pitch trial it recomputed the local offset to keep vertical displacement zero in world coordinates. We solved the pitch equations with both contacts active, then reconstructed the required wall force and moment from gravity and the line loads. The [existing registration routine](../scripts/body_balance.py) independently recovered the setting from that force and moment. The [original contact and joint laws](../scripts/posture_balance.py) checked the resulting equilibrium.

The two estimates share the +15 and +20 mm settings at different solved pitches. At +15 mm the heavier estimate gives only 10.00093%. At +20 mm the closest modelled box remains over 200 mm from the wall in both solutions. Force, moment, joint and contact residuals are below 0.0000001 in their respective units. All the main solutions use the hip reference. The waist convention misses the necessary depth. Failure to find a root at one sampled setting by itself cannot exclude other settings.

**Scope.** These are unoccupied equilibrium calculations. The movement drawings check geometry separately. We have not initialized the moving model with the new load distribution, demonstrated stability after a disturbance, established the adjustment mechanism or accounted for all installed mass. The 16 kg lower allowance still includes 13.4 kg without a layout. This is insufficient evidence for human use.

## How we checked the grid optimum

Let Y and Z be the height and forward position of the upper load centre in millimetres. The [depth-only restriction](../scripts/adjust_registration.py) gives a concave lower bound on Z as a function of Y. Adding 0.06185 Y preserves concavity. Evaluating both ends of the full height interval for both joint references shows that **Z + 0.06185 Y must reach at least -54.481715 mm**.

The [joint search](../scripts/packed_search.py) maximises this score on the [archived short surface](../project/adjust-layout.json) with 1 mm per rear face. It considers the grid positions and axis permutations of the mirrored pairs and centred battery. It also allows each group to move back from the map.

1. Use the earlier feasible packing as a score to beat. As in the [rear study](rear-study.md), assign nonnegative prices to points on a plane 148 mm behind the waist. Each price can be charged to at most one positive-side volume. Add the price total back once. This gives an upper bound even if the optimiser that found the prices stopped early.
2. A competing group cannot give up more than the entire difference between the upper bound and the earlier score. Even the best score for retreating behind the plane falls below this cutoff for each of the three pairs. Their rear faces already lie behind the plane. Every competitive pair must therefore cross it. Prune only options that cannot recover the deficit.
3. The three pairs must now have disjoint padded footprints on that plane. For each gear and limiter placement, intersect their two sets of compatible brake placements. Keep the highest scoring compatible brake. Stop a sorted scan only when even the independent best remaining scores cannot improve the result.
4. Allow the battery its independent best position. It fits the winning triple, so the bound is attained. Both estimates select the same arrangement. The grid optima are -52.205838 and -54.976488 mm. This rules out the heavier case **on that grid**.

The [refinement](../scripts/packed_clip.js) clips each triangle to the selected padded rectangles and takes the most restrictive depth across mirrored partners, poses and resolutions. It rounds back to 0.01 mm and checks the boxes again. This changes the depth constraint, so the earlier grid exclusion no longer applies. No optimum is claimed over arbitrary continuous placements.

## Next check

Rebuild the short model's initial state using the revised mass centres and inertia, keeping the lower assumption explicit. Compare its recovered contact positions and forces with these equilibria before running any timed simulation.

## Reproduce

Use Python, NumPy, SciPy, Node, ezc3d and the [verified motion inputs](rig-replay.md). Use fresh output files. The results stage reads the committed placement report. The tests reproduce the search from stored prices and surface data, check the compatibility search against enumeration and repeat the registered equilibrium calculations. Regenerating triangle limits and replay counts needs the motion inputs.

```sh
python -B -m scripts.packed_layout --output tmp/layout.json
python -B -m scripts.packed_results --output tmp/static.json
python -B -m unittest scripts.test_packed desk.test_server
node --test scripts/test_packed_clip.js
```
