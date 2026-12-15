# Does the wider frame start in balance?

**Yes in the undisturbed simulation.** The two virtual layouts both stayed in balance for four seconds across all nine cases. That gives the moving model a reproducible starting point. It says nothing about recovering from a push or getting past the [blocked reaches](nine-branch.md).

[Dashboard](http://127.0.0.1:8765/#overview) | [Hold results](../project/nine-hold.json) | [Simulation](../scripts/nine_hold.py)

## What was checked

We used the original and closest-to-wall upper connections on the 1.44 m wide drawing. Each was paired with short, middle and tall profiles at 60, 90 and 120 kg. Each case assumes another 30 kg of carried equipment. Moving the estimated frame mass to the lower segment changes its centre of mass. The line origins, wall contacts and joint were all expressed relative to that new centre. The model uses the earlier fixed radii of gyration. It does not determine actual inertia, stiffness or strength from a frame design.

For every case we solved the static position with the lines carrying all the weight and no force at the feet. We ported the pose to the two moving segments and recomputed line lengths. We compared the four simulated contact forces to half of each static row load on each side. We then ran the existing contact and motion model from rest without a ground or brace reaction.

| Check across 22 runs | Largest observed magnitude |
| --- | ---: |
| Initial wall-normal force imbalance | below 0.0000001 N |
| Initial pitch moment imbalance | below 0.0000001 Nm |
| Change in either segment's centre position | below 0.000001 mm |
| Change from expected point force | below 0.0000001 N |

All 18 combinations used a 1 ms step. We repeated both layouts for the tall 60 kg and short 120 kg cases at 0.5 ms. These contrast body proportions with weight and do not bound all cases. None of the 520,022 contact evaluations lost a contact or failed the earlier load-sharing check. Each step contributes several evaluations. The smallest point force was 23.85 N on the short 60 kg model. The tiny differences show numerical consistency between calculations that share assumptions. Real-world accuracy is unknown.

The [ascent comparison](nine-rise.md) uses the previous half-metre ascent request on those two contrasting cases. Both layouts still have arm conflicts. Neither model tests putting the rig on or adjusting it.

## Reproduce

Use the previous study dependencies and a fresh output path.

```powershell
$env:PYTHONPATH="tmp/pose-study"
python -B -m scripts.nine_hold --output tmp/hold-repeat.json
python -B -m unittest scripts.test_nine_hold
```
