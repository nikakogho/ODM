# Does moving the virtual reserve change standing balance?

**Keep the [side cubes](nine-reserve.md) rejected.** They intersect the arms on all three standing drawings. The unloaded balance check alone would miss this problem. Moving the reserve reduced heel margin by 0.031–0.211 mm and all 162 margins stayed positive.

[Saved comparisons](../project/nine-reserve-moment.json) | [Calculation](../scripts/nine_reserve_moment.py) | [Independent checks](../scripts/test_nine_reserve_moment.py)

## Same weight, different position

The [50 m inventory](nine-stock.md) contributes 4.10 kg once. Its [largest conditional reserve](nine-volume.md) from the short runs occupies 4.2386 L under the ideal cylinder assumption. At the same assumed linear density, this represents 3.6573 kg. We moved that much from the original lower centre to two equal shares at the cube centres. We left the remaining 0.4427 kg at the original centre. This is a single fixed comparison across drawings. The model still carries the whole allowance throughout.

The heel margin is the signed distance of the required support point ahead of the rear edge with zero line pull. Each cell below gives the smallest margin in mm over nine frame references, before and after the move. The LBD layout keeps its existing 10 mm shift and the two gear totals stay at 30.5115 and 31.5600 kg.

| Drawing | Gear estimate | 60 kg wearer | 90 kg wearer | 120 kg wearer |
| --- | --- | ---: | ---: | ---: |
| Short | Nominal | 5.434 → 5.382 | 12.208 → 12.169 | 14.079 → 14.048 |
| Short | Larger | 2.326 → 2.275 | 9.048 → 9.009 | 10.517 → 10.486 |
| Middle | Nominal | 11.879 → 11.744 | 18.653 → 18.552 | 20.524 → 20.443 |
| Middle | Larger | 8.772 → 8.638 | 15.493 → 15.392 | 16.962 → 16.882 |
| Tall | Nominal | 16.083 → 15.871 | 22.989 → 22.830 | 24.815 → 24.688 |
| Tall | Larger | 12.881 → 12.672 | 19.735 → 19.577 | 21.154 → 21.028 |

## Coordinate check

The drawing uses two [thigh roots](../desk/rig-model.js) at depth −3. The standing model uses a different origin. The [foot mesh](../scripts/sole_mesh.js) subtracts the spine origin (0, 57, 0), and the [foot calculation](../scripts/foot_response.py) places the transformed points around the model hinge. Thus the cube midpoint (0, 62, −8) becomes (0, 5, −8) in drawing units. The lower rotation and [flat angle](../scripts/pitch_balance.py) cancel in the fore-aft projection, which we checked on every frame. This registration is a model convention with no anatomical validation.

The old reserve centre was about −18.261 mm relative to that hinge. The new depths are −19.538, −21.600 and −23.488 mm respectively. Multiplying the signed change in metres by 3.6573 kg changes the lower first moment by about −0.00467, −0.01221 and −0.01912 kg·m. Dividing by total moving mass gives the change in heel margin in metres. The [standing calculation](../scripts/nine_depth_stance.py) retains its existing frame transfer, upper balance and foot limits. In the saved rows, `frameKg` labels the reference wearer for the frame and `kg` is the wearer under comparison.

No loaded motion was replayed. This control cannot resolve the tall return failure, establish physical fit or authorise use.

## Recheck

From the repository root with Node and the contact environment available, use a fresh output name.

```powershell
$env:PYTHONPATH = 'tmp/pose-study'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_reserve_moment --output tmp/moment-check.json
.venv-contact-dev/Scripts/python.exe -B -m unittest scripts.test_nine_reserve_moment
```
