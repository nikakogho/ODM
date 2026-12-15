# How much sway remains if the joint provides less damping?

**At half the assumed joint damping the sway peaks still shrink. With no joint damping the last three seconds show slightly larger peaks than the first three.** The line and wall still remove some energy. The strong decay in the original comparison depends on an unmeasured joint property.

[Results](../project/nine-decay-sensitivity.json) · [Single-worker comparison](../scripts/nine_decay_sensitivity.py) · [Independent checks](../scripts/test_nine_decay_sensitivity.py) · [Original hold](nine-hold-decay.md)

| Drawing and wearer | Joint damping | Peak at 0–3 s, mm | Peak at 9–12 s, mm | Energy left at 12 s |
| --- | --- | ---: | ---: | ---: |
| Short 60 kg | Original | 5.01 | 4.12 | 61.1% |
| Short 60 kg | Half | 4.99 | 4.45 | 73.7% |
| Short 60 kg | Zero | 5.04 | 5.04 | 98.7% |
| Tall 120 kg | Original | 4.73 | 2.80 | 27.0% |
| Tall 120 kg | Half | 4.65 | 3.27 | 40.7% |
| Tall 120 kg | Zero | 4.67 | 4.71 | 96.7% |

At zero joint damping, the short model's peak changes from 5.038 to 5.041 mm. Its maximum in the second window reaches 5.059 mm. The tall model reaches 4.802 mm in that same window. The remaining line and wall losses depend on motion, so removing the original joint loss from the original energy budget would give the wrong result.

## Contact and numerical checks

All 36 releases reached 12 seconds with both lines taut and all four wall contacts loaded. From original to zero damping, the weakest wall reaction falls from 27.50 to 27.38 N on the short drawing and from 39.12 to 38.87 N on the tall drawing. The smallest line pulls fall from 435.66 to 435.51 N and from 733.66 to 733.54 N respectively. These are extrema over the three balance cases and both time steps, including intermediate integration stages.

At zero joint damping the wall alone removes 1.01% of the initial disturbance energy on the short model and 2.95% on the tall one, up from 0.02% and 0.05%. The lines remove another 0.26% and 0.32%. The largest energy accounting error is below three billionths of the disturbance. The retained energy fractions at the two steps differ by less than one billionth.

## What changed

Each case starts at the same suspended equilibrium as its original control, with a sideways speed of 10 mm/s in the same direction. The 12-second release keeps the two paid lengths and anchors fixed. We vary only the three joint damping coefficients, measured in N m s/rad in the lower body's axes. The original values are 60, 60 and 90. The half case uses 30, 30 and 45. The zero case removes this damping while retaining the elastic joint, wall and line laws. The soft-limit law stays unchanged. Air drag is zero throughout.

For each damping level we use both the short 60 kg and tall 120 kg drawings, the centred, nominal and reflected controls, and the 0.25 and 0.50 ms time steps. The nominal run has to reproduce the original archive, including all saved trace points. The comparison retains the original 881-cell mass distribution and the earlier diagonal upper inertia assumption.

## Limits

The energy left after release includes motion and elastic and gravitational energy relative to equilibrium. The peak displacement measures the midpoint between the two line attachments. Energy can move between modes, so a lower total does not guarantee a smaller peak in every time window.

These are three numerical assumptions about one disturbance. The damping of a wearer and harness is unmeasured. This comparison supplies no evidence about descent, floor contact, other disturbances or human use.

Use the contact environment with one worker and a fresh output path.

```powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
$env:NUMBA_NUM_THREADS='1'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_decay_sensitivity --output tmp/decay-sensitivity-repeat.json
.venv-contact-dev/Scripts/python.exe -B -m unittest scripts.test_nine_decay_sensitivity
```
