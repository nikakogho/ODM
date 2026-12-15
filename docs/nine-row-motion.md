# Does the frame hit the pack during the climb?

**The revised layout kept at least 22.67 mm of space between the modelled frame surface and the boxes.** One short 60 kg virtual wearer carried 30.51 kg, rose about half a metre and came back down. The feet lost contact twice after landing. The final second was steadier with the revised layout, but the first landing force remains unresolved.

[Dashboard](http://127.0.0.1:8765/#overview) | [Four replays](../project/nine-row-motion.json) | [Clearance bounds](../project/nine-row-gap.json) | [Earlier static comparisons](nine-row-choice.md)

## How the layouts compared

Both layouts used the same equipment masses, the same 155 mm reference plane and the same simulated drive. The old layout put the brakes above the drive and battery. The new layout swapped those rows and moved both 10 mm closer to the torso. The bottom row stayed fixed. We recomputed the upper segment's centre of mass and diagonal inertia, then solved for each layout's own return length. Both old runs reproduced the [earlier results](nine-reverse.md) exactly.

| Layout | Time step | Rise | Minimum space after subtracting frame radius | Time off floor after landing | Lowest support in last second |
| --- | ---: | ---: | ---: | ---: | ---: |
| Old | 0.25 ms | 506.48 mm | 20.93 mm | 33.0 ms | 88.14% |
| Old | 0.50 ms | 506.48 mm | 20.93 mm | 32.5 ms | 88.20% |
| Revised | 0.25 ms | 506.67 mm | 22.67 mm | 34.0 ms | 97.20% |
| Revised | 0.50 ms | 506.67 mm | 22.67 mm | 33.0 ms | 97.15% |

Support is relative to foot force in the initial tensioned stance. All four runs finished at 24 seconds within 0.03% of their starting force. That hides both interruptions. In the first 50 ms after landing, halving the time step changed the peak from 497 to 1,019 N on the revised layout and from 285 to 1,043 N on the old one. Even their order reversed. These peaks cannot predict a real landing load.

## Can one layout use the other's return length?

**The two directions gave different answers.** We [swapped the final approach requests](../project/nine-row-cross.json), a difference of only 0.2174 mm. The ascent and every sampled relative pitch through 20.5 seconds matched each layout's own control. Only the final approach changed. The controller still used its own reading to choose the last part of the return.

- With the shorter request on the old layout, the feet were still off the floor at 22 seconds. Both runs stopped without a position estimate. There is no final support result.
- With the longer request on the revised layout, both returns finished. Time off the floor after landing fell to zero at 0.50 ms steps and 0.50 ms at 0.25 ms steps. The impulse in the first 50 ms nearly doubled from 1.61 to 3.18 N s. The timing change trades one problem for another.

Keep the individually calculated references as controls. The swap shows why copying a single absolute length between drawings can fail. It does not determine the precision required of a physical system.

## What the space measurement means

We checked 16 frame segments against nine rigid boxes. The [calculation](../scripts/nine_row_gap.py) reproduced 42 static endpoints. It bounds the minimum distance over the entire interval between the smallest and largest relative pitches recorded in each run. The bound uses the furthest corner's distance from the pivot to limit how far the boxes can move over a given angle. Each bracket is narrower than 0.002 mm. The table subtracts a 10 mm comparison radius and rounds the lower bound down.

The closest pair stayed the same, frame segment 8 and box 3 in the fixed bottom row, counting from zero. Changes in relative pitch created the extra space. The closest recorded point occurred near 23.17 seconds in the old layout and 0.47 seconds in the revised one. Checking only the two static endpoints misses both.

This calculation excludes flex, padding, hardware details, contact with the wearer, out-of-plane motion and any pitch outside the recorded extremes. The [128 virtual bodies](nine-row-choice.md) were a separate fit and standing comparison. The [priced equipment](nine-system-gaps.md) still differs from the moving model. The replay uses the earlier 16:1 drive and 9 Ah supply while the partial budget uses integrated 9:1 drives and a 5 Ah supply. No result authorises human use.

## Reproduce

Use the contact study environment with a fresh scratch folder and output paths. The two reports share the same raw recordings. Each includes their SHA-256 hashes.

```shell
python -B -m scripts.nine_row_motion_cases --folder tmp/row-repeat
python -B -m scripts.nine_row_motion --folder tmp/row-repeat --output tmp/row-motion-repeat.json
python -B -m scripts.nine_row_gap --folder tmp/row-repeat --output tmp/row-gap-repeat.json
python -B -m scripts.nine_row_cross_cases --prior tmp/row-repeat --folder tmp/cross-repeat
python -B -m scripts.nine_row_cross --folder tmp/cross-repeat --output tmp/row-cross-repeat.json
python -B -m unittest scripts.test_nine_row_motion scripts.test_nine_row_gap scripts.test_nine_row_cross
```
