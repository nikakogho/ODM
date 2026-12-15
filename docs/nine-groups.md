# Can a different weight distribution restore balance?

**One of 324 virtual arrangements cleared the reference poses and balanced in all nine baseline cases.** Keep this split for recorded motion. It is sensitive to where another 3.69 kg sits. Moving the front group farther out recovered the missing balance cases but crossed the left forearm in four drawings.

[Dashboard](http://127.0.0.1:8765/#overview) · [Every arrangement](../project/nine-groups.json) · [Direct checks and failures](../project/nine-front.json) · [Earlier balance model](nine-balance.md)

## What changed?

We kept the [same nine estimated boxes](nine-boxes.md), heights, masses and upright adjustments. In the surviving Flat arrangement the two brake estimates and battery account for 9.50 kg in front. The drives, limiters and electronics account for 9.80 kg behind. Their combined mass centre is 5.4 mm behind the torso origin at the three tested heights. The all-rear Flat drawing placed it 187–192 mm behind.

| Checks applied in order | Flat | Stack |
| --- | ---: | ---: |
| Starting arrangements | 162 | 162 |
| Without box overlaps on all 13 shapes | 144 | 162 |
| Also balanced at all nine baseline cases | 76 | 86 |
| Also clear of the wall at the solved positions and the body and harness in all 221 drawings | 1 | 0 |
| Also balanced with the remaining upper mass both forward and rearward | 0 | 0 |

The baseline is static with zero floor force and both feet still at floor height. Each wall row must carry at least 10% of wall force. We crossed wearer masses of 60, 90 and 120 kg with short, middle and tall drawings. The independent geometry check covers 13 shapes, standing plus 16 poses, and two meshes. One intersection on either mesh flags that drawing. The wall check uses the solved static states only.

## What could overturn the result?

The model still assigns 30 kg of equipment. It keeps 7.01 kg below the waist and 3.69 kg above it outside the nine boxes. The latter includes 2.65934 kg for the frame. Its position has no measured basis. We held its height fixed and tested it centred or 155–160 mm forward or back, using each shape’s standing plane. The heavier equipment estimate exceeds the assumed 30 kg before adding the harness.

| Result | Split | Front group 30 mm farther out |
| --- | ---: | ---: |
| Balanced with remaining mass centred | 9 of 9 | 9 of 9 |
| Remaining mass forward | 9 of 9 | 9 of 9 |
| Remaining mass rearward | 5 of 9 | 9 of 9 |
| Minimum box-to-wall gap among solved cases | 145.9 mm | 105.6 mm |
| Reference drawings with crossings | 0 of 221 | 4 of 221 |

The rearward case failed for all three 60 kg drawings and the short 90 kg drawing. The tightest calculated rear limit for the 3.69 kg point mass was 83.2 mm in the short 60 kg case. Compensating for the modelled rearward scenario by shifting the front group alone called for 27.89 mm. We rounded up once to the next 5 mm step before checking the arm geometry. Both meshes showed the left brake box crossing the left forearm in the bent-right pose on four shapes. One also caught the hand and thumb.

## How the comparison works

- Each pair of brakes, limiters, drives and electronics can sit behind, in front or at the sides. The single power box stays on the centreline with a front or back choice. The result codes follow that order, using B, F and S. The survivor is Flat FBBBF. Front positions reflect rear depths about the torso origin. Side pairs turn a quarter turn, using half the largest of hip, chest, waist and shoulder widths rounded up to 5 mm, plus 10 mm and the original layer depth. Every side placement had a standing conflict.
- At fixed height we inverted the previous moment equations to obtain the signed front and rear limits. The forward search stops inside the upper joint limit when that binds first. We recovered the nine centred controls and 18 previous rear limits. Each accepted position was solved again for pitch and wall loads. Both detailed alternatives were also checked against the constrained body equations and direct box intersections. No alternative was adjusted separately for a pose.
- The earlier [motion result](nine-regression.md) applies only to the rear arrangements. The next replay must include front surfaces. The frame, rollers, line and connections still need volume. This screen does not establish loaded motion, adjustment hardware, physical fit or safety. No purchase or budget change follows.

## Reproduce

Use the [balance environment](nine-balance.md) and fresh output paths. The [group comparison](../scripts/nine_groups.py) uses [pose checks](../scripts/nine_around.js). The [sensitivity comparison](../scripts/nine_front.py) repeats the selected arrangements [directly](../scripts/nine_front.js).

```sh
python -B -m scripts.nine_groups --output tmp/nine-groups-check.json
python -B -m scripts.nine_front --output tmp/nine-front-check.json
python -B -m unittest scripts.test_nine_groups
```
