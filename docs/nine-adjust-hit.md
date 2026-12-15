# Why is the left hand highlighted?

**The left hand crosses the upper corner of the left blue box.** In the [viewer](http://127.0.0.1:8765/#turn-view), rotate to about −70 degrees to see the two meet. The orange-red colour identifies the entire hand. The overlap itself is very small. The [exported scene](../project/nine-adjust-hit.json) keeps the recorded geometry at its original scale.

The [first shared hand crossing](../project/nine-band-replay.json) appeared in clip 01_04 at frame 3817, counting from zero. It affected the middle and tall drawings at both mesh resolutions. This scene uses the tall drawing, which had the larger intersection.

| Drawing | Display mesh | Finer mesh |
| --- | ---: | ---: |
| Middle | 0.017 mm | 0.017 mm |
| Tall | 0.368 mm | 0.463 mm |

These values estimate how far each face of the box can move inward together before the intersection disappears. They describe the drawing only. They cannot predict contact force, a required clearance or how a person would move.

The [four earlier poses](nine-adjust-view.md) showed the same box position without this crossing. A single additional frame is enough to rule out uninterrupted clearance for that position across the full recording. The stopped replay cannot tell us how often crossings occur.

## Reproduce

The [exporter](../scripts/nine_adjust_hit.py) checks the frame against the archived motion digest, repeats the two geometric tests and verifies the standing overlay. The [offline tests](../scripts/test_nine_adjust_hit.py) recover scale from the nine equipment boxes and clip the exported triangles against both blue boxes. Only the left hand intersects. Checking individual vertices would miss this crossing.

The first command uses the published scene. Regenerating it also requires Node, the motion study Python environment with ezc3d, the original recordings and a fresh output path.

```shell
python -B -m unittest scripts.test_nine_adjust_hit
python -B -m scripts.nine_adjust_hit --output tmp/adjust-hit-repeat.json
```
