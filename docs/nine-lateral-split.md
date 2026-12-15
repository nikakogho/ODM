# Can the centered hold balance an off-center pack?

**The centered model cannot balance the drawing's estimated side bias at a fixed pose.** At the end of the climb, neither foot touches the floor. The symmetric lines then have to pull equally to avoid a net sideways force. With the nominal box masses that leaves a turning moment of 0.645 N m. This is a static comparison of the recorded pose. How a moving body would respond is unknown.

[Four observations](../project/nine-lateral-split.json) | [Calculation](../scripts/nine_lateral_split.py) | [Box audit](nine-lateral.md) | [Short return](nine-short-stock.md) | [Tall return](nine-light-landing.md)

## Which mass did we test?

Both 10 m controls use the revised nine-box drawing and 27.2315 kg of equipment. Reducing the original inventory by 3.28 kg changed only the lower segment. We matched both upper centres and diagonal inertias to the earlier 50 m runs. Both moving segments have zero modeled lateral offset.

The 0.80 kg and 1.20 kg electronics allowances sit at opposite offsets of 164.5 mm. All other boxes cancel in pairs or sit on the centerline. If every other contribution remains centered, the drawing therefore has a lateral first moment of +65.8 kg mm. That is a sensitivity applied to the recorded model. It is not an installed measurement. The comparison excludes later storage placements and added enclosure mass.

## What the 12-second reading tells us

Both time steps produced the same rounded values. At this sample the magnitudes of both the line speed and lower segment vertical velocity were below 0.000001 m/s. These observations motivate a static check but cannot establish zero acceleration or exactly stationary motion.

| Wearer and drawing | Floor gap | Pull per line | Total wall force | Necessary lateral shift in a relaxed calculation |
| --- | ---: | ---: | ---: | ---: |
| Short 60 kg | 504.97 mm | 433.26 N | 118.22 N | +0.325 mm |
| Tall 120 kg | 505.02 mm | 732.37 N | 209.71 N | +0.192 mm |

At the fixed centered pose, keep the recorded sum of the two pulls and the two wall row loads. The lines have mirror directions with nonzero opposite lateral components. The [wall model](../scripts/contact_rows.py) supplies only forces along the negative z axis. Those forces cannot oppose gravity's moment about z, regardless of how we split them across the [four contacts](../scripts/wide_contact_cases.py). Side force balance requires equal line pulls, hence equal vertical components. The zero-offset control satisfies these lateral conditions. Applying the nominal offset leaves a moment of -0.645 N m. Reflecting the offset reverses its sign.

## What a shift could change

As a separate necessary-condition check, allow the model to translate sideways without changing its orientation. Keep the total vertical support equal to the weight and both wall row totals fixed. Relax the individual line law and the sum of line tensions. This calculation uses the same lateral balance principle as the [earlier static model](../scripts/contact_lateral.py) with the newer geometry and masses.

Let a and A be the simulated half-widths at the moving and fixed line ends. Let W be weight, d the sideways translation, and D the difference between right and left vertical line forces. Taking moments about the midpoint of the moving ends gives aD equal to the gravity moment to be countered. That requires D = +1.247 N for the nominal offset. Because both sides have the same vertical separation, zero net sideways force requires (A - a)D = dW. This gives the shifts in the table. Reflection reverses both D and d.

The wall normal difference needed to balance the moment about the vertical axis is the total wall force times aD divided by the wall half-width and W. Distributing each row across the two sides in those same proportions keeps every force nonnegative. These are algebraic splits. The wall contact law, motion and line elasticity may not produce them. The shifts are neither adjustment recommendations nor predictions of actual displacement.

## Where the check stops

We retained first contact and the minimum wall reading between 22 and 23 seconds separately. The minimum was about 0.70 N on the tall model and 16.84 to 16.88 N on the short one. Both feet and wall can contribute during transfer. The recordings lack the full lateral state and separate foot reactions, so balance at these moving instants remains unknown. A three-dimensional replay would be needed to check whether the offset changes the return. Preserve the existing two-dimensional results as controls.

## Reproduce

Use the hash-matched [short](nine-short-stock.md#reproduce) and [tall](nine-light-landing.md) 10 m recording folders and a fresh output path. The script rebuilds the static geometry and reads the existing recordings without rerunning the dynamics.

```powershell
$env:PYTHONPATH = 'tmp/pose-study'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_lateral_split --short tmp/short-stock/first --tall tmp/light-landing/first --output tmp/lateral-repeat.json
python -B -m unittest scripts.test_nine_lateral_split
```
