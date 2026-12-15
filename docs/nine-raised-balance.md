# Does the chest-height reserve change standing balance?

**All 162 sampled cases kept the support point between heel and toe.** The smallest heel margin was 17.306 mm and the smallest front margin was 167.303 mm. The [pose study](nine-elevation.md) still rejects this compact torso placement. It crossed hands or forearms in three short, two middle and two tall poses out of 51 per drawing.

[Saved cases](../project/nine-raised-balance.json) | [Calculation](../scripts/nine_raised_balance.py) | [Independent checks](../scripts/test_nine_raised_balance.py)

## Same inventory, different moving segment

The [original reference](nine-reserve-moment.md) counted all 4.10 kg of line at the lower centre. The full 4.2386 L ideal reserve represents 3.6573 kg in that calculation. We transferred those 3.6573 kg from the lower segment to the torso, leaving 0.4427 kg at the original lower centre. Gear totals stayed at 30.5115 and 31.5600 kg. Neither total includes a new container.

The [torso drawing](../scripts/nine_follow.js) uses the spine origin and axes shared by the [other nine boxes](../desk/divided-boxes.js). We converted the saved standing centres to that local frame. Their heights above the origin are 186, 228 and 245 mm for the short, middle and tall drawings. Their forward offsets are 233.340, 234.418 and 240.027 mm. Each centre follows the upper angle when solving for equilibrium.

We subtracted the transferred mass times the **signed** projected lower lever from the lower first moment, preserving the separate frame contribution. We added the same mass times the local height and depth to the two upper moments. We retained the LBD layout and its 10 mm shift for the original nine boxes. This calculation solves for the torso angle again after the transfer.

## Three wearer masses

Each cell gives the smallest heel margin in mm across nine frame references. Positive values place the required support point ahead of the drawn heel. The calculation also checks the front edge independently.

| Drawing | Gear estimate | 60 kg | 90 kg | 120 kg |
| --- | --- | ---: | ---: | ---: |
| Short | Nominal | 20.494 | 25.939 | 28.067 |
| Short | Larger | 17.306 | 22.738 | 24.445 |
| Middle | Nominal | 26.916 | 32.341 | 34.426 |
| Middle | Larger | 23.698 | 29.103 | 30.748 |
| Tall | Nominal | 31.349 | 36.852 | 38.827 |
| Tall | Larger | 28.014 | 33.492 | 35.005 |

All 162 original heel margins reproduced before the transfer. Heel margins increased by 13.610–15.268 mm afterward. Every pitch equation had a unique root inside the checked range. The report preserves both endpoint residuals and leaves margins unknown if uniqueness or the bracket fails.

This is a zero-pull diagnostic at three wearer masses. It does not establish intermediate results, loaded motion, packing, physical fit or suitability for use.

## Recheck

From the repository root with Node and the contact environment available, use a fresh output name.

```powershell
$env:PYTHONPATH = 'tmp/pose-study'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_raised_balance --output tmp/raised-repeat.json
.venv-contact-dev/Scripts/python.exe -B -m unittest scripts.test_nine_raised_balance
```
