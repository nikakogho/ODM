# Do the thigh bands cross even when the thighs stay apart?

**Yes in 228 of 5,428 standing drawings at the default shape.** Of the 694 builds with crossing bands, 466 also had the mannequin's thighs crossing. In the 115–120 kg group, eight of the 27 builds with crossing bands had thighs that stayed apart. None of the 228 kept this combination across all three thigh outlines.

Keep the [Lower bands drawing](combined.md) and the original body assumptions for comparison. A change to the assumed leg shape or angle can move the crossing from the bands to the body or remove it. These counts alone cannot justify a different band shape.

## Distinguish the model from the harness

Open **Why do the thigh bands still cross?** on the [dashboard](http://127.0.0.1:8765/#overview). The section shows a magnified front view between the legs of the upper 5% by mass example. Choose **2° closer** at the default ratio. The inner band edges cross while the drawn thighs stay apart. The diagram doubles horizontal distances for readability. Counts use the full three-dimensional surfaces at the original scales.

Each [paired survey record](rig-profiles.md) keeps its thigh circumference. The same ratio of depth to width applies to both legs, with the band following the outline. Hip centres stay fixed. The default leg direction points about 5.14° outwards on each side. Moving each upper leg two degrees inward or outward is a sensitivity test. These angles and the earlier [three outlines](leg-conflicts.md) are assumptions.

| Standing | Depth / width | Thighs cross | Bands cross | Both pairs cross | Bands cross, thighs apart |
|---|---:|---:|---:|---:|---:|
| Original angle | 1.0 | 3,876 | 4,252 | 3,876 | 376 |
| Original angle | 1.2 | 466 | 694 | 466 | 228 |
| Original angle | 1.3 | 66 | 121 | 66 | 55 |
| 2° closer | 1.2 | 592 | 2,539 | 592 | 1,947 |
| 2° wider | 1.2 | 360 | 85 | 85 | 0 |

At the original angle, 121 builds had band crossings for every shape. In the circular version all 121 also had crossed thighs. At the wider angle the default shape produced 275 builds with intersecting thighs despite the bands remaining apart. Zero in the final column does not establish clearance.

### By mass, original standing angle and shape

| Person kg | Builds | Bands cross | Thighs also cross | Thighs apart |
|---|---:|---:|---:|---:|
| 60–64.9 | 497 | 13 | 8 | 5 |
| 65–74.9 | 1,404 | 64 | 39 | 25 |
| 75–84.9 | 1,469 | 144 | 90 | 54 |
| 85–94.9 | 1,121 | 208 | 145 | 63 |
| 95–104.9 | 613 | 140 | 93 | 47 |
| 105–114.9 | 266 | 98 | 72 | 26 |
| 115–120 | 58 | 27 | 19 | 8 |

The upper group is small. In that group at the default shape, the closer angle produced 51 band crossings, 29 with the thighs apart. The wider angle produced eight, all with crossed thighs. Equipment mass plays no role in these groupings.

## Right step

In the original right step, all six band-pair crossings coincided with crossed thighs. Separately, 13 builds had the right band crossing the pelvis, 11 with the thighs apart. Doubling ring sampling from 28 to 56 added two band-pair and one pelvis crossing. No previously flagged band issue cleared. The finer model also increased thigh intersections from 255 to 280. One of the 58 upper-group builds had a band issue at the original resolution, two at the finer one. Each had crossed thighs.

The band crossed the pelvis in the same 12 builds across all three shapes at 28 samples per ring. Only one had thighs apart across all three. At 56 samples those counts were 14 and two. This comparison retains the recorded pose directions. The standing angle changes do not enter it.

## Verification and scope

The [worker](../scripts/thigh_shape.js) compares the actual band and body meshes. On every symmetric standing drawing the sign of the innermost ring coordinates independently agreed with the triangle check. The [runner](../scripts/thigh_shape.py) reproduces the original thigh intersections and combined band counts. In the [aggregate data](../project/thigh-shape.json), each flag under `eitherPose` is the union of that same flag over both poses. Categories may overlap across poses. Each `allShapes` flag requires the same build to have that flag at all three ratios.

Run `python -B -m scripts.thigh_shape` with the pinned survey available. Run `node --test scripts/test_thigh_shape.js scripts/test_leg_conflicts.js` offline. These checks omit enclosed surfaces, body compression, loaded motion, material behaviour and real fit. Other harness and equipment checks are separate.
