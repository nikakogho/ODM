# Can the paired boxes move apart?

**Moving the pairs sideways still leaves too much weight behind the short model.** Even with extra width and no allowance for mounts, the upper equipment centre must sit at least 13.0 cm behind the waist centre to clear the movement drawings. For a 60 kg wearer the more generous of two joint assumptions requires it to sit no more than 8.7 cm behind. These are limits in a virtual model. Neither endpoint represents a working layout.

[Dashboard comparison](http://127.0.0.1:8765/#carried) · [Earlier divided layout](divided.md) · [Calculation results](../project/lateral-report.json)

## What changed

We kept the same [17 volume and weight estimates](block-volume.md) on the upper body, with a total mass of 35.337 kg. The other 26.806 kg of equipment remains on the lower segment. Only the upper volumes enter this space check. The user mass and shape are separate inputs. The short and middle examples are [synthetic subgroup medians](rig-profiles.md). A 60 kg short model is a stress case.

The earlier search reserved all the space between two matching boxes. This time the seven pairs can move apart, leaving a gap for the hands. Each pair stays mirrored, with the same height, depth and orientation. Three single boxes stay centred. Each box can take any axis permutation and any continuous translation within its region. Settings can differ by shape and mass but stay fixed relative to the torso throughout both clips.

The original window was 420 mm wide and ran from 150 mm below to 420 mm above the waist centre. A box must lie entirely within the front region, 140 to 350 mm forward, or the rear region, 140 to 420 mm behind. We also tested 620 mm total width, then allowed the front region to start just 100 mm forward. The rear depth limits stayed fixed.

## Why the motion sample matters

We kept the original 17 drawings per shape, including standing. We added 662 sampled frames, then the other 7,248 complete frames from the [same two recordings](rig-replay.md) of one performer. The numbers below give the most mass that could still go in front after ruling out individual positions. The remaining boxes can overlap one another in this calculation, so even that amount may be impossible.

| Shape and allowed space | Motion included | Upper limit on front mass | Furthest possible forward centre, relative to waist |
|---|---|---:|---:|
| Short, separated pairs | Sample | 23.28 kg | +73.2 mm |
| Short, centred pairs | All complete frames | 4.80 kg | −130.3 mm |
| Short, separated pairs | All complete frames | 4.80 kg | −130.3 mm |
| Short, wider | All complete frames | 4.80 kg | −130.3 mm |
| Short, wider and deeper in front | All complete frames | 4.80 kg | −130.3 mm |
| Middle, separated pairs | All complete frames | 21.26 kg | +63.2 mm |
| Middle, wider and deeper in front | All complete frames | 23.28 kg | +84.4 mm |

On the short drawing only one paired group and two singles retain any front positions. Mesh resolution matters. Using only the coarser mesh in the expanded space leaves another 4.96 kg pair unresolved, with a forward bound of −80.2 mm. The finer mesh alone and both together give −130.3 mm. The conclusion requires clearance on both representations. The middle example remains inconclusive.

## How positions were ruled out

The [vertex collector](../scripts/lateral_vertices.js) records body and primary harness surface vertices in the torso frame. We fold left and right into the same half-space because placements are mirrored. Each occupied 1 mm cube contains at least one vertex used by a triangle. We omit vertices within 0.00001 mm of a cube boundary.

The [space check](../scripts/lateral_bounds.py) groups continuous translations by the cell containing the lower corner. For an edge of length w mm that starts in cell i, all cells from i + 1 up to but excluding i + floor(w) are inside the edge for every placement in that cell. A centred edge starts exactly at zero. A three-dimensional prefix sum checks these interior cells. One vertex inside the box rules out the entire placement interval. A missing vertex leaves the interval unresolved. A triangle can cross a box even if all its corners miss.

For rear positions we ignore every obstacle. We also ignore box-to-box interference, wall crossings, connections, casing and spacing. Each group gets its most favourable independent depth, and the height bounds are independent too. This deliberately overestimates the available space. It avoids treating a coarse occupied cell as proof that every translation fails.

## How far forward would the load need to be?

The [inverse balance check](../scripts/lateral_pitch.py) uses the same [contact model](posture.md), including the ±0.02 rad setting window, 16 mm contact midpoint allowance and 10% minimum share per contact. The joint torque has to balance both the upper segment's gravity and the remainder of the external moment. We bound both requirements over 160 lower pitch intervals and 2,560 upper pitch intervals. Outside the upper pitch window the restoring torque exceeds the maximum gravitational moment. Within it, the forward coordinate enters the gravity moment with a positive coefficient. This lets us calculate a necessary lower bound on that coordinate without choosing a root or assuming a monotone response.

| Wearer mass | Shortfall using hip reference | Shortfall using waist reference |
|---:|---:|---:|
| 60 kg | 43.8 mm | 54.9 mm |
| 70 kg | 41.6 mm | 52.0 mm |
| 80 kg | 39.7 mm | 49.5 mm |
| 90 kg | 38.1 mm | 47.4 mm |
| 100 kg | 36.7 mm | 45.5 mm |
| 110 kg | 24.6 mm | 43.9 mm |
| 120 kg | 6.9 mm | 42.7 mm |

The gaps compare the most forward available centre with the minimum needed for static balance. All 14 checks exclude this family on the short drawing. The seven masses do not cover every intermediate weight. Doubling the angular resolution preserves the exclusions. The same bound retains all 14 known static solutions from the earlier divided layout for this shape.

## Next decision

Check whether smaller paired volumes can occupy the space alongside the torso, between the front and rear regions. Keep the current mass ledger and reject placements inside the body. The earlier side-box result only tested two large boxes. This study does not settle smaller side placements, tilted boxes, different mass estimates or motion relative to the torso. We stopped before timed dynamics. No result establishes physical suitability.

## Reproduction

The offline tests use Python, NumPy and Node. Regenerating the maps also needs the verified local motion sources from the earlier replay. Use fresh destinations. The binary maps stay outside Git.

```sh
python -B -m unittest scripts.test_lateral
node --test scripts/test_lateral.js
python -B -m scripts.lateral_maps --folder tmp/new-short
python -B -m scripts.lateral_maps --folder tmp/new-middle --profile middle
python -B -m scripts.lateral_report --short tmp/new-short --middle tmp/new-middle --output tmp/new-lateral.json
```
