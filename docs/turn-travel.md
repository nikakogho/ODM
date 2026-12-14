# Can one movement match both sides in a turn?

**[Updated geometry results](endpoint-review.md)**. This earlier analysis drew the lines to the fixture centres. The revised estimates use the force model's endpoints.

**Keep the two distances separate in the model.** One common movement missed the geometry of all 16 matched turn windows. Even fitting a fresh ratio and starting offset to each window left a median peak error of **22.3 mm per side**. That is a geometric discrepancy. We have no physical tolerance or evidence that two motors are necessary.

[Dashboard](http://127.0.0.1:8765/#overview) · [Results](../project/turn-travel.json) · [Calculation](../scripts/turn_travel.py) · [Earlier cost and straight climb](drive-prices.md)

## What changed

In the older straight climb the recorded left and right travel differed by less than 0.001 mm. The new comparison uses different data. We replayed the waist movement of a single climber against two fixed virtual points. We calculated changes in straight-line distance, without line stretch, slack, force, control or powered motion. Neither the person nor the equipment in the simulation was present in the recordings.

For each one-second window, find the largest absolute distance error on either side at any sampled instant. Then compare these peak errors across the same 16 windows. The first row assumes both initial distances are correct. The others deliberately grant the model advance knowledge of the entire window.

| Shared motion assumption | Smallest peak | Median peak | Largest peak |
|---|---:|---:|---:|
| Both sides change equally | 5.4 mm | 43.1 mm | 77.4 mm |
| Also allow a separate starting difference | 5.1 mm | 26.6 mm | 52.0 mm |
| Fit both a nonnegative fixed ratio and a starting difference | 4.8 mm | 22.3 mm | 42.1 mm |

The median of the largest common movements was 78.3 mm. That statistic and the errors can come from different instants. We cannot infer how much a real mechanism would move, the load on a person or the weight saved.

## Which movements did we keep?

We reused the [CMU clips](body-lateral.md) and [original posture labels](rig-replay.md). The CMU Graphics Lab Motion Capture Database was created with funding from NSF EIA-0196217. Turn labels identify extremes of the shoulder direction relative to the waist among low-wrist poses. They do not indicate a measured heading change of the whole body.

Each scheduled turn frame has 60 frames before it and 60 after it at 120 Hz. Of 49 windows, 12 lacked continuous waist observations. For each of the other 37 we checked both moving endpoints against the virtual wall. In the reference geometry 19 windows had at least one endpoint at or beyond the wall. Across all ten comparisons the union was 21. We retain their separate results in the data and use the same remaining 16 for the table. This exclusion concerns the two points alone. Other body and equipment surfaces could still cross the wall.

| Recording | Label | Scheduled | Continuous waist data | Kept for comparison |
|---|---|---:|---:|---:|
| 01_02 | Left | 13 | 9 | 2 |
| 01_02 | Right | 9 | 6 | 4 |
| 01_04 | Left | 12 | 11 | 1 |
| 01_04 | Right | 15 | 11 | 9 |

The matched windows are biased towards right turns. They span only 846 distinct frames in six stretches. Taking the earliest available window and skipping all overlaps retained six windows. Their median peaks were 42.3 mm with equal travel and 21.6 mm with a fitted ratio and offset. A separate sensitivity check averaged each marker over seven frames, truncated at each window edge, keeping all 16 matched windows. The same medians became 40.1 and 20.4 mm. These are descriptive checks from one person.

## Matching coordinate frames

We verified the [archived starts](span-replay.md) against their input, initialization, frame and trajectory hashes. We used the first logged eyes and actual fixed anchors. The central example starts from the 90 kg model with the older 66.743 kg equipment assumption. The reference points were also checked against the recorded lower-body transform. This imports geometry only.

The waist basis follows [the pose study](../scripts/rig_poses.py). Right runs between back markers. The right front marker supplies forward after removing its sideways component. The origin is the back midpoint plus half the remaining forward vector. The initial horizontal right direction and lab vertical fix a level reference. We checked the vertical order of left shoulder, waist and ankle at each retained centre. Movement is relative to the start of each window, with the waist origin assigned to the starting eye midpoint. We use millimetres throughout.

With the waist basis B and initial level basis H, the imposed relative rotation is `Hᵀ B(t) B(0)ᵀ H`. This is a proper rotation even though the marker basis uses right, up and forward in that order. We check the identity at the first sample, the unchanged initial eyes, and the reflected movement with exchanged sides. Reflection preserves common travel and reverses the signed difference. The pose schedule is matched to original frame indices before excluding windows. No continuous alignment between the two recordings or the older simulation is assumed.

## What drives the difference?

With waist rotation alone the median peak equal-travel error was 38.7 mm. With translation alone it was 10.3 mm. Those errors are not additive. Changing the virtual spacing by ±25% yielded 35.5 and 50.2 mm. A lower-body pivot gave 40.9 mm. Two alternative initial headings at ±15° gave 35.6 and 50.7 mm. Replacing the starting geometry with the 60 and 120 kg examples gave 43.2 and 42.3 mm. These are alternative registrations of the same performer. They do not demonstrate fit across body shapes or masses.

## Error calculation

Let L and R be changes in distance from the first frame, positive for shortening. The average is the best shared travel at each time. Its maximum error is half the largest absolute difference. With a free starting offset the optimum is one quarter of the range of L minus R.

A line of possible paired travels with fixed nonnegative ratio has a normal of the form (−w, 1−w), with w between zero and one. Its absolute components sum to one. For a given w, the best worst-case per-side error is half the range of (1−w)R − wL. The range is convex in w. The script bounds the remaining search uncertainty, includes both limiting cases and checks synthetic examples against a separate linear program. These are numerical comparisons of distance histories.

The [force comparison](central-pull.md) found that a single force misses a turning effect even when it matches the combined pull. A shared drive remains an open question.

## Reproduce

Use the verified [motion clips](rig-replay.md), [straight traces](span-replay.md), NumPy, SciPy and ezc3d. Tests can run from the published aggregates and synthetic examples alone. Use a fresh output path.

```sh
python -B -m scripts.turn_travel --output tmp/new-turn-travel.json
python -B -m unittest scripts.test_turn_travel desk.test_server
```
