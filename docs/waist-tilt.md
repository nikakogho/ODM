# Does letting the waist tilt solve the crossings?

**Keep the original drawing as a control.** Letting the waist tilt halfway with the torso reduced waist crossings from 379 to 72 across 832 shifted drawings. It also introduced 88 harness issues and 24 equipment overlaps on drawings previously clear for the respective checks. With no imposed rise it introduced 88 more harness issues. Neither alternative met the [decision rule](../work/waist-motion-v1/protocol.json).

## What changed

The usual model slides an already shaped waist without rotating it. For the same pose and imposed slide, we rotated that shape about the mean of its translated vertices. We used either half or all of the smallest rotation from pelvis up to torso up. The band kept its size. The connecting panels turn with it at the waist, with the rotation angle falling linearly to zero at the chest and thigh ends. Equipment follows the same [Turn only calculation](fixed-motion.md) in all three versions. The panel changes can affect its orientation.

Each entry gives the number of drawings with a **waist crossing / any harness issue / equipment overlap** out of 208. The categories overlap. A harness issue includes other bands and panels. Each row uses 13 builds and the same 16 grouped poses.

| Imposed rise | Original | Half tilt | Full tilt |
| --- | ---: | ---: | ---: |
| None | 1 / 18 / 0 | 27 / 106 / 0 | 118 / 137 / 0 |
| Quarter along pelvis | 123 / 135 / 0 | 13 / 65 / 0 | 117 / 130 / 0 |
| Quarter along torso | 2 / 19 / 0 | 8 / 104 / 0 | 90 / 132 / 0 |
| Half along pelvis | 160 / 171 / 65 | 27 / 50 / 87 | 118 / 130 / 29 |
| Half along torso | 94 / 106 / 0 | 24 / 97 / 0 | 41 / 130 / 0 |

## Why the overall count is misleading

Across the four shifted rows, half tilt cleared 203 harness issues while adding 88. Of those new issues, 85 were in the quarter rise along the torso. In the half rise along the pelvis it cleared 121 harness issues but added 24 equipment overlaps and removed only two. Full tilt removed more equipment overlaps than it added, yet increased harness issues overall from 431 to 522.

There were 64 shifted cases with waist crossings at **all three orientations**. A [separate direction comparison](waist-axis.md) varied the slide alone. The two comparisons do not establish that the same drawings failed every combination. Both are sensitivity checks on a simplified model. Choosing the smallest count cannot determine how a real band moves, or its load, pressure or comfort. The [120 kg balance failure](carried-peak.md) is a separate result.

[Results](../project/waist-tilt.json) · [Comparison code](../scripts/waist_tilt.js) · [Tests](../scripts/test_waist_tilt.js)

Run `node scripts/waist_tilt.js` to reproduce the results and `node --test scripts/test_waist_tilt.js` for geometry, pairing and baseline checks. The original cases reproduce the earlier waist, complete harness and equipment counts.
