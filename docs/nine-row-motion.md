# Does the frame hit the pack during the climb?

**The revised layout kept at least 22.67 mm of space at 60 kg and 14.88 mm at 120 kg.** We used the same short body shape with two wearer weights. Each carried 30.51 kg of gear, rose about half a metre and came back down. The feet lost contact twice after landing in every run with a layout-specific return. The first landing force remains unresolved.

[Dashboard](http://127.0.0.1:8765/#overview) | [Four replays](../project/nine-row-motion.json) | [Clearance bounds](../project/nine-row-gap.json) | [Earlier static comparisons](nine-row-choice.md)

## How the layouts compared at 60 kg

Both layouts used the same equipment masses, the same 155 mm reference plane and the same simulated drive. The old layout put the brakes above the drive and battery. The new layout swapped those rows and moved both 10 mm closer to the torso. The bottom row stayed fixed. We recomputed the upper segment's centre of mass and diagonal inertia, then solved for each layout's own return length. Both old runs reproduced the [earlier results](nine-reverse.md) exactly.

| Layout | Time step | Rise | Minimum space after subtracting frame radius | Time off floor after landing | Lowest support in last second |
| --- | ---: | ---: | ---: | ---: | ---: |
| Old | 0.25 ms | 506.48 mm | 20.93 mm | 33.0 ms | 88.14% |
| Old | 0.50 ms | 506.48 mm | 20.93 mm | 32.5 ms | 88.20% |
| Revised | 0.25 ms | 506.67 mm | 22.67 mm | 34.0 ms | 97.20% |
| Revised | 0.50 ms | 506.67 mm | 22.67 mm | 33.0 ms | 97.15% |

Support is relative to foot force in the initial tensioned stance. All four runs finished at 24 seconds within 0.03% of their starting force. That hides both interruptions. In the first 50 ms after landing, halving the time step changed the peak from 497 to 1,019 N on the revised layout and from 285 to 1,043 N on the old one. Even their order reversed. These peaks cannot predict a real landing load.

## What changed at 120 kg?

We rebuilt the moving body and frame for the heavier wearer, keeping the same equipment. In the [static check](../project/nine-row-heavy.json), only the step back from full support gave a stationary contact reading with one usable position estimate. The approach to full support and the fully unloaded floor both failed that check. Both layouts then completed the [moving return](../project/nine-row-heavy-motion.json) at both time steps.

| Layout | Time step | Rise | Minimum space after subtracting frame radius | Time off floor after landing | Lowest support in last second |
| --- | ---: | ---: | ---: | ---: | ---: |
| Old | 0.25 ms | 507.75 mm | 12.16 mm | 58.75 ms | 99.64% |
| Old | 0.50 ms | 507.75 mm | 12.16 mm | 57.0 ms | 99.64% |
| Revised | 0.25 ms | 508.03 mm | 14.88 mm | 59.0 ms | 99.68% |
| Revised | 0.50 ms | 508.03 mm | 14.88 mm | 58.5 ms | 99.68% |

The [closest recorded positions](../project/nine-row-heavy-gap.json) came within the first half second. At the end of the trip, support looked steadier than at 60 kg even though the feet had spent longer off the floor after first contact. The initial peak changed from 727 to 1,585 N on the revised layout and from 602 to 1,718 N on the old one when we halved the time step. The first 50 ms impulse stayed between 2.39 and 2.41 N s across all four.

The revised model drew about 435 J and sent 139 J back toward the battery during the 12-second return, including landing and the final hold. Power flowed back for 4.02 seconds. We checked energy in both directions against the drive and battery totals on each run. This says nothing about whether the separately priced pack can receive that power.

## At 60 kg, can one layout use the other's return length?

**The two directions gave different answers.** We [swapped the final approach requests](../project/nine-row-cross.json), a difference of only 0.2174 mm. The ascent and every sampled relative pitch through 20.5 seconds matched each layout's own control. Only the final approach changed. The controller still used its own reading to choose the last part of the return.

- With the shorter request on the old layout, the feet were still off the floor at 22 seconds. Both runs stopped without a position estimate. There is no final support result.
- With the longer request on the revised layout, both returns finished. Time off the floor after landing fell to zero at 0.50 ms steps and 0.50 ms at 0.25 ms steps. The impulse in the first 50 ms nearly doubled from 1.61 to 3.18 N s. The timing change trades one problem for another.

Keep the individually calculated references as controls. The swap shows why copying a single absolute length between drawings can fail. It does not determine the precision required of a physical system.

## What the space measurement means

We checked 16 frame segments against nine rigid boxes. The [calculation](../scripts/nine_row_gap.py) reproduced 42 static endpoints. It bounds the minimum distance over the entire interval between the smallest and largest relative pitches recorded in each run. The bound uses the furthest corner's distance from the pivot to limit how far the boxes can move over a given angle. Each bracket is narrower than 0.002 mm. The table subtracts a 10 mm comparison radius and rounds the lower bound down.

At both weights, the closest pair stayed the same, frame segment 8 and box 3 in the fixed bottom row, counting from zero. Changes in relative pitch created the extra space. The closest recorded point occurred at 60 kg near 23.17 seconds in the old layout and 0.47 seconds in the revised one. Checking only the two static endpoints misses both.

This calculation excludes flex, padding, hardware details, contact with the wearer, out-of-plane motion and any pitch outside the recorded extremes. The [128 virtual bodies](nine-row-choice.md) were a separate fit and standing comparison. The [priced equipment](nine-system-gaps.md) still differs from the moving model. The replay uses the earlier 16:1 drive and 9 Ah supply while the partial budget uses integrated 9:1 drives and a 5 Ah supply. No result authorises human use.

## Reproduce

Use the contact study environment with a fresh scratch folder and output paths. The motion and distance reports share the same raw recordings for each weight. Each includes their SHA-256 hashes.

```shell
python -B -m scripts.nine_row_motion_cases --folder tmp/row-repeat
python -B -m scripts.nine_row_motion --folder tmp/row-repeat --output tmp/row-motion-repeat.json
python -B -m scripts.nine_row_gap --folder tmp/row-repeat --output tmp/row-gap-repeat.json
python -B -m scripts.nine_row_cross_cases --prior tmp/row-repeat --folder tmp/cross-repeat
python -B -m scripts.nine_row_cross --folder tmp/cross-repeat --output tmp/row-cross-repeat.json
python -B -m scripts.nine_row_heavy --output tmp/heavy-static-repeat.json
python -B -m scripts.nine_row_heavy_cases --folder tmp/heavy-repeat
python -B -m scripts.nine_row_heavy_motion --folder tmp/heavy-repeat --output tmp/heavy-motion-repeat.json
python -B -m scripts.nine_row_heavy_gap --folder tmp/heavy-repeat --output tmp/heavy-gap-repeat.json
python -B -m unittest scripts.test_nine_row_heavy scripts.test_nine_row_heavy_motion scripts.test_nine_row_heavy_gap
python -B -m unittest scripts.test_nine_row_motion scripts.test_nine_row_gap scripts.test_nine_row_cross
```
