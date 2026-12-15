# Chest control hit review (#561)

All seven drawing and pose combinations from [#559](nine-elevation.md) recur on adjacent recorded frames. These failures survive both mesh resolutions. None falls on a clip boundary. The 51-pose list groups turns by direction, so adjacent list entries need not be adjacent in time.

| Pose | Clip | Zero-based frame | Drawing | Overlapping parts |
| --- | --- | --- | --- | --- |
| 18 | 01_04 | 636 of 4,298 | All three | Left forearm and hand, plus thumb on middle and tall |
| 27 | 01_02 | 984 of 4,346 | All three | Left hand and thumb |
| 36 | 01_04 | 1,764 of 4,298 | Short only | Right forearm |

The source clock runs at 120 Hz. We matched each turn to a unique scheduled frame in its clip and repeated the same virtual body check on all 12 original frames either side, without interpolation. The [report](../project/nine-hand-review.json) lists exact offsets for each part involved at the central frame. Each of the 15 part overlaps on each mesh also occurs one frame earlier and later. At pose 36 the right forearm crosses in 16 consecutive frames, from offset -12 through +3. Runs reaching the window edge may extend further. Discrete samples cannot establish uninterrupted contact between frames.

On the 51 original poses, closing open tube ends adds no body hits. Local bounds exclude whole-block containment for otherwise clear parts. At the central failures, a body vertex lies inside the box for every overlapping part except the right forearm. There a point along a triangle edge lies 6.22 drawing mm inside the nearest face on both meshes. The witness distance demonstrates overlap and does not estimate how much to move the box.

All short and tall central failures also have some body geometry past the [fixed standing wall](nine-space-audit.md) at both endpoint masses. No corresponding middle overlay exists. Removing these poses would remove the observed endpoint hits, but the standing overlay cannot decide which free turns are possible during motion. We retain every failure. The body and hand shapes are those of the original drawing model. These observations do not establish physical fit.

Run `python -B -m scripts.nine_hand_review` with the verified local CMU inputs and pose dependencies. Run `python -B -m unittest scripts.test_nine_hand_review` offline.
