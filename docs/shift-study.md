# Can one sliding adjustment fit the upper assembly?

**Only the short drawing passed.** On the other 12 body shapes, moving all eleven boxes together cannot satisfy the clearance and balance checks in this model. The two motor boxes in front and the two limiter boxes behind are enough to show the conflict. We will test changing the spacing between the two groups.

[Compare the body shapes](http://127.0.0.1:8765/#carried) | [Original balance study](light-balance.md) | [Calculated limits and mesh points](../project/shift-study.json)

## Two requirements that cannot both be met

1. **Keep the load close enough to balance.** The most permissive calculation allows the upper load centre to move back at most 23.05 mm. Moving it back 25 mm or more fails every case we checked.
2. **Clear the body and harness.** On each of the 12 affected shapes, every position from 25 mm back to the forward limit has at least one box crossing a surface in at least one of the 17 poses. Moving up or down within the drawing cannot avoid all these crossings.

We let each shape have its own setting. The setting stays fixed during the 17 poses, as it would after adjustment at donning. The same result holds independently at mesh resolutions 28 and 56. Some poses could clear by themselves. The short drawing already has a solution at the original position, with no translation, at both gearbox estimates and all three wearer masses. Its starting position also passed the 17-pose screen.

## Scope of the test

We used the [refined layout](packed-study.md) with 24 kg above and 6 kg below. All 24 kg move together, including the 0.54 or 0.74 kg modelled at the centre of the front group. There is no new allowance for adjustment hardware. The centred, symmetric model allows translation in height and depth. It keeps the orientation and internal spacing fixed.

For the eleven original boxes inside the [drawing region](../scripts/front_scan.js), the whole assembly can move down 166.5 mm or up 1 mm and back 185.02 mm or forward 86.5 mm. The test uses bare box dimensions, with no extra clearance required. This is a virtual comparison. Rotation, lateral asymmetry, a moving joint between groups, a different harness, different box sizes and other mass distributions are outside the result.

## How the limits were checked

**Balance.** The [calculation](../scripts/shift_study.py) crosses the 13 hip offsets with 60, 80 and 120 kg wearers and both mass estimates. It takes line lengths and body parameters from the [30 kg references](../project/light-reference.json). It uses the earlier [contact torque bound](../scripts/adjust_registration.py) and [gravity inequality](../scripts/rear_pitch.py) with the updated segment masses. The analysis allows up to 20 mm of wall depth adjustment and 0.02 radians of contact rotation. Vertical wall adjustment remains zero. These contact settings are separate from sliding the boxes on the body.

The gravity calculation uses the highest permitted centre for the upper group because that gives the most favourable forward moment at positive pitch. The code checks the angle, restoring stiffness and spring range conditions. The resulting minimum depth is a necessary condition only. Of 78 cases, the least restrictive was the tall drawing at 120 kg with 23.26 kg assigned in the boxes. It required a shift of at least -23.042428 mm, with forward positive. We used -25 mm as an outward boundary for the geometry check.

**Geometry.** The [mesh search](../scripts/shift_cover.js) finds vertices and points along triangle edges. A point strictly inside a translated box establishes a crossing for an entire rectangle of height and depth shifts. The search shrinks these rectangles by 0.001 mm per side. It collects enough overlapping rectangles to cover the region using strips up to 1 mm high. Each rectangle used in a strip spans its full height. This checks positions between the strip edges too.

The independent Python check reconstructs the rectangles from point coordinates, shrinks by 0.0005 mm and sweeps their actual edges. The [world-coordinate test](../scripts/test_shift_cover.js) reconstructs the referenced mesh edges and checks each stored point. Each record gives pose, part, two vertex indices, interpolation fraction, box index and three torso coordinates in millimetres. The two meshes each cover the entire region on 12 shapes. A gap in this proof alone would leave a position unresolved. For the short shape we separately checked the original zero-shift result.

**Next comparison.** Keep the front and rear groups internally rigid but let them move independently in depth. Recompute the centre of mass and compare both clearances and balance. Moving a single group changes the moment calculation, so the 23.05 mm bound on the whole group cannot be applied directly to either subassembly.

## Reproduce

```sh
python -B -m scripts.shift_study --output tmp/new-shift-study.json
python -B -m unittest scripts.test_shift_study desk.test_server
node --test scripts/test_shift_cover.js
```
