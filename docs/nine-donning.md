# How far does one standing choice carry across wearer weights?

**Keep the simpler 10 mm setting for further comparisons.** The optional second position recovered one drawing in the first group and none in the second. Even with advance knowledge of every pose and every modeled weight, choosing between these two positions could do no better. The assumed heel position changed the outcome for more drawings than the optional adjustment did.

[Results](../project/nine-donning.json) | [Starting comparison](nine-row-choice.md) | [Limits of the foot drawing](nine-heel-evidence.md)

## What stayed fixed

We repeated the two groups of 64 survey drawings, keeping each drawing's dimensions fixed while varying wearer mass independently. The revised layout keeps the lower equipment row at the same depth for that drawing. The standing choice shifts the upper two rows inward by 20 mm when both standing meshes clear that position and by 10 mm otherwise. The reserve rule also requires a 25 mm standing probe to clear before choosing 20 mm. The computation uses idealized geometry. It gives no tested way to recognize the correct adjustment while putting on a harness.

All three checks must pass on the **same drawing at the same setting**. Equipment and harness clearance must hold on both meshes for all 27 sampled poses. Standing balance with zero line pull must hold on all nine synthetic frame variants over the continuous 60 to 120 kg wearer interval. The two equipment cases are separate points. Their intersection requires that the same setting works with either estimate.

| Setting rule | 30.51 kg gear | 31.56 kg gear | Both estimates | Both, first group | Both, next group |
| --- | ---: | ---: | ---: | ---: | ---: |
| Fixed 10 mm | 111 | 104 | 104 | 50 | 54 |
| Fixed 20 mm | 23 | 22 | 22 | 12 | 10 |
| Standing choice | 112 | 105 | 105 | 51 | 54 |
| Reserve choice | 112 | 105 | 105 | 51 | 54 |
| Best possible choice of the two positions | 112 | 105 | 105 | 51 | 54 |

With the standing choice, 16 drawings had harness conflicts. Seven more lost standing balance somewhere in the wearer interval with the heavier equipment. The reserve rule changed some settings but kept exactly the same passing drawings. The last row takes the union of the two fixed-position pass sets after intersecting the required checks on each drawing. No other rule restricted to these positions can beat that count on this sample.

There is a benefit in the middle of the weight range. With both equipment estimates, the first 0.1 kg grid point from which all 112 geometrically clear drawings pass through 120 kg is **69.7 kg** with the standing choice and **75.5 kg** with the 10 mm position. The goal includes 60 kg. Neither threshold closes that gap. No extra mass or cost for adjustment parts has been included.

## Sensitivity to the drawn heel

The synthetic rear contact edge is uncertain. We repeated the [earlier edge comparison](../scripts/nine_depth_edge.py) with a shift of 2.34375 mm in either direction, holding all other inputs fixed. With the standing choice and both equipment estimates, shifting the edge forward reduced the full-interval count from 105 to 99. Shifting it backward raised it to 110. This is a difference between two drawings. There is no established measurement error distribution.

## Why the intermediate weights count

The [standing model](../scripts/nine_depth_stance.py) calculates a signed heel margin. That margin can decrease near 120 kg. A straight line between its endpoint values would be misleading. Instead the [interval calculation](../scripts/nine_donning.py) checks the **sign** of the margin throughout a mass interval using the model's pitch equation.

For a single frozen drawing, frame, setting and equipment estimate, write `m` for wearer mass, `G` for equipment mass, `K` for pitch stiffness divided by gravity, and `a0` for the lower segment angle. The upper moment is `U(a) = y sin(a) + z cos(a)`. The vertical first moment `y` is affine in wearer mass with slope `b`. The depth moment `z` is fixed. The actual upper angle solves `U(a) - K(a - a0) = 0`.

1. At both endpoint masses we check that the norm of `(y,z)` is below `K` and that the residual brackets zero within the model's pitch limits. Convexity of the norm and the affine residual at either fixed limit preserve those checks throughout. The residual strictly decreases with pitch. Its value at zero is negative and the lower moment stays negative. The required support therefore lies behind the reference, clear of the front edge.
2. Let `H` be the lower moment plus `(m + G)` times the drawn rear reach in metres, subtracting a numerical guard of 0.00000001 mm from that reach. Define `A = a0 - H/K`. The heel clears exactly when the root exceeds `A`, equivalently when `R(m) = U(A) + H` is positive.
3. The boundary `A` is affine, with slope `-s`. Hence `R''(m) = -2 b s cos(A) - U(A) s^2`. Each comparison checks `b >= 0.12`, `0 < s < 0.005`, `|A| <= 0.5` and `K <= 31`. As `|U(A)| < K`, the curvature is negative because `2 * 0.12 * cos(0.5) > 31 * 0.005`. A positive value at both ends guarantees a positive value between them.

Where 120 kg passes, bisection on a 0.1 kg grid finds the first passing grid point through 120 kg. Each drawing uses the worst threshold of all nine frames for the chosen setting. A failed 120 kg check leaves no interval ending there. This conclusion applies to the static equations alone. It says nothing about continuous motion, wearing comfort, load-bearing performance or a real person's weight limit.

## Reproduce

Use the survey files and the contact environment from the [standing comparison](nine-row-choice.md). This reruns both meshes, checks each group's original endpoint and paired results, and exports only aggregates. The tests use synthetic cases and saved summaries.

```powershell
$env:PYTHONPATH='tmp/pose-study'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_donning --output tmp/donning-repeat.json
python -B -m unittest scripts.test_nine_donning
```
