# One modest change in width cleared the point check

**Test the 45 cm height in the full path replay.** This setting moved the two pull points 15 cm higher along the virtual lines. The span increased from about 78 to 81 cm. Neither point came within 3 cm of the drawn arms or hands in either replay. This was the narrowest of the tested positions with no point conflicts at both wearer endpoints.

[Dashboard](http://127.0.0.1:8765/#overview) | [All thirty settings](../project/pull-locations.json) | [Why the points matter](pull-occupancy.md)

| Position in the standing drawing | Span | Contact at 60 kg | Contact at 120 kg | Within 10 mm at 60 / 120 kg |
|---|---:|---:|---:|---:|
| Earlier 30 cm height | 78 cm | 485 | 484 | 775 / 771 |
| **45 cm along the same lines** | **81 cm** | **0** | **0** | **0 / 0** |
| 60 cm along the same lines | 85 cm | 14 | 23 | 290 / 313 |
| 75 cm along the same lines | 88 cm | 0 | 0 | 0 / 0 |
| Waist height with outward shift | 91 cm | 0 | 0 | 22 / 22 |

The response is not monotonic. At the 45 cm height, widening by another 10 cm on each side brought back 53 and 52 collisions. The zero-height option follows the corrected force line down to waist level. It does not recreate the original waist points.

Eleven of the thirty settings had zero contacts at both starts, and six also had no recorded gap of 30 mm or less. Doubling the mesh resolution preserved both totals and the clear result at 45 cm. We chose the narrowest one to limit the space taken up by the rig. A narrower span does not guarantee a lower weight or cost.

Before spending time on another moving climb, check whether a support can reach these points without intersecting the body. Then repeat startup with the new geometry if it survives the full path check. The large number of frames here comes from only two recordings of one person.

## Why these positions?

Both wearer endpoints keep their own previously settled starting pose and a hypothetical 40 kg of gear. We held the far attachments fixed in the world. For each side we began at the raised point that passed the [earlier virtual startup](rear-start.md). We moved the point along its actual line until it reached the comparison height, then changed its distance to the left or right symmetrically. Heights are vertical distances above the original waist point in the drawing. This differs from a horizontal shift toward the back, which previously prevented the model from settling.

For the original upright pose only, we gave each line half the required vertical force and summed the two three-dimensional forces and their moments about the combined centre of mass. Moving a point along its line leaves the line of action unchanged. Changing only the lateral spacing keeps the pitch contribution unchanged for these symmetric loads. We verified both sums against the original reference at every position. This calculation does not predict startup, motion with unequal tension, or equipment mass and cost at a larger width.

## What counts as a conflict?

We kept the same position throughout each replay. The [point test](pull-occupancy.md) checks both pull points against both upper arms, forearms, hands and thumbs with three shoulder assumptions. Each column covers 13 body shapes across the same 7,768 frames from one performer. A frame and shape count once if either point touches or enters any of those parts under any model. The two recordings and filters are described in the [arm study](arm-gaps.md).

The summary also counts scenes within 10 and 30 mm of a point, including contact. Positive distances above 31 mm are capped. The gaps are sensitivity checks. We omitted support volume, the free lines, wall, equipment and other body regions. A clear point can still have a blocked path to it.

## Reproduction

Using the local movement dependencies and traces described in the arm study, run `python -B -m scripts.pull_locations --original tmp/roll-cases-299 --raised tmp/raised-cases-304 --output tmp/new-locations.json`. Repeat with another output path and `--resolution 64` for the finer mesh. The normal run also reproduces the earlier point check. Run `python -B -m unittest scripts.test_pull_locations` to check the committed summaries.
