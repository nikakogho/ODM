# Does anything cross the nominal ballast box?

**None of the 21,600 finite segments touched the virtual box.** The closest was an upper strap, 48.179 mm from the solid. The side attachments occupy some of the space beyond the box, but the archive gives no surfaces for them. The result applies only to the nominal enclosure.

| Minimum distance to box | 432 centred poses | 1,728 displaced poses | Closest displaced example |
| --- | ---: | ---: | --- |
| Two support lines | 205.973 mm | 202.366 mm | Pose 47, +25 mm, positive X eye |
| Four hypothetical straight side paths | 250.000 mm | 246.375 mm | Pose 47, +25 mm, lower positive X path |
| Four strap segments | 50.000 mm | 48.179 mm | Pose 46, −25 mm, upper negative X strap |

All three displaced examples use the 5 kg equipment comparison. The offsets refer to the surrogate mass centre. Reflection gives equivalent examples on the other side. The closest strap point lies 50.44% of the way from the surrogate endpoint to the carrier endpoint. Checking endpoints alone would miss this minimum.

This answers a different question from the [5.630 mm result](relative-clearance.md), which measured a support line against a hypothetical side path under a different contact law. Neither comparison establishes physical clearance. The [body study](body-envelope.md) already ruled out the box as a general body envelope.

## Geometry and checks

The [protocol](../work/box-clearance-v1/protocol.json) was committed in `a7ecd84f` before the grid ran. The [archived plan](contact-fixture-test-plan-2026-10-23.md) gives a 300 mm width, 200 mm depth and vertical limits of −450 to +550 mm. In coordinates relative to the nominal rear reference point, the solid occupies X from −150 to +150 mm and Z from 0 to +200 mm towards the wall. The intentional rear point contact is excluded.

The [reversed contact model](contact-face.md) rotates and translates the box. The calculation removes the surrogate's mass offset when recovering the box frame. The nominal rear reference point need not coincide with the current contact point. The support anchors remain fixed and each hypothetical path retains the original finite depth from Z = −650 mm to the wall.

The [script](../scripts/box_clearance.py) transforms each segment into box coordinates. Every crossing of a face plane splits the segment into intervals. On each interval the squared distance to the solid is quadratic. The calculation compares its stationary point, when present, with the interval ends. Distances at or below 10⁻¹⁰ m count as contact.

All 2,160 static solutions remained feasible. Projecting both segment ends and all eight box corners onto the nearest-pair direction gave an independent lower bound within 7 × 10⁻¹⁵ m of every reported distance. A separate bounded numerical search agreed on the six minima within 10⁻⁸ m. Mirrored distances, the intended rear contact, centred frame and strap endpoint registration agreed within 10⁻¹⁰ m. These tolerances describe arithmetic only.

The [summary](../work/box-clearance-v1/summary.json) records zero-based pose and segment indices, nearest points in world metres and the segment fraction. The [tests](../scripts/test_box_clearance.py) reconstruct these examples, check analytic centred distances and exercise face, edge, corner, tangent, crossing, rotated and degenerate inputs.

Run from the repository root with NumPy, SciPy and a fresh output filename.

```powershell
python -B -m scripts.box_clearance --output box-clearance-check.tmp
python -B -m unittest scripts.test_box_clearance
```

Keep actual surfaces, attachment volumes, thickness, motion between poses and body geometry unresolved. No change to the virtual layout follows.
