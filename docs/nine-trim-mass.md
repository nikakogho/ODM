# Does the smaller storage region justify another moving replay?

**Defer a repeat with the same fixed contents and centred body.** The smaller shape reduces the standing heel margin by 0.024 mm on the short drawing and 0.015 mm on the tall one. Moving the stored share from the frozen reading to its earlier peak changes that margin about 4.6–4.7 times as much. Use the smaller region in the next motion comparison that addresses the changing inventory or the unresolved side balance.

[Static results](../project/nine-trim-mass.json) · [Calculation](../scripts/nine_trim_mass.py) · [Independent checks](../scripts/test_nine_trim_mass.py) · [Reduced shape](../project/nine-region-trim.json)

## Four paired static checks

The comparison retains 28.1615 kg of equipment, including the full 0.820 kg line allowance and the 0.93 kg empty pair. The mirrored region shrinks from 881 to 725 cells per side, leaving 1.778 L against the 0.828 L nominal demand. Its centre moves 0.190 mm higher and 1.712 mm rearward. As in the [original mass calculation](nine-region-mass.md), the empty mass and stored line are uniform throughout that region.

The 0.25 and 0.50 ms records give the same rounded results. The starting heel margin drops from 2.786 to 2.762 mm on the short model and from 23.330 to 23.315 mm on the tall one. All four reverse static checks retain stationary contact. All four outward checks still slide at the same 99.5% line support.

| Drawing and wearer | Change tested | Heel margin change, mm | Fore-aft moment change, kg mm | Lower pitch inertia change, kg m² |
| --- | --- | ---: | ---: | ---: |
| Short, 60 kg | Trim at frozen mass | −0.02379 | −2.097 | +0.000656 |
| Short, 60 kg | Peak after trim | −0.11216 | −9.888 | +0.001833 |
| Tall, 120 kg | Trim at frozen mass | −0.01451 | −2.150 | +0.000678 |
| Tall, 120 kg | Peak after trim | −0.06674 | −9.888 | +0.001880 |

The trim rows retain the original 22-second snapshot. The peak rows then transfer about 82 g from the active-line point into the reduced region, keeping total mass constant. The [earlier 881-cell trips](nine-region-motion.md) supply these extrema. At the opposite extreme, minimum stored mass adds less than 0.001 mm to either heel margin. These are changes in static moments and position. No moving or contact solution was calculated for the extrema.

## What this leaves unresolved

The extreme lateral faces are unchanged, so the [equal-share correction limit](nine-region-bias.md) stays at 58.46 kg mm short and 63.20 kg mm tall for those earlier trips. Uniform mirrored mass still cancels laterally. The [electronics uncertainty](nine-bias-bounds.md) permits both signs of side bias. This acts about a different axis from the fore-aft changes above.

Small static changes do not bound the response at touchdown. The prior floor interruptions remain unresolved, and the smaller region has no moving result. The 60 poses used to trim the region cannot independently validate it. This comparison does not update standing results on the other survey drawings or verify actual packing.

Use a fresh output path in the contact environment.

```powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_trim_mass --output tmp/trim-mass-repeat.json
.venv-contact-dev/Scripts/python.exe -B -m unittest scripts.test_nine_trim_mass
```
