# Two paths avoid crossings, with less than a centimetre to spare

**Keep the shorter route as a virtual comparison.** It takes less space vertically and leaves a bigger minimum arm gap. Both supports reach 50 cm behind the waist centre. That was the rear limit of the search. Neither drawing accounts for the size of the equipment, the flex of a loaded support or fit on a real person.

[Dashboard](http://127.0.0.1:8765/#overview) | [Route results](../project/end-routes.json) | [Startup comparison](high-start.md) | [Earlier twelve bends](high-paths.md)

## How much space is left?

We held each route fixed to the pelvis throughout the recorded motion. The numbers below use both wearer starts. The lengths cover the two connected support segments on one side and exclude the free line. A flagged drawing has an arm or hand within the stated distance of either support centreline in any shoulder model.

| Route | Length per side | Smallest arm gap | Within 5 mm | Within 10 mm | Within 20 mm |
|---|---:|---:|---:|---:|---:|
| Shorter, 24 | 1.22–1.24 m | 9.5 mm | 0 / 0 | 1 / 1 | 35 / 36 |
| Longer, 30 | 1.36–1.38 m | 4.5 mm | 1 / 1 | 4 / 4 | 11 / 11 |

Counts give the 60 kg and 120 kg starts separately. Each covers 100,984 drawings from 13 synthetic body shapes and 7,768 frames of one person. These are repeated observations. The shorter route had fewer very close approaches. At 20 mm the ranking reversed. Even a 10 mm radius around either centreline would overlap the drawn arms. These distances are sensitivity checks only.

## What changed?

Both the waist origins and the [higher pull points](pull-locations.md) stayed more than 30 mm from the closed arm drawings. Earlier bends failed on [different parts of the two recordings](high-paths.md). We tested each end independently, then required both segments to meet at the same bend on every frame. The bend stayed at the same coordinates across both starts and all body drawings. Only the belt origin follows the profile.

We screened 252 symmetric pairs of bend locations in the virtual pelvic frame. On the right, the six lateral positions run from 155 to 655 mm in 100 mm steps, seven heights from −150 to 750 mm in 150 mm steps and six front-to-back positions from −500 to 0 mm in 100 mm steps. Left points mirror the right. This is a coarse sample. It cannot establish a required depth, an optimum or a limit on alternative paths.

- We checked the 54 frames that defeated every earlier bend on at least one profile first. This left 49 possible waist segments and 71 segments at each upper point. We dropped a segment at its first crossing with any closed arm mesh.
- After the remaining frames, 41 waist choices and 51 choices at each higher point survived. The intersection contained just two bends. Both had a 155 mm lateral coordinate and a 500 mm rear offset. The shorter path turns at a height of 450 mm and the longer one at 600 mm.
- We independently checked the two survivors by distance to the closed arm surfaces and by intersection with the other drawn body surfaces across all frames. Neither had a crossing. Other body surfaces can have open ends, and those checks omit thickness.
- The complete paths with the free lines retained all 15,173 and 15,913 previously comparable wall scenes, with zero intersections. Only 22,009 and 22,932 drawings had a wall registration to try. The wall test excluded the remainder of those registered drawings. The usable synthetic controls including standing gave 82 and 92 more checks without crossings.
- Doubling mesh resolution removed one possible waist direction and kept both complete routes. Minimum gaps became 9.47 and 4.39 mm. The wall subset fell to 15,166 and 15,910 drawings, with no new path crossings.

## Decision

The [settling check](high-start.md) now passes for the shared force points. The [sideways disturbance](high-response.md) still prevented twelve runs from finishing. If the balance model fails, both paths share that problem. A passing run would still leave clearance, thickness, actual carried mass, adjustment, cost and moving equipment interference open.

## Reproduction

With the local movement dependencies and archives described in the [arm study](arm-gaps.md), run `python -B -m scripts.end_routes --original tmp/roll-cases-299 --raised tmp/raised-cases-304 --output tmp/check-routes.json`. Use another output with `--resolution 64` for the finer mesh. The saved lists give waist, 60 kg upper and 120 kg upper survivors in that order. Positive endpoint distances are capped at 31 mm. Run `node scripts/test_end_routes.js` to compare both ends against direct triangle traversal and `python -B -m unittest scripts.test_end_routes` for summary tests.
