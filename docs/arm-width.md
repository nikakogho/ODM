# Does the drawing explain the apparent arm collision?

**The apparent collision depends on how the arms were drawn.** We changed one dimension of the drawing while keeping both simulated lines and the recorded motion identical. The original metre-wide graphic overlapped both lines throughout the replay. Neither narrower graphic did.

| Total drawn width | Reference | Overlap in X only | Intersection in 3D |
| ---: | --- | ---: | ---: |
| 100 cm | Original arm graphics | 7,394 | 7,394 |
| 62.6 cm | Largest seated upper arm breadth | 0 | 0 |
| 74.2 cm | Largest seated forearm breadth | 7,394 | 0 |

Each count covers two lines in 3,697 frames. The third row shows why width alone can mislead. The line reaches the arm's sideways extent somewhere along its length. At that point the line and arm still differ in height or depth.

## What we can use

Keep the replay schematic. The [survey](body-envelope.md) provides two measured spans from different seated landmarks. We used them as separate changes to the artwork. Neither is a standing body model. The arm graphics change both position and cross-section as their horizontal coordinates scale together. The line has no thickness, and the model leaves clothing and fittings out.

For a physical fit assessment, the missing information is the relative position and shape of the arms, back contact and side fittings in the same pose. A weight, waist size or arm width alone cannot supply this. An existing dimensioned drawing or CAD assembly could help. No personal measurements or physical trials are needed for the drawing comparison. The [tilt observations](span-disturbance.md) are separate and remain unresolved.

## Reproduction

The [plan](../work/arm-width-v1/protocol.json) was recorded in `3fc39f96`. In the upper body frame we applied the inverse horizontal scale to each finite line segment and measured its closest approach to the original capsule axis. An independent calculation split each line at the heights of the two shaft ends and minimized a quadratic on each interval. A tolerance of 0.0000001 m applies in the original drawing coordinates. No case was ambiguous. Distances in those coordinates cannot be read as physical clearance.

[Aggregate results](../project/arm-width.json) · [Calculation](../scripts/arm_width.py) · [Offline checks](../scripts/test_arm_width.py). Run `python -B -m unittest scripts.test_arm_width` from the repository root to replay all checks from committed data.
