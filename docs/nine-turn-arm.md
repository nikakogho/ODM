# Which arm conflicts could a local change resolve?

**Test a single change to both sides of the upper chest band.** Every chest and arm crossing was confined to the two upper strips within 26 degrees of either side in the drawing. None touched a column shared with a panel. Resolving them all could bring the combined result from 108 to **111 of 128 drawings**. This is an upper bound. We have not changed the shape or demonstrated those gains.

[Results](../project/nine-turn-arm.json) | [Affected triangles](../scripts/nine_turn_arm.py) | [Both turn directions](nine-turn-pair.md)

## What limits the improvement?

Eight drawings had a conflict involving an arm, forearm, hand or thumb across the 51 sampled poses. We counted each combination of drawing, pose and named pair once, even if both meshes flagged it. A drawing could fail on several pairs, and five of the eight had conflicts on the right arm while seven had conflicts on the left.

| Surface against the arm | Original 27 pose events | Additional 24 right-turn events | Events away from joins | Maximum additional drawings away from joins | Maximum ignoring joins |
| --- | ---: | ---: | ---: | ---: | ---: |
| Chest band | 7 | 8 | 15 | 3 | 3 |
| Waist band | 10 | 9 | 0 | 0 | 1 |
| Hip panels | 10 | 2 | 7 | 0 | 0 |
| All three | 27 | 19 | 22 | 3 | 4 |

All three potential chest gains were in the second group of 64. Two drawings had both arms involved. Of the 15 chest events, 13 involved the right arm and two involved the left. Removing only the right-arm events could recover one drawing, and removing only the left-arm events would recover none. The eight chest events in the additional turns involved only right arms and two of the same three drawings.

## How the bound works

We replayed only the reported pairs on the affected drawings. The original 28 and 56 meshes reproduced 13 and 15 chest events respectively. Both detected all 19 waist and 12 hip events. We classified an event as away from joins only when every crossed triangle on every reporting mesh avoided both end rows of a hip panel or every shared column of a band. This conservatively excludes more than just the pinned vertices. For example, two waist events touched an actual pinned vertex, while all 19 touched a shared column. A shared column by itself does not prove a crossing is impossible to fix.

We removed the indicated events in the analysis and kept every other failure. Each recovered drawing still had to clear the equipment and the zero-pull stance across the 60 to 120 kg wearer interval with both equipment estimates. The fixed 10 mm placement, right hip curve, original surface checks and extra hip-to-thigh probes stayed in place. We counted each drawing only once.

The next comparison should preserve the lower rim and all shared columns, alter only the two upper strips near both sides, and check the unchanged control, new torso crossings, panel joins, triangle shapes and all original poses. The 30 degree window in the report is an angular region of the original mesh. Physical clearance remains unknown. The model does not establish that the contour can change without creating new conflicts.

## Reproduce

Use the raw folder from the [paired replay](nine-turn-pair.md) and an unused output path.

```powershell
$env:PYTHONPATH='tmp/pose-study'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_turn_arm --folder tmp/turn-repeat --output tmp/arm-repeat.json
python -B -m unittest scripts.test_nine_turn_arm
```
