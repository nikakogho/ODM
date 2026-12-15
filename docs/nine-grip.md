# The lower support needs a separate check

**Changing only the upper connection left the same 391 positions blocked in every layout on the second climb** when we used the wrist midpoint and turned the hand toward its recorded marker. The earlier drawing had no lower support conflicts on that matched sample. Which part gets in the way depends on how we reconstruct the hand.

[Dashboard](http://127.0.0.1:8765/#overview) | [Comparison](../project/nine-grip.json) | [Same positions across layouts](../project/nine-grip-overlap.json) | [Earlier elbow test](nine-elbow.md)

## Blocked positions on the two climbs

| How the arm was drawn | First, original | First, near wall | Second, original | Second, near wall |
| --- | ---: | ---: | ---: | ---: |
| Earlier drawing | 208 | 56 | 24 | 151 |
| Turn hand only | 202 | 20 | 72 | 112 |
| Wrist midpoint only | 90 | 12 | 257 | 235 |
| Both changes | 90 | 10 | 420 | 393 |

The near-wall connection had fewer conflicts across the two climbs combined under each reconstruction. On the second climb alone the preferred layout switched when the wrist estimate changed. Neither layout cleared both recordings. We kept 17,778 model positions on the first climb and 28,533 on the second where every reconstruction cleared the wall on all nine layouts. These counts pool repeated observations from one performer across three shapes and three wearer masses of 60, 90 and 120 kg.

With both changes on the second climb, the near-wall layout lost all 151 previous conflicts but acquired 393 new ones. The [overlap check](../scripts/nine_grip_overlap.py) found 391 of those same positions hit a lower support across every upper connection. That count fell to 231 with the midpoint alone, 50 with hand rotation alone and zero in the earlier drawing. No position in this climb was blocked across every layout and every reconstruction.

## What changed in the model

The [replay](../scripts/nine_grip_cases.py) kept the elbow location and forearm length fixed. The earlier model points the forearm toward one wrist marker. The midpoint variant points it halfway between two markers. The [hand rotation](../scripts/nine_grip_cases.js) turns the drawn hand and thumb around the wrist toward the direction from that midpoint to the hand marker. The marker does not establish hand roll or grip. These are alternative interpretations of the same recordings.

The [comparison](../scripts/nine_grip.py) reproduced the previous counts before matching samples. The first recording had 3,728 complete frames and 618 incomplete. The second had 4,182 complete and 116 incomplete. All complete frames had the extra markers. With both changes, 2,305 first-climb model positions lost wall clearance and 472 gained it. The corresponding second-climb counts were 1,329 and 872. A position that crossed the wall never counted as a cleared conflict.

Removing frames where either wrist bar length differed by over 20% from its recording median excluded 114 frames on the first climb and two on the second. This left 16,752 and 28,515 matched model positions. The 391 common lower conflicts remained. The alternate waist estimate stays separate. Torso balance, assumed 30 kg of gear and the quarter-support comparison follow the [earlier study](nine-branch.md).

## Why the earlier elbow result changed

On the short model, the [midpoint reconstruction](../project/nine-midpoint.json) moved the drawn wrist about 64 to 65 mm across 30 previously blocked positions. The earlier forearm obstruction bound no longer held in any of the 28 cases where it had been established. Losing that bound alone cannot show clearance.

The [new search](../project/nine-grip-recheck.json) held the reconstructed hands fixed and varied the left elbow in one-degree steps. With both changes, nine of those 28 cases cleared directly and 17 more had at least one clear pose. One crossed the wall and one remained unresolved. Some alternatives required over 90 degrees of rotation. The old bound remains conditional on the old wrist and shoulder positions. Neither check establishes joint feasibility, continuous movement, loaded fit or human safety.

## Next decision

Locate the 391 shared crossings along the lower support. Separate conflicts at fixed endpoints from those along the path before considering another layout. Keep the other reconstructions and both climbs as controls.

## Reproduce

Use the [earlier elbow inputs](nine-elbow.md) and keep intermediate files local. Choose fresh paths. The overlap and recheck scripts compare against the tracked reports.

```powershell
$env:PYTHONPATH="tmp/pose-study"
python -B -m scripts.nine_grip_cases --folder tmp/grip-repeat
python -B -m scripts.nine_grip --folder tmp/grip-repeat --output tmp/grip-result.json
python -B -m scripts.nine_midpoint --folder tmp/elbows-repeat --output tmp/midpoint-repeat.json
python -B -m scripts.nine_grip_overlap --folder tmp/grip-repeat --output tmp/overlap-repeat.json
python -B -m scripts.nine_grip_recheck --folder tmp/grip-repeat --elbows tmp/elbows-repeat --output tmp/recheck-repeat.json
python -B -m unittest scripts.test_nine_grip
```
