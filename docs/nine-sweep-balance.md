# Can standing balance rule out any part of the torso map?

**No. Every point in the mapped field clears this static calculation.** This holds over the full 60–120 kg wearer interval on each of the three drawings, with either equipment estimate and all nine frame references. The map includes occupied space. The [movement and overlap comparison](../project/nine-sweep-map.json) still determines which regions to discard.

[Bounds and corner checks](../project/nine-sweep-balance.json) | [Calculation](../scripts/nine_sweep_balance.py) | [Independent checks](../scripts/test_nine_sweep_balance.py)

## What the bounds cover

We kept the [chest comparison](nine-raised-balance.md) mass split. The torso carries the same 3.6573 kg reserve and 0.4427 kg remains at the lower centre. Other gear, the standing adjustment and the nine transferred frame moments are unchanged. The model uses only the reserve's centre of mass in the vertical and fore-aft plane. Any distribution of this same mass within the field has its centre inside the rectangle. A different reserve mass needs a new check.

The first two columns of numbers give the virtual map limits in millimetres relative to the drawing's spine origin, rounded to the nearest tenth. The last two are conservative lower bounds on the support margins throughout each field, rounded down. They are not measured clearances or estimates of the exact minima.

| Drawing | Height | Forward depth | Heel bound | Front bound |
| --- | ---: | ---: | ---: | ---: |
| Short | 24.2–347.8 | 152.4–368.2 | 2.01 mm | 22.50 mm |
| Middle | 66.2–389.8 | 153.5–369.3 | 3.12 mm | 36.68 mm |
| Tall | 83.2–406.8 | 159.1–374.9 | 3.87 mm | 49.65 mm |

In common map coordinates the whole field passes. If the three rectangles are instead compared in absolute drawing coordinates, their intersection includes heights 83.2–347.8 mm and forward depths 159.2–368.2 mm, rounded inward. These limits describe the mapped area only. The calculation does not select a physical location.

## Why the interior is covered

We reproduced the [side control](nine-reserve-moment.md) with the reserve on the lower segment and the chest control with it on the upper segment, 162 comparisons each. The new calculation checks four spatial corners at both wearer mass endpoints for each of 54 drawing, frame and gear combinations. All 432 checks passed.

1. Let `K` be pitch stiffness divided by gravity, `a0` the lower angle, and `Y, Z` the upper first moments. At pitch `a`, the residual is `R(a) = Y sin(a) + Z cos(a) − K(a − a0)`. The norm of the moments is convex in position and mass. The corner checks keep it below `K`. This makes the residual strictly decreasing. At each pitch limit the residual is affine in position and mass, so the endpoint brackets persist throughout.
2. Let `B` be the signed lower moment after transfer, `T` the combined mass and `h` the heel reach in metres with the earlier numerical guard. At heel contact the boundary angle is `A = a0 − (B + T h)/K`. It is independent of reserve position. At fixed mass, `R(A)` is affine in height and depth. At any fixed position the [heel concavity argument](nine-donning.md) applies because the reserve transfer adds constants to the moments. We rechecked its slope, norm, angle and stiffness limits. The smallest corner residual therefore bounds the whole region from below.
3. The absolute pitch derivative of the residual is less than `2K`. A positive minimum boundary residual `r` puts the equilibrium at least `r/(2K)` radians above the heel boundary. The heel margin in millimetres is consequently at least `500 r / (120 + gear kg)`.
4. At equilibrium the upper moment is at most `K` times the pitch limit. Subtracting that and `B` from total mass times front reach gives a conservative front surplus. Its ratio to total mass is a ratio of affine functions with positive denominator, so its minimum occurs at an endpoint.

The argument covers zero line pull and fore-aft support alone. It gives no sideways balance, loaded motion, packing or physical fit result.

## Recheck

From the repository root with the contact environment available, use a fresh output filename.

```powershell
$env:PYTHONPATH = 'tmp/pose-study'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_sweep_balance --output tmp/sweep-balance-repeat.json
.venv-contact-dev/Scripts/python.exe -B -m unittest scripts.test_nine_sweep_balance
```
