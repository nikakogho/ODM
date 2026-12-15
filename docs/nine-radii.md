# Support thickness changes which hand gets blocked

**Keep the revised path for comparison. Check other stances before changing its bends again.** At a simulated radius of 10 mm, six positions put the left hand within the envelope of the upper wall contact itself under both endpoint conventions. Changing the path between the same endpoints cannot clear those six positions with the same poses and round ends. All six depend on how we draw the hand.

[Dashboard](http://127.0.0.1:8765/#overview) | [Earlier path comparison](nine-spans.md) | [Distances and counts](../project/nine-radii.json) | [Geometry](../scripts/nine_radii.js) | [Replay](../scripts/nine_radii.py)

## Which positions are blocked?

We used the same 46,311 positions per hand reconstruction across the two recordings. Each cell counts a position once if the arm crosses the wall or touches either version of a support or line. Different columns describe alternative interpretations of the same observations.

| Virtual radius | Original | Turn hand only | Wrist midpoint only | Both changes |
| --- | ---: | ---: | ---: | ---: |
| 0 mm | 1 | 2 | 6 | 2 |
| 2 mm | 1 | 2 | 6 | 2 |
| 5 mm | 1 | 3 | 10 | 2 |
| 10 mm | 9 | 6 | 19 | 24 |
| 15 mm | 21 | 9 | 44 | 62 |
| 20 mm | 32 | 15 | 74 | 119 |

The four columns include 1, 0, 6 and 2 arm crossings of the wall respectively at every radius. The two largest radii also carry a separate problem. Across the earlier 201 balance samples, a fixed upper bend came within 13.58 mm of the wall. The corresponding minimum for projected bends was 24.44 mm. The last two rows show sensitivity only. The contact ends themselves intentionally reach the wall in this model. We did not test actual contact shapes.

## What the 10 mm comparison tells us

| Position counted if blocked by | Original | Turn only | Midpoint only | Both |
| --- | ---: | ---: | ---: | ---: |
| Fixed tips, including wall crossings | 8 | 6 | 17 | 22 |
| Projected tips, including wall crossings | 9 | 6 | 18 | 23 |
| Either, including wall crossings | 9 | 6 | 19 | 24 |
| Upper span only, wall-clear sample | 8 | 6 | 13 | 0 |
| Lower span only, wall-clear sample | 0 | 0 | 0 | 22 |

The **22 lower conflicts** are all right-hand overlaps on the second climb. They occur along the final span. Neither endpoint nor its upper junction was within the envelope. This leaves open whether a different path could clear them. The remaining two out of 24 are arm crossings of the wall on that climb. Removing unusual wrist spans changes none of the counts at this radius.

The **upper conflicts** involve the left hand. We measured distance to the support endpoints separately. The short model had six common tip overlaps on the second climb, three with the original drawing and three with the wrist midpoint. Projecting the tip onto the wall added one. Turning the hand toward its recorded marker removed all tip overlaps. The [marker data](nine-grip.md) leave the grip uncertain. These conditional failures cannot establish that a real hand would collide.

## Controls and limits

- We wrapped each frame span, including the rear, in a uniform round envelope. The line radius stayed at 5.5 mm. These are sensitivity values. The earlier mass and balance model stayed fixed throughout.
- We tested sealed arm, forearm, hand and thumb meshes. The report stores one nearest part per span within the tested range, with endpoint distances capped above 20 mm shown as null. A span entirely inside the mesh also counts. Wall crossings remain in the comparison even when the arm cannot be evaluated as a usable position.
- At zero radius the 64-point mesh reproduced every earlier problem code and frame. Doubling the points per ring to 128 preserved the blocked positions and codes at all six radii for both conventions. Using 32 missed four wall crossings at zero radius. Refining the drawing cannot correct an inaccurate pose.
- The first climb contributed 17,778 positions and the second 28,533. The alternate waist estimate stays separate with 17,170 positions. The counts repeat observations of one performer on three model shapes crossed with 60, 90 and 120 kg wearer masses. Both climbs influenced the earlier search. Only poses eligible in that comparison were retained.
- These are static arm checks at one quarter support. Next, hold the route fixed and vary the stance across the support range. Count lost wall clearance separately and check the same individual frames. The [return failure](nine-bias.md) remains open. Nothing here establishes real fit, strength, loaded motion or safety.

## Reproduce

Prepare the private matched inputs using [the preceding comparison](nine-spans.md). Choose a fresh output file.

```powershell
$env:PYTHONPATH="tmp/pose-study"
python -B -m scripts.nine_radii --folder tmp/spans-repeat --output tmp/radii-repeat.json
python -B -m unittest scripts.test_nine_radii
```
