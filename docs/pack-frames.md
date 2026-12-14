# What the sample missed

**The higher position removes the detected thigh overlaps but leaves shoulder overlaps.** With the deep boxes turning with the back panels, the count fell from 608 to 18 drawings. Sampling every twelfth frame missed all 18. Keep the higher position for comparison and retain the shoulder cases. The [mass comparison](pack-offset.md) shows the cost of moving the gear up.

The [follow-up comparison](pack-rise.md) tested individual height settings and the space behind the back on more builds.

[Compare the drawings](http://127.0.0.1:8765/#packsize). The preview uses a representative pose. The counts below come from the two [recorded climbs](rig-replay.md) with the [same harness and boxes](block-volume.md) as the sample.

## All complete frames

The [two grids](../project/pack-frames.json) use 28 and 56 points per ring respectively. Each count is the number of drawings with at least one detected equipment overlap, out of 102,830 per grid and motion. In the first motion the boxes turn with the panels. In the second they follow the torso.

| Position | Panel rotation, 28 / 56 | Torso, 28 / 56 |
| --- | ---: | ---: |
| Original small pair | 0 / 0 | 1 / 1 |
| Deep, centred vertically | 608 / 608 | 609 / 616 |
| Deep, lower edges aligned | 18 / 18 | 1 / 1 |

Across both recordings 7,910 times have complete inputs and 734 lack required markers. We paired each time with each of 13 synthetic builds. The earlier 662 times reproduce the sampled counts by body and harness region on both grids. This is repeated movement by one performer. Drawing counts cannot estimate risk or coverage of people.

- With panel rotation all 18 raised cases involved the left shoulder strip on eight builds at just three times in clip 01_02. Four drawings had no overlap at the centred height. The other 14 already crossed that strip. The raised cases form 13 runs of at most two consecutive frames each. Missing frames and transitions between builds or recordings break a run.
- Following the torso gave one raised waist overlap, at a drawing also flagged at the shoulder under panel rotation. The smaller pair also showed one waist overlap. The different motions disagree on the region.
- Both grids flagged the same raised drawings within each motion. The torso comparison picked up seven extra centred drawings on the finer grid. Geometry between recorded times and between mesh samples remains unresolved.

## How much do the waist markers matter?

The original coordinate frame uses the two back waist markers and the right front one. A fourth waist marker is present at 3,224 of the 3,728 complete times in 01_02. The other recording lacks that marker. We paired both estimates at those 3,224 times across the same 13 builds. The alternative averages front and back directions across the waist and left and right directions along its depth before orthogonalising the axes. We express the same ten world directions in the new coordinates, keeping the original limb proxies. This isolates orientation. The comparison shares inputs and cannot establish which estimate is accurate.

The [paired replay](../project/pack-markers.json) reproduced all 18 raised shoulder crossings and the single raised waist crossing in the original coordinates. With the fourth marker, both counts fell to zero across 41,912 drawings on each grid. The centred comparison also changed from 14 panel and 10 torso cases to zero within that subset. The second clip, where most centred overlaps occurred, cannot be checked this way. The extra marker was missing at 504 otherwise complete times in the first clip.

| Frame index from zero | Builds flagged at shoulder | Rotation difference | Waist marker spacing among 3,728 complete times |
| --- | ---: | ---: | --- |
| 1,238 | 6 | 5.10 degrees | Shortest back span |
| 1,239 | 5 | 4.92 degrees | Second shortest back span |
| 1,383 | 7 | 11.31 degrees | Longest right side |

The median rotation difference on the common subset was 4.25 degrees. These unusual spacings prompted a sensitivity test after seeing the crossings. They do not prove a tracking fault. Keep both outcomes visible and compare intermediate heights before changing the shoulder drawing.

## Reproduce

Use Python with NumPy and ezc3d, Node and the same [source recordings](rig-replay.md). At the repository root, use fresh output paths. The first two commands replay both ring grids and may take several minutes.

```text
python -B -m scripts.pack_frames --output tmp/frames-new.json
python -B -m scripts.pack_markers --output tmp/markers-new.json
node --test scripts/test_pack_frames.js
python -B -m unittest scripts.test_pack_distribution
```

Compare the reports with [pack-frames.json](../project/pack-frames.json) and [pack-markers.json](../project/pack-markers.json). Follow-up scripts check the committed reference reports. No recorded coordinates or individual survey records are exported.
