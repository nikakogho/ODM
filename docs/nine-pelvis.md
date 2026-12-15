# Would moving the brakes to the pelvis help?

**The weight can balance in the model, but the two round shapes still get in the way.** On the short virtual body at 60 kg, a forward lean put the hands inside the space needed by the pair at both trial midpoints. Adding 330 moments from the two climbs ruled out the remaining positions in the tested side-by-side arrangement.

[Dashboard](http://127.0.0.1:8765/#overview) | [Balance cases](../project/nine-pelvis.json) | [Motion checks](../project/nine-thigh.json)

## First check the weight

We moved 7 kg from the upper to the lower segment, keeping the battery forward and six boxes behind. This gives 15.99 kg of equipment above the joint and 14.01 kg below. The 30 kg equipment allowance is separate from the wearer. The [heavier published estimate](layout-split.md) for the brake pair is 12 kg. It puts the partial equipment at 31.86 kg before a harness, so it stays outside this comparison.

The nine cases combine 60, 90 and 120 kg wearers with three virtual shapes. The table shows the overlap in allowed centre positions at 100 mm below the joint in the lower model frame. Depth increases toward the wall. The far end means contact with the wall and gives no clearance.

| Other 3.69 kg above the joint | Cases with room before the wall | Common depth in model mm |
| --- | ---: | ---: |
| Centred | 9 of 9 | 256 to 433 |
| Rearward | 8 of 9 | None |
| Forward | 9 of 9 | 134 to 434 |

The 3.69 kg includes the frame allowance. We placed it at the torso centre or at the same front or rear plane as in the [previous comparison](nine-groups.md). With that mass rearward the short 120 kg case needed 2.77 mm more room than the wall allowed, even at its nearest balanced position. That small difference depends on the model dimensions.

## Then check what occupies the space

Test two filled 150 mm diameter, 54.9 mm deep cylinders facing forward, fixed at the same height and depth relative to the lower segment. Both must stay within a centred width of 303 mm. Allow touching. Each centre therefore lies 73.5 to 76.5 mm from the midline on its own side.

On the short 60 kg case, the two common midpoints at depths 344.6 and 284.0 mm both failed the forward lean. We also checked the full **individual** depth interval for this shape and weight at each height, from the joint down to 200 mm below it. The 17 reference drawings alone left some heights undecided. We added complete observations whose original recording index was divisible by 24. Of the 330 moments, 134 have two waist estimates and 196 share a single estimate across runs. Each combination of mesh and waist channel ruled out every height band in all three mass scenarios. The same performer appears in both clips.

The conclusion applies to this rigid aligned pair and the sampled balance limits. Different heights, depths, shapes or another distribution of mass remain open. No harness attachment, transmission, loaded motion, physical fit or human safety has been established.

## How to check the result

- The [balance calculation](../scripts/nine_pelvis.py) first reproduces the original 9, 5 and 9 solutions. With the new upper mass and centre it solves torso pitch again. At zero floor force each wall row must carry at least 10% of wall load. For 129 lower angles per case and scenario we invert the residual moment for the missing lower mass position. The depth increases and wall clearance falls across the samples. We refine the wall crossing numerically. These are sampled bounds.
- Moving the origin to the new lower centre requires translating the hinge, wall contacts and attachment coordinates while leaving their world positions fixed. The constrained body solver rechecks 177 states, including limiting states and the midpoints. The largest residual acceleration is below 0.000001 in both m/s² and rad/s². A numerical equilibrium can still overlap the wall.
- The [geometry calculation](../scripts/nine_thigh.js) uses the same joint registration as the foot model. A body or harness vertex excludes a depth interval only if it stays at least 0.1 mm inside a cylinder across the entire lateral range and a 2 mm height band. The [comparison](../scripts/nine_thigh.py) requires those intervals to cover the widest depth range over each band. The two endpoint depths vary linearly with height at fixed pitch. A missing witness would leave the band unresolved.

Use the [recording environment](nine-clip.md) with the [static model dependencies](posture-path.md) and fresh paths.

```sh
python -B -m scripts.nine_pelvis --output tmp/pelvis-check.json
python -B -m scripts.nine_thigh --output tmp/thigh-check.json
node --test scripts/test_nine_thigh.js
python -B -m unittest scripts.test_nine_pelvis
```
