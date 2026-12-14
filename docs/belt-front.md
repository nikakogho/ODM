# Can the belt leave more room in front?

[Compare the two belt shapes](http://127.0.0.1:8765/#beltfront). **Both dips cleared the three right-step crossings in the virtual drawing.** One panel on one model still starts downward with the shallower dip. The deeper version removed that reversal too. The drawings say nothing about the effect of reducing the belt area on pressure, support or strength.

## Is the original problem in the bands or in the panels?

The [direct chest join](chest-rim.md) connected all four upper panels to the bottom of the chest band. The two front panels crossed the belt on three of 5,428 right steps, counting a model once if either panel crossed. We traced the band surfaces separately on every build and kept the original overlapping join, resampling alone and the shifted join as controls.

- The chest band itself crossed the waist band on all three of those models on the 28-point grid and on two of them at 56 points. This result held for all four joins. Changing the panel shape alone cannot remove those band intersections.
- On the finer grid the third model still had a panel crossing the belt. Checking only the bands misses it.
- In the direct join, on 21 models at least one chest endpoint was level with or below its waist endpoint along the pelvis vertical. On five models that happened along the torso axis. We also checked the first segment leaving the waist and the last approaching the chest along the respective axes. All three models with crossings appeared in all four checks. The direction check alone flags more drawings than the intersection test.

The [paired results](../project/band-order.json) retain each check separately. Zero means within the geometric tolerance of 0.0000001 drawing units. Neither the direction nor a crossing count measures clearance.

## Compare the top edge

[Narrowing the whole belt](waist-width.md) previously introduced problems at the back. The [new comparison](../desk/belt-front.js) changes just the upper two rows at the front of the belt before applying the torso contour. The change stays constant within 42 degrees of the front and fades smoothly to zero by 72 degrees on the standing ellipse. We keep the [curved lower edge](belt-curve.md), hip and rear panels, chest and other bands unchanged. The front panels connect directly between their new boundaries. Tests check both joins and the unchanged surfaces.

The numbers are digital proportions with height scaled to 640, before contour corrections. We used the earlier lower-edge comparison's 4.5-unit change as a step and stopped at half the original belt height. These are alternatives in a model, with no physical sizing rule.

| Drop in drawing units | Bands cross, 28 / 56 | Panel crosses belt | Panel crosses chest | First segment fails to rise | Last segment fails to rise |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 3 / 2 | 3 | 1 | 21 | 5 |
| 4.5 | 1 / 1 | 2 | 1 | 8 | 3 |
| 9 | 0 / 0 | 1 | 0 | 3 | 2 |
| 13.5 | 0 / 0 | 0 | 0 | 1 | 0 |
| 18 | 0 / 0 | 0 | 0 | 0 | 0 |

Each column counts virtual builds on a right step. The [two ring resolutions](../project/belt-front.json) agreed on totals except where shown. All used five columns and eight intervals on each panel. No fold appeared on the belt or front panels. Both shapes with zero detected crossings went forward.

## What happens elsewhere?

The [next comparison](../project/front-motion.json) checks the belt and both front panels for folds and crossings against one another, the body, all other primary bands and panels, and simplified equipment boxes. Equipment rotates with the rear panel endpoints as in [Turn only](fixed-motion.md). We compare named pairs within each drawing. An additional crossing counts even on a model with an existing problem.

| Sample | Models or drawings | Level top with a conflict, 28 / 56 | Shallower dip | Deeper dip |
| --- | ---: | ---: | ---: | ---: |
| Standing | 5,428 | 89 / 90 | 89 / 90 | 89 / 90 |
| Right knee raised | 5,428 | 3 / 3 | 0 / 0 | 0 / 0 |
| Recorded climbs | 8,606 | 29 / 29 | 29 / 29 | 29 / 29 |

Both dips cleared the same three and added no new pair here. The standing conflicts involved arms or forearms. All 29 recorded drawings had a forearm crossing the belt. Equipment boxes added none. The recordings cover 13 synthetic builds at the same 662 times from two climbs by a single performer. We kept the 60 omissions from the [original schedule](rig-replay.md).

Each variant has its own standing lengths. The maximum percentage change over 560 upper-panel edges and diagonals decreased on 856 right steps and 1,633 replay drawings with either dip. It increased on none of those drawings, yet the worst errors stayed at 165.21% and 78.55% respectively. The [earlier overlap](chest-rim.md) had smaller worst errors. Neither candidate resolves that tradeoff.

## Does this repeat in other poses?

We kept both dips unchanged and [tested three more poses](../project/front-poses.json) on all 5,428 builds. Left knee tucked and right reach are the next two deepest forward bends in the 16-pose library by the forward component of the torso axis. Arms low brings the arms closer to the belt. These poses come from the same performer and builds, so this checks other poses within the model.

| Pose | Level top, drawings with conflicts | Shallower dip | Deeper dip |
| --- | ---: | ---: | ---: |
| Left knee tucked | 2 | 0 | 0 |
| Right reach | 2 | 0 | 0 |
| Arms low | 14 | 14 | 14 |

Both grids agreed on those totals. Neither dip introduced a new named pair, and the 14 remaining conflicts involved arms or forearms. Counts across poses can include the same build more than once. The first two rows and the right step together give seven cleared drawings.

**Decision.** Keep the shallower dip as the smaller change that cleared the observed crossings. Retain the deeper version to check the uncertain downward direction. Leave the main full-body viewer unchanged. This comparison only counts conflicts involving the three surfaces being changed. [Other issues across the size range](current-survey.md) remain outside those counts.

The next question affects every equipment comparison. The [fixed blocks](fixed-motion.md) represent an illustrative volume for the drive and power. Check that volume against existing equipment evidence before interpreting the lack of crossings.

## Repeat

Use the existing [survey](rig-profiles.md) and [motion sources](rig-replay.md), Node and Python with NumPy and ezc3d. Run at the repository root with fresh output paths. Each report checks the relevant previous controls or source digests. Only aggregate counts, score summaries and digests are published.

```text
python -B -m scripts.band_order --output tmp/band-order-repeat.json
python -B -m scripts.belt_front --output tmp/belt-front-repeat.json
python -B -m scripts.front_motion --output tmp/front-motion-repeat.json
python -B -m scripts.front_poses --output tmp/front-poses-repeat.json
node --test scripts/test_belt_front.js
python -B -m unittest scripts.test_belt_front
```
