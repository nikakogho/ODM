# Can the missing volume sit beside the pelvis?

**Reject this pair of virtual side boxes.** In all three drawings the boxes intersect both upper arms and both forearms while standing. During turns they also compete with the rear equipment. No individual contact lasts through all 51 sampled poses.

[Results](../project/nine-reserve.json) | [Calculation](../scripts/nine_reserve.py) | [Volume estimate](nine-volume.md) | [Pose comparison](nine-turn-pair.md)

## What overlaps

Counts are poses out of 51 on each synthetic body. Both surface resolutions agree on the counts. Body and equipment overlap in the same 19 poses on each drawing. The added boxes never cross the tested primary harness surfaces.

| Drawing | Body | Equipment | Either | Span of added pair | Added standing width | Largest added width |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Short | 36 | 29 | 46 | 661 mm | 8 mm | 114 mm |
| Middle | 35 | 29 | 45 | 656 mm | 0 mm | 65 mm |
| Tall | 34 | 29 | 44 | 672 mm | 0 mm | 55 mm |

The left cube overlaps equipment index 2 in 20 poses. The right cube overlaps index 3 in nine. Both are clear of equipment in the standing drawing. The left hand also crosses the left cube in five short and one middle pose.

Added width measures how far the pair extends the full lateral span of the posed body, arms included, on the finer mesh. It excludes the existing gear and harness. The middle and tall drawings show why width alone misses collisions. Even with no added standing width, the arms already occupy the same space.

## One illustrative comparison

The [earlier mass split](layout-split.md) assigned the line to the lower segment without individual positions. The [side proxy](../desk/carried.js) supplied a drawing convention. We used two inert cubes of equal volume, sharing the 4.2386 L maximum nominal reserve from the short motion with 50 m inventory. Each edge is 128.449 mm. All three drawings use this same volume. The study adds no mass and changes no recorded motion.

With the drawing scaled to 640 units of stature, the cube centres have y = 62 and z = -8 relative to the avatar's pelvic origin. Their lateral distance from the centre is the larger of the waist and hip half widths plus 10 drawing units plus half a cube edge. The centres stay fixed in that frame as the arms, legs and rear equipment change pose. They do not follow a moving thigh. No location was tuned.

We retained the original chest, right hip curve and nine asymmetric boxes. For standing, the right step and 49 turn samples, we clipped body and harness triangles against the cubes at mesh resolutions 28 and 56. We tested the nine oriented boxes using their face normals and pairwise edge cross products as separating axes.

The comparison rules out this envelope only. It cannot resolve actual packing, mounting, the frame or roller space, motion between samples, deformation or load transfer. A surface test can miss complete containment. Three synthetic shapes do not establish population fit, mass coverage or suitability for human use.

## Repeat with a fresh output path

```powershell
$env:PYTHONPATH='tmp/pose-study'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_reserve --output tmp/reserve-repeat.json
python -B -m unittest scripts.test_nine_reserve
```
