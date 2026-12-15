# Moving the torso carried the hands through the virtual wall

**Keep the frame unchanged while we check how the model transfers a reach.** At full simulated support, the worst hand drawing had 786 blocked positions. Redrawing just the arms that newly crossed the wall, with the hands at their earlier positions, left 31. The calculation changes the pose assumption. The frame still obstructs some reaches.

[Dashboard](http://127.0.0.1:8765/#overview) | [Earlier thickness comparison](nine-radii.md) | [Five stances](../project/nine-levels.json) | [Hand targets](../project/nine-targets.json)

## What changed with stance?

The [balance calculation](../scripts/nine_levels.py) kept the revised path and the same mass distribution across five levels of vertical support. The [arm replay](../scripts/nine_levels.js) kept each arm fixed relative to the upper torso. We counted the same 46,311 positions per drawing across two climbs. Each cell gives **arm crossings of the wall / other positions blocked by a support or line**.

| Drawing | 0% | 25% | 50% | 75% | 100% |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original | 0 / 7 | 1 / 8 | 128 / 10 | 251 / 11 | 420 / 16 |
| Turn hand only | 0 / 6 | 0 / 6 | 26 / 4 | 46 / 4 | 82 / 4 |
| Wrist midpoint only | 0 / 11 | 6 / 13 | 152 / 18 | 305 / 14 | 774 / 12 |
| Both changes | 0 / 20 | 2 / 22 | 46 / 23 | 118 / 23 | 502 / 29 |

At full support, the torso's distance and angle relative to the wall both changed. In the last row, changing distance alone from the 25% stance produced 174 crossings. Changing angle alone gave 176. Together they gave 502, including 224 deeper than 5 mm. These comparisons swap terms in the wall clearance equation. Counts need not add because crossing the wall is a threshold event.

**The lasting conflicts are along the spans.** In the last row, the same 20 positions had right-hand conflicts on a lower span at all five levels. All came from the second climb on the tall shape, 13 at 60 kg and seven at 90 kg. Four positions in the original drawing had an upper conflict at every level. No position had an overlap with the same wall contact tip under both endpoint conventions at all five levels. This leaves the earlier quarter-support tip overlaps unresolved.

## Can the hands stay where they were?

The [second comparison](../scripts/nine_targets.py) revisited positions clear of the wall at 25% support that crossed it at 100%. For each arm crossing the wall, we [held the hand and thumb at their earlier world position and orientation](../scripts/nine_targets.js). The shoulder moved with the torso. We kept both arm segment lengths and chose the nearest possible elbow on the circle of solutions. An arm already clear of the wall kept its original drawing.

| Drawing | Newly lost to wall | Cleared both checks | Still hit a support or line | All blocked before | All blocked after |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original | 419 | 416 | 3 | 436 | 20 |
| Turn hand only | 82 | 76 | 6 | 86 | 10 |
| Wrist midpoint only | 768 | 755 | 13 | 786 | 31 |
| Both changes | 500 | 500 | 0 | 531 | 31 |

Every retested target was within the two segments' geometric reach. No retested position still crossed the wall. The largest elbow displacement from the full-support drawing was 19.71 mm. The last column keeps all earlier wall losses and all full-support conflicts outside the retest. In the last row that leaves two wall crossings and 29 support conflicts.

We chose the retest sample after seeing failures. The table shows how sensitive the result is to that choice of pose. Next, apply a consistent hand target rule before looking at conflicts. Count targets outside reach, newly blocked positions and cleared positions separately. Holding both hands fixed is a comparison for the model. The recordings do not establish that both hands were gripping holds.

## Controls and limits

- The 25% replay matched earlier individual arm distances, endpoint checks within the tested radius and wall classifications. We kept the virtual 10 mm support radius and 5.5 mm line radius. A hit under either fixed or projected tips counts once. The two fixed anchors verified the world coordinates used for the hand comparison.
- At each of the 45 stances we measured the closest fixed frame segment to the rectangular equipment envelopes. The smallest centreline distance was 24.93 mm, leaving 14.93 mm after the assumed radius. No allowance for fasteners, deformation or additional hardware is included.
- The sample repeats observations of one performer across three model shapes and 60, 90 and 120 kg wearer masses. Equipment remains a separate assumed 30 kg. Both climbs influenced the earlier path search. The alternate waist estimate is reported separately. Previous selection excluded many wall conflicts, so these counts cannot estimate real-world frequency.
- These static solutions do not check anatomical joint limits, continuous reach, grip, self-contact, strength or loaded movement. The [return failure](nine-bias.md) remains open. No human use is validated.

## Reproduce

Use the [private matched inputs](nine-spans.md) and fresh output paths. Compare the first output with the tracked report before the second step.

```powershell
$env:PYTHONPATH="tmp/pose-study"
python -B -m scripts.nine_levels --folder tmp/spans-repeat --output tmp/levels-repeat.json
python -B -m scripts.nine_targets --folder tmp/spans-repeat --output tmp/targets-repeat.json
python -B -m unittest scripts.test_nine_levels
```
