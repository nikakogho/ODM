# The support changed shape between replay intervals

**Keep one support shape attached to the virtual waist throughout the motion.** Resetting the body at the start of each interval also changed the positions of the outer points relative to the waist. The earlier comparison therefore tested slightly different shapes in different intervals. Correcting that did not remove the arm conflicts. It uncovered more.

[Corrected measurements](../project/arm-gaps.json) | [Earlier bend comparison](bent-support.md) | [All waist-fixed shapes](fixed-bends.md)

## What happened in the disputed frames?

All original flags involved the left upper arm in recording 01_04. They occurred at zero-based frames 2541–2543 for the 60 kg start and 2541–2544 for 120 kg. Frame 2541 starts a 121-frame replay interval. The left pull point there was about 100 mm from its position in the standing waist drawing. This is a change of reference frame, separate from the earlier [fixture centre correction](endpoint-review.md).

The virtual support came within 19.5–22.8 mm of the segment joining the shoulder and elbow markers. The individual upper-arm marker stayed 62–75 mm away. Neither is a measurement of the surface of an arm. The drawn shoulder differed from the shoulder marker by 80–137 mm across affected shapes and models. In a diagnostic check we translated the drawn upper arm to match either the shoulder or the elbow marker, keeping its length and direction. All 30 and 46 flagged upper-arm comparisons respectively still crossed under both translations. This checks sensitivity only. It disconnects the arm from the rest of the drawing.

The original crossings came from the fixed and back-based shoulder estimates. The chest-based estimate missed them. Keeping every fourth frame would miss every original 60 kg crossing in one of four sampling phases. The 120 kg result spans all four phases.

## Separate registration from missing movement

| Check | 60 kg start | 120 kg start |
|---|---:|---:|
| Earlier paths, full path and wall filter | 22 of 15,175 | 31 of 15,913 |
| One waist-fixed shape, same drawings and wall filter | 43 of 15,175 | 56 of 15,913 |
| Waist-fixed supports against arms alone, wider movement | 1,949 of 100,984 | 1,950 of 100,984 |

The second row holds the standing coordinates of the bend and pull points constant in the pelvis frame. It keeps the far ends of the lines and the wall fixed in the world for each interval. All previous scenes survived the wall check and retained all their previous flags. Only the second support segment had crossings. The unchanged 40 kg gear assumption and wearer mass affect the virtual starting geometry. Neither describes the recorded person.

The third row removes the wall and free line entirely. A support attached to the waist must leave room for the arms even in poses that happened to be incompatible with a particular wall placement. We used all 7,768 frames with the required markers and accepted wrist spans across two recordings. Each frame was replayed on 13 synthetic profiles. We count a scene once if any of the three shoulder models showed a crossing. All three agreed in 447 and 448 scenes. These frames overlap in time and come from a single person. The wider result cannot estimate a probability or confirm that the poses are attainable in a rig.

## How close are the misses?

We measured the minimum distance from each thin support segment to triangles representing the arms, including hands and thumbs. We clipped the projection onto each triangle and checked its edges, pruning distant groups of triangles. Distances above 31 mm are capped. The probes below are illustrative gaps, with no allowance for physical parts or a wearer.

| At most | 60 kg start | 120 kg start |
|---|---:|---:|
| Crossing | 1,949 | 1,950 |
| 5 mm | 2,433 | 2,439 |
| 10 mm | 2,927 | 2,932 |
| 20 mm | 4,725 | 4,728 |
| 30 mm | 7,306 | 7,309 |

Doubling the circumference sampling from 32 to 64 kept the 43 and 56 crossings in the matched comparison and changed the wider counts to 1,957 and 1,959. The denser mesh lost seven and three matched scenes respectively to the wall filter. Gaps between time samples, unrecorded motion and containment inside open surfaces remain unresolved.

## Reproduction

Use the [original movement dependencies](waist-route.md) and local traces. The recordings come from the [CMU Graphics Lab Motion Capture Database](https://mocap.cs.cmu.edu/), funded by NSF EIA-0196217. The four intermediate files contain detailed histories and stay local.

```
python -B -m scripts.arm_gaps --original tmp/roll-cases-299 --raised tmp/raised-cases-304 --output tmp/gaps32.json
python -B -m scripts.pelvis_lock --original tmp/roll-cases-299 --raised tmp/raised-cases-304 --output tmp/lock32.json
python -B -m scripts.arm_gaps --original tmp/roll-cases-299 --raised tmp/raised-cases-304 --resolution 64 --output tmp/gaps64.json
python -B -m scripts.pelvis_lock --original tmp/roll-cases-299 --raised tmp/raised-cases-304 --resolution 64 --output tmp/lock64.json
python -B -m scripts.arm_gap_report tmp/gaps32.json tmp/lock32.json tmp/gaps64.json tmp/lock64.json --output tmp/new-arm-gaps.json
node scripts/test_arm_gaps.js
```
