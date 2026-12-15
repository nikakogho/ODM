# Most of the panel difference is present at the start

**The virtual wearer already leans about 13° when the moving simulation begins.** The separate upright drawing has zero tilt. On all 13 drawings, the difference between those two poses mattered more for fixed upper-panel lengths than the following three seconds of motion. We have no recorded movement between upright and that first stance.

[Open the comparison on the desk](http://127.0.0.1:8765/#overview) · [Results for each drawing](../project/entry-panels.json) · [Replay calculation](../scripts/entry_panels.py)

## Compare the same poses three ways

We used the [two moving starts](split-motion.md) for a simulated 120 kg wearer with the shorter sole geometry and 30 kg of gear. We took the torso tilt relative to drawing vertical and applied it separately to 13 synthetic builds. The limbs retained their standing directions. This tests the drawing under a common motion. It does not simulate 13 different wearers.

| What is included | 7.010 kg below the waist | 8.041 kg below the waist |
| --- | ---: | ---: |
| Initial torso tilt | 12.94° | 12.56° |
| Tilt over the three seconds | 12.56–13.79° | 12.19–13.37° |
| Upright drawing and first simulated pose | 9.06% | 8.79% |
| Three seconds of motion alone | 0.90% | 0.86% |
| Upright drawing and all of the motion | 9.68% | 9.38% |

Each percentage gives the smallest possible worst length error if every one of 560 upper-panel edges can have its own fixed target. For each drawing and each comparison we let the model see all included poses, choose the midpoint of each edge's smallest and largest lengths, and measure the largest absolute percentage deviation from its target. We report the worst of the 13 drawings. The short drawing set all six maxima.

These results are optimistic bounds. Independent target lengths may be impossible to realise together. Each comparison chooses its own targets, so the three percentages do not add. Adding the full movement to the initial pair increased the ideal error by at most **0.62 percentage points** on any drawing. The [earlier lift](ascent-panels.md) used a different supported start and had a 0.39% motion-only result at 120 kg.

## What one adjustment can do

With a single upper scale set using the upright drawing, the largest error across upright and motion was **27.17%** with 7.01 kg below and **26.72%** with 8.041 kg below. Choosing a single scale after seeing all poses lowered those values to 21.01% and 20.72%. One scale also has to account for the differences in shape between each drawing and the reference. These percentages describe geometry only. They do not measure fabric strain or fit.

**Next decision.** Compare a scale chosen upright against one chosen from the first simulated stance, then keep each fixed. Score both during the recorded motion and back at upright. Check whether any improvement depends on giving up the upright fit before considering a change to the drawing.

## Checks and limits

We used the [same panel calculation](../scripts/ascent_panels.js) and recovered the original 16-pose controls for every drawing. We removed the lower segment rotation before applying the [drawing alignment](../scripts/frame_fit.py), then checked the result against the difference of the two recorded angles. We kept the original simulation start in both weight cases.

Each of four runs contributed 121 samples at 25 ms intervals. The table uses the finer integration step of 0.25 ms. Changing it to 0.50 ms changed any individual score by less than 0.00052 percentage points. Keeping every other saved frame left the motion scores unchanged. Unsampled extremes remain possible. This study covers a short symmetric transfer and one simulated wearer mass. It cannot establish adjustment across 60–120 kg, bodily clearance, load transfer or safety.

## Reproduce

Use the simulation environment and Node with a fresh destination. The test repeats the drawing calculation using the recorded motion.

```sh
python -B -m scripts.entry_panels --output tmp/check-entry-panels.json
python -B -m unittest scripts.test_entry_panels
```
