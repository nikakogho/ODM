# One rear waist route cleared the movement screen

**[Update from the balance test](rear-start.md)**. The rear layout failed startup at both masses. The drawings here end the lines at the fixture centres, 10 cm from the simulated endpoints. [Rechecking all five paths](endpoint-review.md) preserved the scene classifications.

The link between the belt and the pull assembly crossed the forearms even while standing. Changing width alone did not fix it. Moving the link behind the arms and shifting the outer points back by 30 cm removed the observed surface crossings in this replay. This result says nothing about how the rig would balance or whether there is room for a physical support.

[Compare the paths from above](http://127.0.0.1:8765/#overview) | [All results](../project/waist-route.json) | [Shoulder models](shoulder-travel.md)

## What the previous path left out

The [earlier geometry](line-clearance.md) started at two points near waist height, outside the body. It followed a straight support to the elevated points and the free lines from there. It left a gap between the body and those first two points. We included a straight virtual link from the middle of the drawn waist band to each outer point and tested all three segments on both sides.

At the original width, the earlier path crossed **2 of 13** standing drawings. With the belt links, **all 13** had a forearm crossing. At the two wider settings, the earlier path cleared every standing drawing, but adding the links again flagged all 13. The dashboard shows the middle drawing at rest. Its arm outlines are sections halfway up the belt links, viewed from above. Colours come from a three-dimensional intersection check of the links.

We tested five symmetric width offsets covering 120 mm inward to 120 mm outward in 60 mm steps. The offset moves the lower and elevated outer points together in pelvic coordinates. One setting stays fixed throughout a replay. None worked for even one body drawing throughout standing and movement. For 7,514 of 15,149 matched scenes at the 60 kg start and 7,780 of 15,885 at 120 kg, every width had a crossing under all three shoulder assumptions.

For the original width and fixed shoulders, the belt links alone added 6,168 and 6,385 affected scenes respectively. The free line itself had zero crossings in those comparisons. The earlier 50 mm marker probe measured only the original part of the path and simplified the arms to segments. In the results, near and far always refer to that old measurement. A far marker observation cannot rule out a surface crossing.

## Compare a route behind the forearms

We kept the same outer width and changed the starting point of each link to the rear quarter of the belt, midway in angle from the side to the back. The first rear comparison leaves the outer points unchanged. The others move both outer points on each side back along the pelvis depth axis. The upper endpoints in the world stay fixed. The elevated points still have the earlier 300 mm nominal rise. **The rise and the shift toward the back are separate changes.**

| Virtual route | Standing drawings flagged out of 13 | 60 kg start, flagged out of 15,175 | 120 kg start, flagged out of 15,913 |
|---|---:|---:|---:|
| Original side link | 13 | 10,763 | 11,203 |
| Rear belt, outer points unchanged | 12 | 10,740 | 11,176 |
| 10 cm back | 0 | 3,883 | 4,056 |
| 20 cm back | 0 | 201 | 214 |
| 30 cm back | 0 | 0 | 0 |

A scene pairs one drawn body shape with one recorded frame. A crossing in any of the three shoulder models counts once. At 20 cm back, fixed shoulders missed every conflict detected by the moving models. At 30 cm back, no model detected a crossing, even when allowed to keep frames excluded by the other models. The rear link extends behind the wearer and may compete with equipment. Neither equipment volume nor additional support mass is included.

## Coverage and limitations

- Two 120 Hz playground climbs from one person in the [CMU Graphics Lab Motion Capture Database](https://mocap.cs.cmu.edu/), funded by NSF EIA-0196217. We reused the [registration and wall filters](torso-routes.md), resetting at each disjoint 121-frame interval. The clips have 8,644 frames in total. Only 6,655 fell within complete waist intervals. The previous filter left 1,693 and 1,764 frames, respectively, with all required pose inputs. We did not fill gaps.
- We used all 13 [synthetic profiles](rig-profiles.md), wrist midpoint and hand marker directions, fixed shoulders, and two [moving shoulder estimates](shoulder-travel.md) trained on the other recording. The latter are sensitivity checks. They cannot establish the actual motion of a joint. Each start keeps its prior 40 kg virtual equipment allowance. Wearer mass does not determine body shape.
- A scene must keep the drawn body and route endpoints on the near side of the wall for every compared option. The width and rear comparisons use separate common sets. The rear set included at least one drawing for 1,337 and 1,412 distinct frames. Missing and rejected frames remain unknown. A separate check of the 16 pooled poses retained 69 and 79 of 208 drawings, respectively. None of those retained drawings flagged the 30 cm case.
- We test finite segments against body triangles, including forearms, hands, thumbs, torso, head and legs. Doubling circumference sampling from 32 to 64 kept the 30 cm count at zero in 15,168 and 15,910 matched scenes. The 20 cm counts stayed at 201 and 214. A second test checked 84 cases by traversing meshes directly in world coordinates.
- Zero-thickness segments can miss inadequate gaps, containment, movement between samples and conflicts with other equipment. The selected offset was one of four rear comparisons. There is no claim that it is minimal, safe or practical. The follow-up stopped at startup.

## Reproduce

Use the [previous inputs and quiet traces](shoulder-travel.md), Node.js, Python, NumPy and ezc3d. Only aggregates and a synthetic standing preview are published. Choose fresh output paths.

```sh
python -B -m scripts.waist_route --original tmp/new-roll --raised tmp/new-raised --output tmp/new-route.json
python -B -m scripts.waist_route --original tmp/new-roll --raised tmp/new-raised --resolution 64 --output tmp/new-fine.json
node scripts/test_waist_route.js
python -B -m unittest scripts.test_waist_route desk.test_server
```
