# Where do the lines pass the arms?

**Keep the 30 cm rise for virtual comparison only. Include its support before spending time on more climbing simulations.** Raising the pull point removed most of the close approaches to the free line. A straight link from the original waist point to the higher point put a solid path back through much the same space. This is a test of that particular route. A different support could change the result.

[Dashboard](http://127.0.0.1:8765/#overview) | [Aggregate results](../project/line-clearance.json) | [Earlier balance test](raised-response.md)

## What changed

Counts below are non-overlapping one-second intervals with at least one observed gap of 50 mm or less between a path and an arm or hand marker segment. The simulated start changes with wearer mass. Both use the **same recorded person**. Equipment in the starting model was 40 kg. None of these masses describes the recorded person.

| Nominal rise | Free lines, 60 kg | Including supports | Free lines, 120 kg | Including supports |
|---|---:|---:|---:|---:|
| Original | 12 / 33 | 12 / 33 | 13 / 34 | 13 / 34 |
| 10 cm | 4 / 33 | 13 / 33 | 4 / 34 | 14 / 34 |
| 20 cm | 1 / 33 | 13 / 33 | 1 / 34 | 14 / 34 |
| 30 cm | 0 / 33 | 13 / 33 | 1 / 34 | 14 / 34 |

In the original comparison, forearms were close in 179 of 183 flagged frames at the lighter start and 185 of 198 at the heavier one. At 30 cm, the three remaining flagged frames at the heavier start involved the right upper arm. Including the supports brought the counts back to 184 and 198 frames. No hand segment triggered the 50 mm comparison in the original or 30 cm free-line cases. The hand model ends at a marker and omits fingers and grasp.

At the initial pose the higher points lie almost exactly on the original lines. A straight support therefore recreates the original path by construction. During movement the support follows the waist while the upper line ends at a fixed point. The similarity persists through the replay. The [next comparison](torso-routes.md) checks paths from the torso against drawn body surfaces and recorded movement. No attachment strength or load transfer was calculated.

## How much motion survived?

The [CMU Graphics Lab Motion Capture Database](https://mocap.cs.cmu.edu/), funded by NSF EIA-0196217, provides [two playground climbs](body-lateral.md) of one subject. We reset placement every 121 frames at 120 Hz, starting at the first frame of each recording. This leaves tails of 111 and 63 frames. Of 70 whole intervals, 55 had continuous waist markers. The arms and hands were present throughout those 6,655 frames. We flagged 20 frames where either wrist span differed by over 20% from that side's recording median.

| Frame check | 60 kg start | 120 kg start |
|---|---:|---:|
| Any moving pull point at or beyond the virtual wall | 1,726 | 1,696 |
| Any arm or hand segment at or beyond the wall | 4,750 | 4,680 |
| Retained after all checks | 1,872 | 1,938 |
| Retained with a wrist above its shoulder, of 1,562 | 545 | 554 |
| Entire intervals retained | 5 | 6 |

Exclusions overlap. No filling of missing frames. Each height and both paths use the same frames per model start. The wall removes most of the motion because the recorded playground and virtual climb differ. Most intervals are partial. **Only one complete interval per start** had a close approach to the original line at 50 mm. The higher free lines had none in those complete intervals. Restricting the sample to the earlier 16 overlapping [turns](turn-travel.md) also missed every 50 mm approach to the original lines at the default alignment. This is a reason to keep broader movement in the comparison. The counts cannot give real-world collision rates.

## Geometry and sensitivity

- Register the recorded waist centre to the original midpoint between the two pull points. Apply the same [level frame and relative rotation](../scripts/turn_travel.py) throughout each interval. Keep the wall and upper endpoints fixed. Use the original and re-settled 10 cm starts from the finer quiet traces. Extend the original direction to rises of 20 and 30 cm for geometry only. Each point also moves outward and toward the wall. Those last two starts have no balance result.
- Measure the shortest three-dimensional distance between each finite line and six segments on both sides, from shoulder to elbow, elbow to the wrist marker midpoint and that midpoint to the hand marker. Check segment ends and interior closest points. Repeat including each straight link back to its moving original point. The probes of 25, 50, 75 and 100 mm are illustrative distances. No body thickness, slack, trunk, hardware size, between-frame motion or required clearance is inferred.
- Change initial heading by ±15 degrees or move the assumed waist centre by ±50 mm vertically or in depth, one change at a time. Compare all seven registrations on the same 1,417 or 1,525 frames per model start. The 30 cm free lines approach within 25 mm in one interval at **both** starts with +15 degrees. At 50 mm the linked 30 cm paths approach in 6–14 intervals across alignments, at least as many as the original paths in every paired comparison.
- Results store probes in ascending order, line counts left then right, limb counts upper arm, forearm then hand. These categories can overlap. Raw tracks remain external. No occupied trials or physical use follow from this screen.

## Reproduce

Use the verified [motion clips](rig-replay.md), [straight traces](span-replay.md), [original quiet runs](roll-response.md) and [raised quiet runs](raised-response.md). Rebuilding requires NumPy and ezc3d. Offline tests use NumPy and SciPy and require no local traces. Use a fresh output path.

```sh
python -B -m scripts.line_clearance --original tmp/new-roll --raised tmp/new-raised --output tmp/new-clearance.json
python -B -m unittest scripts.test_line_clearance desk.test_server
```
