# Does adjusting the height solve the overlap?

**The left hand cuts into the left box on two drawings.** Both mesh resolutions reproduce the crossing in clip 01_04 at frame 3817, counting from zero. This rules out the exact [1.501 L pair and three heights](../project/nine-band-adjust.json) tested here. It leaves other placements open.

The values below show how far every face of the box could move inward together while still cutting the surface. This measures the crossing in the drawing. It cannot establish the local pressure, a real gap or the precision of the body model.

| Drawing | Mesh 28 | Mesh 56 |
| --- | ---: | ---: |
| Short | No crossing observed | No crossing observed |
| Middle | 0.017329 mm | 0.017329 mm |
| Tall | 0.367703 mm | 0.463274 mm |

The [replay](../project/nine-band-replay.json) kept the box size and positions from the first screen. It checked 6,766 of the 7,171 remaining recorded frames on each drawing. The first shared crossing stopped all three workers. The last 405 frames are unchecked. The 741 original grid poses, including two synthetic poses, did not get the separate whole-box replay. No search for different heights followed.

## What was checked

The [worker](../scripts/nine_band_replay.js) checks each box against 18 body surfaces including tube ends and 12 primary harness surfaces at both resolutions. It skips triangle clipping when the coordinate bounds are separate. Possible body containment is tracked separately. The nine equipment volumes use a separating-axis test. The original 1.90 L pair still produces the [known thigh-band crossing](nine-band-view.md) at frame 1318 of 01_02 on the tall drawing.

The [controller](../scripts/nine_band_replay.py) runs one worker per drawing in blocks of 512 frames. A stop inside a block triggers a repeat of the prefix ending at that event. The archived counts describe this common prefix. Contact between frames, actual packing, loaded motion and adjustment when putting the rig on remain untested.

The [tests](../scripts/test_nine_band_replay.py) run offline. Regeneration needs the original recordings, the motion study Python environment with ezc3d, Node and fresh output paths.

```shell
python -B -m unittest scripts.test_nine_band_replay
python -B -m scripts.nine_band_replay --folder tmp/band-replay-repeat --generate --output tmp/band-replay-repeat.json
```
