# Can changing the direction alone clear the waist?

**No single direction cleared all 208 drawings at either rise.** At half a band height, even choosing the most favourable of five directions separately for each drawing left 91 crossings. All 13 right-step drawings were among those 91.

The columns show the torso weight in a blend of pelvis up and torso up. The last column counts drawings that crossed in all five directions. The right step is a subset of the pooled drawings.

| Rise in band heights | Drawings | 0% | 25% | 50% | 75% | 100% | All five |
|---|---:|---:|---:|---:|---:|---:|---:|
| Quarter | All 208 | 123 | 118 | 115 | 53 | 2 | 2 |
| Quarter | Right step, 13 | 13 | 13 | 13 | 13 | 1 | 1 |
| Half | All 208 | 160 | 142 | 125 | 117 | 94 | 91 |
| Half | Right step, 13 | 13 | 13 | 13 | 13 | 13 | 13 |

At a quarter rise, switching from pelvis up to torso up cleared 121 drawings and introduced no newly flagged drawings. The two drawings still flagged along torso up showed one pelvis crossing and one right forearm crossing. At half rise the same switch cleared 67 and introduced one. Both endpoints crossed in 93 drawings. An intermediate direction cleared two of those. No drawing clear at both endpoints crossed only in the middle.

The surface involved can change even when the count stays the same. At half rise the right-step band crossed only the trunk in all 13 drawings along pelvis up. Along torso up it crossed the pelvis alone in ten and both pelvis and trunk in three.

## Scope and reproduction

The [comparison](../scripts/waist_axis.js) pairs 13 synthetic profiles with 16 pooled poses. It normalizes each blended direction before applying the unchanged [shift](../desk/carried.js), so the drawing moves the same distance at each weight. Each count records a crossing of the primary waist surface with any mannequin surface, once per drawing, using the [existing classifier](../scripts/fixed_waist.js) at resolution 28. Other bands, panels and equipment are outside the count.

The all-five count is a lower bound only for these five choices at that resolution. Other directions and the spaces between the tested weights remain unexamined. [Earlier results](../project/fixed-waist.json) show some counts change with mesh resolution. Both rises are imposed assumptions. This comparison establishes neither the actual direction nor the amount of movement on a person.

Run `node scripts/waist_axis.js` to regenerate the [aggregate results](../project/waist-axis.json). Each weight reports crossings added and removed against each endpoint. Run `node --test scripts/test_waist_axis.js` to replay all 2,080 checks, verify the endpoint surface counts and compare the original [pooled and complete right-step controls](../project/carried-motion.json).
