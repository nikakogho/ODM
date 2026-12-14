# Can the equipment fit inside the two blocks?

**The old blocks are much too small for the archived estimates.** Together they hold 5.71 L. Even the two drum placeholders alone take 18.27 L. Retain the small pair as a control. The larger alternatives reveal body and harness crossings that the old comparison missed.

**Follow-up.** The [full replay](pack-frames.md) found 18 left shoulder crossings between the sampled times with the raised deep pair. The [mass comparison](pack-offset.md) covers the change in centre of mass.

[Compare the equipment sizes](http://127.0.0.1:8765/#packsize). The same build and camera show both sizes. The bent-elbow example shows a block crossing the left thigh. Several limbs and the torso change pose together, so the elbow itself cannot explain the effect.

## What is being compared?

The [fixed viewer](fixed-motion.md) draws a pair of rear blocks. Multiplying each full dimension by the build's stature divided by 640 converts it back to millimetres. The [check](../scripts/block_volume.js) gives 140.4 × 221.4 × 91.8 mm per block on all 13 synthetic builds. The box count has no relationship to the number of motors or batteries.

We used the same 17 entries as the [35.337 kg drive, holding and electrical subtotal](carried-mass.md). The other 26.806 kg of retained estimates are outside this space comparison. The [archived candidate](../work/n10-disconnect-package-v2/candidate.json) represents each entry by a rectangular solid. Every dimension is provisional. The caliper proxy combines a drawing with an assumed axial allowance. The electrical entries bundle several functions.

| Archived line | Count | Combined box volume | Does one rectangular proxy fit one old block? |
| --- | ---: | ---: | --- |
| Motors | 2 | 0.794 L | Yes, individually |
| Drive class | 2 | 2.268 L | Yes, individually |
| Limiters | 2 | 1.936 L | Yes, individually |
| Drums | 2 | 18.270 L | No |
| Discs | 2 | 0.327 L | No |
| Calipers | 4 | 7.688 L | No |
| Battery allowance | 1 | 2.240 L | No |
| Controller and cooling | 1 | 0.600 L | Yes, individually |
| Other electrical | 1 | 0.600 L | Yes, individually |

The [volume report](../project/block-volume.json) sums to 34.723 L before rounding the table. Four disc and caliper box pairs overlap in the saved arrangement, with no triple overlap. Subtracting the duplicated 0.176 L leaves **34.547 L**, 6.05 times the viewer pair. Even omitting both drum boxes from that union leaves 16.277 L. The [later drum estimate](n09-spooling-layout.md) uses a 400 mm barrel and the proxy length includes two 3 mm flanges. The older 126 mm proxy in the [early model](../scripts/n03_package.py) would reduce the union to 21.947 L if substituted without changing anything else. That sensitivity is a different inventory assumption.

The smallest side of seven proxies exceeds the smallest block dimension. For each disc box, even the smaller edge of its large square face is longer than the diagonal of the block's two smaller dimensions. A central plane parallel to that square and a central plane parallel to the two smaller block axes, both through the item's centre, must share at least one line. A chord along that line cannot be shorter than the square's side. This rules out a fit even after rotating that box. The other eight proxies each fit alone after permuting axes.

These conclusions apply to proxy boxes. Real parts can have voids, share space or require additional space. We have no installed dimensions for this design. The optional [Flipsky purchase](mass-evidence.md) supplies no new measured envelope. Its motor family already appears once as a pair. We made no extra allocation for controls and no purchase or price change.

## A comparison with enough space for separate boxes

The [packing check](../scripts/block_fit.py) rounds every side up to whole millimetres, giving 34.760 L. We searched two equal bins with the smaller horizontal dimension listed last. The grid uses widths from 210 to 320 in steps of 10, heights from 410 to 500 in steps of 30 and depths from 150 to 320 in steps of 10. We removed mirrored cases and those below the volume sum. Two greedy orderings tried axis permutations, splitting each remaining empty space after an insertion. A separate check verifies one copy of each proxy, orientations, containment and pairwise non-overlap. Touching is allowed.

[341 of 550 trials](../project/block-fit.json) produced a verified arrangement. Failure to find one is inconclusive. The smallest success by volume and its horizontal rotation both hold 41.60 L per pair. The shallowest success with the lowest volume holds 42.24 L. These are examples, with no global minimum claim. Free rearrangement ignores every working connection, mounting, enclosure, servicing, cable and cooling requirement.

## What changes in motion?

We kept the [shallower front dip](belt-front.md) and the same builds and equipment path for all four sizes. The [geometry comparison](../desk/pack-size.js) holds the inner faces, the faces nearest the back and the vertical centres fixed in the moving block frame. The two motions are rotation with the back panels and following the torso. In each cell the first count is the original ring grid and the second is the finer grid.

| Shape | Virtual block dimensions, mm | Panel rotation | Torso |
| --- | --- | ---: | ---: |
| Original | 140.4 × 221.4 × 91.8 | 0 / 0 | 0 / 0 |
| Deep | 160 × 500 × 260 | 52 / 52 | 53 / 53 |
| Wide | 260 × 500 × 160 | 72 / 73 | 58 / 59 |
| Flat | 320 × 440 × 150 | 64 / 67 | 37 / 41 |

The [8,606 drawings](../project/pack-motion.json) combine 13 builds with 662 times from two climbs by one performer, retaining 60 omissions. A drawing counts once when a body or primary harness triangle enters a block. This test misses complete enclosure and movement between frames. It says nothing about load, stability or physical fit. Deep cleared 20 of Wide's drawings on the original grid and 21 on the finer grid with panel rotation, adding none. Flat had the lowest count under torso motion. Choosing a winner would depend on how the gear moves.

## A pose the two survey checks missed

All sizes scored zero standing and with the right knee raised across 5,428 survey models, both grids and both motions. We screened all 16 typical poses on the 13 example builds and selected any pose with an overlap. Only the bent-left-elbow pose triggered that rule. We then [tested it on all survey models](../project/pack-pose.json).

| Shape | Panel rotation | Torso |
| --- | ---: | ---: |
| Original | 0 / 0 | 0 / 0 |
| Deep and Wide, each | 3,857 / 3,939 | 3,589 / 3,691 |
| Flat | 2,527 / 2,746 | 1,971 / 2,141 |

Deep and Wide flagged the exact same models within each grid and motion in this pose. With panel rotation and Deep, the left thigh was involved on 3,603 models at the original resolution. The selected pose deliberately exposes a weakness. The counts do not estimate a percentage of people or time. The builds are drawn from the 60–120 kg survey subset, with dimensions and wearer mass tracked separately.

## Does the extra height have to extend downwards?

The first comparison held the block centre fixed. We then moved the enlarged pair along its own vertical axis by half or all of the distance needed to align its bottom with the original bottom edge. Volume, rotation, inside faces and distance from the back stayed fixed. The [height check](../project/pack-height.json) compares named overlaps on the same drawings. Here are the results with panel rotation at the finer resolution.

| Shape | Recorded, centred | Halfway | Bottom aligned | Bent elbow, centred | Halfway | Bottom aligned |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Deep | 52 | 6 | 0 | 3,939 | 1,465 | 0 |
| Wide | 73 | 27 | 21 | 3,939 | 1,465 | 0 |
| Flat | 67 | 40 | 34 | 2,746 | 1,397 | 0 |

**Carry Deep with the bottom aligned into the next virtual comparison.** This was the only larger shape with zero overlaps at the sampled times under both motions and both grids. All three cleared the selected bent-elbow pose with the bottom aligned, and all retained zero standing and right-step conflicts. The dashboard displays the original grid with panel rotation. Its checkbox changes the larger pair's vertical alignment.

The extra depth and height could change balance and motion relative to the wearer. The model checks neither the feasibility of staying in that position nor the inertia of the new arrangement. The [complete replay](pack-frames.md) found overlaps missed here. Keep the original boxes for comparison. Any assessment of the rest of the harness, contact-assisted climbing and recovery remains separate.

## Repeat

Use Python with NumPy and ezc3d, Node, the [survey](rig-profiles.md) and [motion inputs](rig-replay.md). Run at the repository root with fresh output paths. Outputs include aggregate comparisons and source digests. No individual survey records, recorded frames, receipts or physical assembly layouts are included.

```text
python -B -m scripts.block_volume --output tmp/repeat-block-volume.json
python -B -m scripts.block_fit --output tmp/repeat-block-fit.json
python -B -m scripts.pack_motion --output tmp/repeat-pack-motion.json
python -B -m scripts.pack_pose --output tmp/repeat-pack-pose.json
python -B -m scripts.pack_height --output tmp/repeat-pack-height.json
node --test scripts/test_pack_motion.js
python -B -m unittest scripts.test_block_volume
```
