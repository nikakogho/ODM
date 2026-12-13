# Does hip width help at the bottom of the waist drawing?

**Keep hip width as an input for the next visual comparison.** At one section of the original drawing, the hip-based rule left a positive gap on both axes for all 5,428 inputs. A uniform increase with the same average added area left 367 inputs with a zero or negative gap. The hip rule also kept the side gap closer to the drawing's 10 mm reference on average.

This is a single slice 44 mm below waist level, just above the inner bevel. The [full surface audit](fit-sweep.md) found 1,314 drawings with a lining contact. The analytical slice found 1,267 before changes. It omits other heights and the actual triangular surfaces. **This comparison leaves the full drawing unresolved.**

## The original contour

| Rule at this slice | Nonpositive gap | Smallest side gap | Largest side gap | Mean absolute deviation | 95th percentile | Worst deviation |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Straight | 1,267 | −19.04 | 25.84 | 6.74 | 15.84 | 29.04 |
| Fixed increase | 367 | −14.04 | 30.84 | 4.33 | 11.28 | 24.04 |
| Hip-based increase | 0 | 4.69 | 25.84 | 1.44 | 3.30 | 15.84 |

Distances are millimetres. Deviation measures the absolute difference between the side gap and 10 mm. The hip rule improved that measure relative to the fixed increase in 4,691 cases and worsened it in 737. The smallest front-to-back radial gap was 2.66 mm for each rule.

## What if the assumed body contour changes?

Each cell counts inputs with a zero or negative gap on either axis. The original drawing uses a width factor of 0.44 and 3.872% added depth. The [saved results](../work/fit-profile-v1/summary.json) keep all nine combinations and every paired comparison. The two smaller depth increases produced identical counts.

| Width factor | Depth increase | Straight | Fixed increase | Hip-based increase |
| ---: | ---: | ---: | ---: | ---: |
| 0.25 | 2% or 3.872% | 139 | 1 | 0 |
| 0.44 | 2% or 3.872% | 1,267 | 367 | 0 |
| 0.65 | 2% or 3.872% | 2,353 | 1,197 | 367 |
| 0.25 | 8% | 1,712 | 1,577 | 1,576 |
| 0.44 | 8% | 2,759 | 1,932 | 1,576 |
| 0.65 | 8% | 3,719 | 2,693 | 1,932 |

The hip rule produced fewer side contacts and lower mean, 95th percentile and worst absolute deviations than the fixed increase at each width factor. It introduced no new nonpositive gaps compared with either alternative. At the largest width factor its worst side gap was still −9.17 mm. At 8% added depth all three rules missed the depth check in 1,576 cases. Changing width alone cannot fix those cases.

## Calculation

The [protocol](../work/fit-profile-v1/protocol.json) uses the [same survey](fit-forms.md) and measured waist width *W*, depth *D* and hip breadth *H*. We interpolated the synthetic width between waist and hip using factor α. The assumed depth increases by fraction β. The original guide rings give α = 0.44 and β = 0.03872 at this height.

For centred, aligned ellipses the side gap equals `10 + δ − α(H − W)/2`. The depth gap equals `10 − βD/2`. A zero or negative value on either axis means the body ellipse fails strict containment in the opening. This includes tangency and cases where the opening lies entirely within the body ellipse. These axis differences do not measure the shortest distance between surfaces.

The straight rule uses δ = 0. The fixed rule adds 5 mm to each side. The hip rule uses `δ = k × max(0, H − W)`. The added ellipse area is `π × (D/2 + 10) × δ`. We chose *k* once on the full sample to match the fixed rule's average added area of 1,989.91 mm². The resulting *k* was approximately 0.179743. The hip rule's mean increase was 5.30 mm per side and its maximum was 23.73 mm. Matching mean area allows large individual differences.

The same hip measurement helps define both the synthetic body and the changed opening. This built-in relationship limits what the comparison establishes. The assumed contours, reference gap and average area describe the graphic only. There was no independent validation or physical fit assessment.

The [script](../scripts/fit_profile.py) uses rational arithmetic for the gap comparisons. The [tests](../scripts/test_fit_profile.py) run offline. The second command recomputes the aggregates in memory from the pinned survey and needs a fresh output path.

```powershell
python -B -m unittest scripts.test_fit_profile
python -B -m scripts.fit_profile --output tmp/fit-profile-check.json
```
