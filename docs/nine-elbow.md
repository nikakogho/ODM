# Moving the elbow leaves most of the hand conflicts

**With the hand held still, a different elbow position cleared 71 of 261 blocked configurations on the original layout and none of 209 on the near-wall layout.** Every remaining conflict involved the hand or thumb. The next comparison should check the direction of the hand against the recordings before changing the frame again.

[Dashboard](http://127.0.0.1:8765/#overview) | [Earlier comparison](nine-branch.md) | [Pose results](../project/nine-elbow.json) | [Forearm bounds](../project/nine-wrist.json)

## Which targets could the drawing reach?

The [replay](../scripts/nine_elbow_inputs.py) reproduced the earlier wall-clear positions and the conflict counts for both layouts, including the alternate waist estimate. The [arm comparison](../scripts/nine_elbow.js) kept both shoulders, wrist points and limb lengths fixed. It rotated the elbow around the shoulder-to-wrist axis in both directions at one-degree intervals up to 180 degrees.

| Layout | Climb | Initially blocked | Cleared with hand fixed | Cleared with hand turning |
| --- | --- | ---: | ---: | ---: |
| Original | First | 237 | 71 | 207 |
| Original | Second | 24 | 0 | 24 |
| Near wall | First | 57 | 0 | 57 |
| Near wall | Second | 152 | 0 | 152 |

Each column starts from the same blocked poses. In the fixed test, the hand and thumb stay in their original positions and orientations. Any intersection with those parts must remain. In the turning test, the entire arm turns together. The wrist point stays put but the hand can leave the original grip. That matters especially near the wall, where every recorded conflict in this comparison involved only the hand or thumb. The turning test found a clear pose within 15 degrees for 183 of those 209 cases. That angle is descriptive only.

Each alternative had to clear the wall, both support endpoint conventions, the remaining frame segments and the modelled lines. The support centrelines have zero thickness. We checked the final pair of arms together against those objects. We did not check self-contact, joint limits, hand contact with a hold, or a continuous path from the recorded pose.

## When no elbow angle can help

On the original layout, 30 positions still failed the one-degree search with the hand turning. All involved the left arm of the short model in one part of the first climb with a single waist estimate. We could show a stronger result for **28 configurations across 13 recorded frames**. Both drawings of the upper link pass through the forearm for every elbow angle, even if the hand turns independently.

The [geometry check](../scripts/nine_wrist.js) finds points along the link. For a point to demonstrate an obstruction, it has to remain inside a cylinder inscribed in the forearm next to the wrist throughout the entire rotation. We checked the actual triangles around the wrist at 32, 64 and 128 vertices per ring.

For an offset from the wrist to a point on the link, let z be its component along the wrist-to-shoulder axis and p its perpendicular distance from that axis. The forearm makes a fixed angle with the axis. With c and s the cosine and sine of that angle, the axial position along the forearm ranges from cz - sp to cz + sp. Both ends must be inside the cylinder length. The perpendicular distance is largest at the smaller positive axial position. It must stay below the cylinder radius. A [second calculation](../scripts/nine_wrist.py) checks the angle from limb lengths and independently reconstructs the tested link points.

The search sampled points along the link. Only the angle bound is continuous. The weakest positive margin in this check was about 0.08 mm. That is a numerical result for the drawing. Moving the shoulder or changing the wrist estimate could change the answer. Two configurations remain unresolved, frame 2562 at 90 kg and frame 2564 at 120 kg.

## Limits and next decision

The comparison pools three synthetic body shapes crossed with 60, 90 and 120 kg at one quarter vertical support. It includes 21,456 and 30,164 eligible positions from two climbs by one performer. Repeated model configurations are not separate people. The alternate waist estimate stays separate to avoid double counting. The [earlier wrist study](hand-replay.md) showed how much the marker choice can change the drawing.

The [original pose calculation](../scripts/frame_trials.py) uses one end of the wrist bar. The [hand replay](../scripts/hand_replay.py) also provides a midpoint estimate and a direction from the midpoint to the hand marker. Compare the four combinations on both climbs, including newly blocked positions and missing markers. Keep the near-wall layout as a comparison. Neither layout establishes fit, loaded movement or human safety. The [return sensitivity](nine-bias.md) also remains unresolved.

## Reproduce

Use the same local recordings and environment as the [previous replay](nine-branch.md). Choose a fresh local folder for intermediate poses and keep it private.

```powershell
$env:PYTHONPATH="tmp/pose-study"
python -B -m scripts.nine_elbow_inputs --folder tmp/elbows-repeat
python -B -m scripts.nine_elbow --folder tmp/elbows-repeat --output tmp/elbow-repeat.json
python -B -m scripts.nine_wrist --folder tmp/elbows-repeat --output tmp/wrist-repeat.json
python -B -m unittest scripts.test_nine_elbow
```

The wrist check reads the tracked elbow results. Compare the elbow repeat with that file before interpreting the wrist repeat.
