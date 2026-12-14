# Can we resolve the overlaps by adjusting height?

**Height alone leaves crossings, even if each virtual wearer gets an individual setting.** Moving the raised boxes slightly farther behind the body removed the remaining overlaps in these drawings. Keep that version as a comparison for the next simulation. The [movement study](pack-tilt.md) found that even a small tilt can bring overlaps back. [Move the boxes in the dashboard](http://127.0.0.1:8765/#packsize).

These numerical boundaries describe a simplified model with sharp faces and zero thickness on the harness surfaces. They say nothing about the space needed for a real connection, flex, padding, balance or loads. A change smaller than the uncertainty in the model can change a count. Treat these as sensitivity results only.

## Why checking three poses gave the wrong answer

We kept the [deep pair](block-volume.md), both motion assumptions and both mesh resolutions. A rise of zero keeps the box centres at the original height. At 139.3 mm the lower edges align with the original pair. For the lower body we count pelvis, thighs and thigh bands. The waist band is counted separately.

The [first comparison](../project/pack-rise.json) covered all 7,910 complete recorded times on 13 example builds and three poses on 5,428 survey models. Each number below is the first rise in whole millimetres with no lower-body overlap in that group. The two grids use 28 and 56 points per ring.

| Drawings | Panel rotation, 28 / 56 | Torso, 28 / 56 |
| --- | ---: | ---: |
| All complete frames on the 13 examples | 110 / 111 | 90 / 90 |
| Survey, standing and right step | 0 / 0 | 0 / 0 |
| Survey, bent elbow | 126 / 127 | 103 / 104 |

A rise of 127 mm looked sufficient for lower-body overlaps. It left the same 18 shoulder and one waist cases in the [full replay](pack-frames.md) as the higher position. The estimated standing centre of mass rose only 2.4 to 3.6 mm less than at full height across the [three wearer masses](pack-offset.md).

The bent-elbow and step examples underestimated the lower-body threshold on 12 of the 13 builds. On one build the two representative poses needed 26.4 mm while the full replay needed 110.4 mm. The three recorded moments setting the largest rise for individual builds were frames 7 and 14 of 01_04 and frame 1,383 of 01_02. Including the remaining shoulder cases added frames 1,238 and 1,239 of 01_02. Indices start at zero.

## Five harder poses changed the decision

The [expanded comparison](../project/pack-challenge.json) transferred those five postures to the survey models. These are deliberately selected challenges from one performer. Each model counts once if either motion or grid flags any of eight poses. A different estimate of pelvis direction uses the [extra waist marker](pack-frames.md) in the three poses from 01_02. All other postures stay the same.

| Survey result | Original estimate | Extra marker |
| --- | ---: | ---: |
| Lower-body overlaps at 127 mm | 41 | 37 |
| First whole mm without lower-body overlaps | 139 | 135 |
| Models with any overlap at 139.3 mm | 3,611 | 114 |
| Models with no single height that works across all poses | 3,516 | 110 |

At 127 mm the original estimate showed pelvis overlaps on 40 models and right thigh overlaps on four, with three models counted in both regions. At 139.3 mm the remaining flags involved the left shoulder strip, waist band and right back panel. Even the extra marker leaves crossings that the 13 examples missed. Neither estimate is ground truth. The counts cannot estimate how common these problems would be in people.

For the [individual adjustment test](../project/pack-adjustment.json), we allowed a perfect choice anywhere from 0 to 139.3 mm per model, fixed across poses. With the original estimate, 3,347 models had at least one region with overlaps throughout the range. A further 169 had conflicting restrictions on height. The best individual choices recovered 95 models relative to the highest position. Every surveyed mass band from 60 to 120 kg still contained unresolved cases. This optimistic comparison has access to every tested pose in advance. It does not supply an adjustment rule at donning.

## Change the distance behind the wearer

With height fixed at 139.3 mm we varied only the distance behind the back along the boxes' local rear axis. The [results](../project/pack-rear.json) count survey models separately from individual replay drawings. The replay uses the original pelvis estimate throughout.

| Extra distance in the drawing | Survey, original | Survey, extra marker | Full replay, panel rotation | Full replay, torso |
| --- | ---: | ---: | ---: | ---: |
| 0 mm | 3,611 | 114 | 18 | 1 |
| 4 mm | 649 | 0 | 0 | 0 |
| 5 mm | 331 | 0 | 0 | 0 |
| 10 mm | 2 | 0 | 0 | 0 |
| 11 mm | 0 | 0 | 0 | 0 |

The last two survey flags at 10 mm involved a shoulder strip and the waist. At 11 mm the standing centre of mass moves an estimated 3.2, 2.6 or 2.1 mm farther back for wearer masses of 60, 90 or 120 kg. This assumes the same 35.3 kg group translates together within the 62.1 kg retained equipment estimate. It excludes any mass required to maintain that position.

The model leaves an empty gap between the gear and the harness. This removes geometric intersections without modelling what holds the gear there. The survey check covers only eight poses. The complete motion check covers only 13 example builds. Neither tests all builds throughout both recordings. Next check whether the new position holds up on other movements and when the boxes move relative to the harness.

## Method and reproduction

The [interval calculation](../scripts/rise_windows.js) clips each triangle against the four fixed side planes perpendicular to the two unchanged coordinates. Projecting that clipped polygon onto the translation axis gives an interval. Extending it by the box half-length in both directions gives the open interval of translations where the surface enters the box. We preserve the existing numerical tolerance and exact touches. The rear comparison swaps the axes and repeats the calculation. The individual height test checks the union of all forbidden intervals and accepts an uncovered point even if it has no margin.

We compared the height sweep to direct mesh clipping at ten positions and checked all previous centred, halfway and raised controls where available. The rear sweep reproduces the raised overlap counts at zero displacement. Both use the same unoccupied geometry. Only aggregate reports and synthetic example results are saved.

Use the [replay environment](pack-frames.md) with the paired [survey inputs](rig-profiles.md). Run at the repository root using fresh output paths. Commands check the committed input reports. Each of the four studies recomputes its own inputs and may take several minutes.

```text
python -B -m scripts.pack_rise --output tmp/new-rise.json
python -B -m scripts.pack_challenge --output tmp/new-challenge.json
python -B -m scripts.pack_adjustment --output tmp/new-adjustment.json
python -B -m scripts.pack_rear --output tmp/new-rear.json
node --test scripts/test_rise_windows.js scripts/test_pack_rear.js
python -B -m unittest scripts.test_pack_rise
```
