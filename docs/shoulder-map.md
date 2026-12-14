# The front of the shoulder strips

**Keep the middle shift for the next virtual comparison.** It removed 365 of 443 shoulder crossings in the original drawings. The largest shift helped more with wider arms, but left less room around the neck and did no better at the original arm width.

[Compare the later two-row alternative](http://127.0.0.1:8765/#shoulders). The dashboard now compares this study’s middle shift with a [shorter curve](shoulder-front.md). For an example that depends on the wrist estimate, choose Bent elbow and toggle the wrist midpoint. The full-body viewer keeps its earlier reference.

## Where the surfaces met

The [map](../project/shoulder-map.json) uses the full-width [direct rim](waist-rims.md), the same 13 builds and the same [662 recorded poses](rig-replay.md). Each strip has ten spans from front to back. All detected strip-to-body crossings were in the front five spans across the three arm widths and two wrist estimates. With original arms and wrists, the left strip crossed the body in 319 drawings, the right in 124. There were no two-sided cases with those settings. The third span alone was involved in 310 left and 114 right crossings.

We kept each strip's width at every row, both chest endpoints and all rows from the crown back. The [model](../desk/shoulder-shape.js) moves four front rows inward with relative weights 0.65, 1, 0.8 and 0.25. The three maximum shifts are 8%, 16% and 24% of the model's shoulder half-breadth beyond the earlier curve. They are sensitivity choices. We checked standing, then 16 grouped poses per build, before replaying the recordings.

## Drawings with either shoulder crossing the body

| Wrist estimate and arm width | Previous | Small shift | Middle shift | Large shift |
|---|---:|---:|---:|---:|
| Original, 85% | 115 | 91 | 78 | 78 |
| Original, 100% | 443 | 96 | 78 | 78 |
| Original, 115% | 1,422 | 262 | 94 | 79 |
| Midpoint, 85% | 24 | 0 | 0 | 0 |
| Midpoint, 100% | 352 | 5 | 0 | 0 |
| Midpoint, 115% | 1,331 | 171 | 16 | 1 |

The [paired runs](../project/shoulder-shape.json) vary both arm and forearm radii about their own axes. The midpoint changes the forearm direction using both wrist markers. It does not locate the thumb. The middle shift leaves 78 left-hand crossings with the original wrist and width, including 31 that also involve the thumb. Earlier [hand evidence](hand-coverage.md) concerns a short sequence from the same performer. A different estimate can remove the crossings without resolving the real hand position.

Doubling body ring resolution raised the original count from 443 to 450, leaving 78 with the middle shift. With wider arms the [finer comparison](../project/shoulder-fine.json) left 94 with the middle shift and 81 with the large one. None of the three changes added a strip-to-body pair in a drawing at either resolution. We found no folds, crossings between strips or intersections with the chest band or equipment blocks. The [separate panel check](../project/shoulder-space.json) detected no strip-to-panel intersections.

The head, neck and strips share the torso frame. At 56 points around the body rings, the smallest standing strip-to-neck distance across builds fell from 4.41 to 4.15 drawing units with the middle shift and 3.78 with the largest. The corresponding head distances were 12.09, 11.31 and 10.77. We compare both vertex-to-face directions and interior edge pairs. The drawing uses 640 units for stature. Head motion relative to the torso is missing.

## The whole drawing

The [full-body replay](../project/shoulder-joint.json) uses the original arm width and wrist estimate. The middle shift reduced flagged drawings from 588 to 223 at 28 points and from 596 to 224 at 56 points. It introduced no newly flagged drawings, equipment overlaps or panel-to-belt crossings. In the first clip the count fell from 151 to 78. In the second it fell from 437 to 145. Both grouped comparisons still flagged 13 of 208 drawings at the original resolution. Using just the grouped poses would have missed the improvement.

The waist band still crosses the body in 105 drawings at the original resolution. Next check whether local changes around the raised thigh can leave the hip panel connections undisturbed.

These are sampled, zero-thickness meshes. The two clips show one performer. The drawings cannot establish physical fit, pressure, mobility, strength or coverage of the intended wearer range.

## Repeat

The offline tests rerun the grouped map and alternatives. The recording commands require the local inputs described in the replay study. Use fresh destinations. Each comparison checks the published control it uses. Only aggregate results are published.

```text
node --test scripts/test_shoulder_map.js
python -B -m scripts.shoulder_map --output tmp/map-repeat.json
python -B -m scripts.shoulder_shape --output tmp/shape-repeat.json
python -B -m scripts.shoulder_fine --output tmp/fine-repeat.json
python -B -m scripts.shoulder_space --output tmp/space-repeat.json
python -B -m scripts.shoulder_joint --output tmp/joint-repeat.json
```
