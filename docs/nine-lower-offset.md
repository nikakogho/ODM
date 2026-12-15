# Does the space change if the pair can sit behind the hips?

**The 1.90 L pair behind the hips cleared the body checks on all 7,910 valid recorded frames across three drawings.** Moving the pair changed the assumed mass centre. The [later harness check](nine-offset-guard.md) rejected this placement. The [return comparison](nine-offset-motion.md) measures the effect of moving the mass.

[Comparison and frame results](../project/nine-lower-offset.json) | [Calculation](../scripts/nine_lower_offset.py) | [Body replay](../scripts/nine_lower_offset.js) | [Original lower field](nine-lower-map.md)

## What changed

The earlier comparison forced the middle of the pair to coincide with the centre used in the motion model. This version keeps the pair mirrored left to right but allows the height and forward position to change. Both volumes stay fixed to the pelvis. Their new midpoint is 13.49 drawing mm higher and 141.61 mm farther back than the original centre. Equal mass on both sides would cancel the lateral offset only. The earlier loaded simulation cannot establish behaviour with this distribution.

Each comparison uses the same 734 poses and the same 48 by 24 by 24 grid on all three drawings. We intersected the available cells on one side with the mirror of the other, then found the largest rectangular block using whole cells. Each pair lies entirely within the earlier field.

| Pair | Total litres | 10 m label estimates within total | 32 m label estimates within total |
| --- | ---: | ---: | ---: |
| Conservative | 2.119 | 3 of 3 | 0 of 3 |
| Surface only | 4.121 | 3 of 3 | 0 of 3 |
| Smaller conservative pair | 1.900 | 3 of 3 | 0 of 3 |

Both full-size pairs exclude recorded crossings with body surfaces, tube ends, primary harness and gear on both mesh resolutions. The conservative comparison also excludes any cell potentially contained in a body part. This may remove some otherwise available space. No whole-cell pair in either comparison reaches even the smallest 32 m catalogue estimate of 7.036 L. Only the less restrictive pair exceeds the 2.563 L ideal volume for 32 m.

The [10 m comparison](nine-stock-scope.md) covers ten earlier motion records. At 1.900 L there is only about 3.52 mL above its largest estimate of 1.89648 L over covered observations, before packaging or any other allowance. The full-duration upper estimate is unknown. Neither 10 m nor 32 m is an established inventory requirement.

## Additional body check

We tested only the smaller pair on the [remaining valid recorded frames](nine-leg-coverage.md). Each box shrank uniformly about its own centre, so it stayed inside its earlier conservative grid block. The check tests surface and tube-end intersections and flags potential whole-box containment. The original 734 samples include two synthetic controls and 732 recorded frames.

Both mesh resolutions completed the other 7,178 recorded frames on all three drawings. Across the 21,534 additional drawing and frame combinations there were no body intersections or cases of possible whole-box containment. This result applies only to the smaller pair.

The additional frames have no harness or equipment replay. Gaps in the recordings, movement between frames, the wall, packaging, support, load transfer and physical fit remain unresolved.

## Repeat with cached pose inputs and a fresh output path

```powershell
$env:PYTHONPATH='tmp/pose-study'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_lower_offset --output tmp/offset-repeat.json
.venv-contact-dev/Scripts/python.exe -B -m unittest scripts.test_nine_lower_offset
```
