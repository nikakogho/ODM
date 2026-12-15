# The lower supports block more reaches than the lines

**Wider spacing cleared the original four poses. It still interfered with arm positions from both climbs.** The next comparison should check whether the arms occupy the support endpoints. A new path between fixed endpoints could only help if those endpoints are clear.

[Dashboard](http://127.0.0.1:8765/#overview) | [Static comparison](../project/nine-spacing.json) | [Recorded arm directions](../project/nine-reach.json) | [Previous frame](nine-detour.md)

## How much did the spacing help?

The [inventory](../project/box-audit-inputs.json) uses nominal 11 mm line. We tested a 5.5 mm radius about each straight virtual line. The unloaded start is a geometric comparison only. A slack line could follow a different path.

On the tall 120 kg drawing with elbows raised, the original line intersected the right forearm at the start and at 199 of the 200 positive support levels. Three meshes reproduced the earlier start distances. Moving each origin 10 mm outward cleared the four original arm poses. A 25 mm change also cleared the closest case in the initial comparison. We kept the smaller change for the wider test.

The [balance calculation](../scripts/nine_spacing.py) retains the remote endpoints and compares both layouts at 201 static states in each of nine cases. Three shapes are crossed with 60, 90 and 120 kg wearers. The 30 kg equipment comparison stays separate. The laterally symmetric change adds about 10 mm to the combined model link lengths. For the revised frame, we scaled the historical mass by length including the earlier rear detour. This leaves 0.886–0.893 kg unplaced at the centre. The smallest standing heel margin is 1.52 mm. These are estimates.

The [clearance check](../scripts/nine_spacing.js) tests the straight lines against body surfaces and expanded boxes. Both frame drawings use zero-thickness supports. With the wider spacing the smallest gap from the line surface was about 4 mm. The extra arm configurations exposed a different issue. On the middle 120 kg model, reaching forward crossed a lower support in 104 sampled states where the arms stayed clear of the wall. Both mesh resolutions and both contact conventions agreed.

## A harder test using recorded arms

We held each virtual body at 25% vertical support and transferred only the arm directions from the two recordings. Both recordings come from one performer. The [replay](../scripts/nine_reach.py) uses the recorded arms relative to the torso and the [geometry check](../scripts/nine_reach.js) excludes positions where an arm crossed the wall. The hands follow the forearms. The matched counts below use the finer mesh and the second clip. The same positions cleared the wall in each spacing in this clip.

| 120 kg shape | Comparable positions | Original line conflicts | Wider line conflicts | Lower support conflicts with wider spacing |
| --- | ---: | ---: | ---: | ---: |
| Tall | 3,077 | 179 | 44 | 456 |
| Middle | 3,379 | 0 | 0 | 323 |

The tall result includes 445 positions where both the fixed contact tips and the projections onto the wall gave lower support conflicts. The coarser mesh flagged 454 positions with either convention. The categories overlap. The finer mesh also flagged 25 upper support conflicts and eight on the rising segments on the tall shape.

The first clip also exposed conflicts. With wider spacing, 431 of 1,930 wall-clear paired positions on the tall shape crossed a lower support. Both waist estimates gave the same counts. Among the 65 additional wall-clear positions with only one estimate, 29 crossed a lower support and three crossed a line.

These are repeated observations at a fixed stance. They do not estimate the probability of interference in a climb. Footwork, a moving torso, omitted recording frames, the actual equipment masses and harness adjustment remain open. No human use has been assessed.

## Reproduce

Use the existing replay inputs and fresh paths. The second calculation reads the tracked first result.

```powershell
$env:PYTHONPATH="tmp/pose-study"
python -B -m scripts.nine_spacing --output tmp/spacing-repeat.json
python -B -m scripts.nine_reach --output tmp/reach-repeat.json
python -B -m unittest scripts.test_nine_spacing
```
