# What else reaches the paired 1.90 L volume? (#601)

**Reject this placement.** The left thigh band crosses the left storage box on the tall drawing in seven frames of 01_02. Both meshes identify frames 1292, 1312–1315 and 1318–1319 (zero-based). No equipment overlap appears on any of the three drawings. The short and middle drawings have no primary harness crossings.

The largest overlap occurs at frame 1318. Moving each face of the left box inward by 5.49 drawing mm still leaves a crossing on both meshes. We bisected the same uniform inset 28 times per flagged frame, rounding the last crossing down to a millionth of a millimetre. Every flagged frame retained an intersection after some positive inset. These values measure model overlap only. They do not give a required physical displacement.

The [earlier map](nine-lower-map.md) screened 734 poses, including standing, a synthetic step and 732 recorded frames. The [chosen pair](nine-lower-offset.md) lies inside two guarded blocks from that map. The additional body check covered the other 7,178 complete frames. Here we use those same frames and boxes for the existing equipment and primary harness only.

| Recording | Additional frames | Drawing and frame combinations |
| --- | ---: | ---: |
| 01_02 | 3,390 | 10,170 |
| 01_04 | 3,788 | 11,364 |

A fixed hip width cannot rule out a crossing. The two boxes stay fixed to the pelvis, but the [equipment](../desk/divided-boxes.js) rotates with the spine. The [hip panels](../desk/rig-panels.js) connect the waist to moving thigh bands. We tested all nine oriented equipment boxes against each storage volume for each drawing and frame, giving 387,612 pair checks.

For the harness we used both mesh resolutions, the same six panels including the revised right hip, two yokes, the waist and chest bands and both thigh bands. Each of the 1,033,632 surface and box comparisons first checks coordinate bounds. Disjoint bounds exclude a crossing. The remaining 1,068 comparisons use the original triangle and box intersection test.

This check tests discrete poses. It does not establish a positive gap, behaviour between frames, space for attachments or actual packed size. The [mass-centre change](nine-offset-shift.md) still matters to loaded motion. The recordings represent one performer.

[Recorded counts and events](../project/nine-offset-guard.json) · [Input selection](../scripts/nine_offset_guard.py) · [Geometry checks](../scripts/nine_offset_guard.js)

Run `python -B -m scripts.nine_offset_guard` with Node and the verified local pose dependencies. Run `python -B -m unittest scripts.test_nine_offset_guard` for offline checks including an enclosing and a separated control.
