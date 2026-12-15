# Does a second pack adjustment earn its place?

**Keep the simpler placement as a comparison.** After swapping two equipment rows and reshaping the bands, 55 of 64 original drawings and 57 of 64 new drawings passed equipment clearance, harness clearance and standing balance at their survey weights with 30.51 kg of gear. The extra adjustment helped one original drawing when we gave every shape a 60 kg wearer. It added no passing drawings in the second group at that weight.

[Dashboard](http://127.0.0.1:8765/#overview) | [Two samples](../project/nine-row-choice.json) | [Waist and thigh changes](nine-bands-together.md) | [Weight and cost limits](nine-system-gaps.md)

## Why move the upper rows?

In the [previous study](nine-depth-stance.md) moving all nine boxes closer brought back waist conflicts. We kept the bottom row in its original position relative to each standing drawing. The other two rows moved toward the body as a group. All box dimensions and masses stayed fixed. No allowance for extra brackets or adjustment parts was added.

We first compared [all six row orders](../project/nine-rows.json) at three uniform rear settings. L denotes the limiter and electronics row, D the drive and battery row and B the brake row. Letters run from bottom to top. At 60 kg every order had a failed start somewhere on the synthetic foot. At the original 10 mm extra spacing with 30.51 kg of gear, swapping D and B reduced failures from seven to two. This was the best worst-case margin among those orders.

Next we tried [seven relative shifts](../project/nine-row-step.json) in both orders that kept the bottom row in place. We used the deeper chest curve before the new waist and thigh changes. These counts cover 64 drawings using the artificial 60 kg case and the lighter equipment estimate.

| Order | Upper rows closer by | Drawings with gear conflicts | Failed starts | Cleared gear and stance together |
| --- | ---: | ---: | ---: | ---: |
| LDB | 0 mm | 0 | 7 | 57 |
| LDB | 10 mm | 0 | 1 | 63 |
| LBD | 0 mm | 0 | 2 | 62 |
| LBD | 10 mm | 0 | 1 | 63 |
| LBD | 15 mm | 26 | 1 | 37 |
| LBD | 20 mm | 46 | 0 | 18 |

## Choose once while standing

In the [next comparison](../scripts/nine_row_choice.py) we used LBD. Select 20 mm only if it clears on both standing meshes, otherwise 10 mm. Keep that selection through the step and 25 turn samples. A stricter version also checks 25 mm before choosing 20 mm. The extra probe does not establish continuous clearance. These idealized surface checks give no demonstrated way for someone to make the choice while putting on a harness.

We repeated this on the first 64 survey drawings and the next 64 in the same seeded ordering, with no shared survey rows. The second group uses the same motion and modeling assumptions. Both groups used the new [waist and thigh contours](nine-bands-together.md).

| Result with the standing choice | First 64 | Next 64 |
| --- | ---: | ---: |
| Selected 20 mm | 18 | 11 |
| Gear conflicts across the sampled poses | 0 | 0 |
| Drawings with harness conflicts | 9 | 7 |
| Passed all three, paired weight and 30.51 kg gear | 55 | 57 |
| Passed all three, 60 kg and 30.51 kg gear | 55 | 57 |
| Passed all three, 60 kg and 31.56 kg gear | 51 | 54 |
| Passed all three, 120 kg and either gear estimate | 55 | 57 |

Fixed 10 mm passed 54 and 57 at 60 kg with lighter equipment. The stricter rule selected 20 mm on only 11 and four drawings and matched the standard rule's counts. With original survey weights, both batteries gave positive margins on both groups. At 60 kg the heavier estimate still failed five starts in the first group and three in the next. The lightest margin at the 60 kg endpoint with lighter equipment was **0.32 mm** on a [synthetic sole](nine-heel-evidence.md). No population coverage or physical tolerance follows.

## Does the frame still clear?

We separately [recomputed the two loaded poses](../project/nine-row-frame.json) on the short 60 kg model and retained its previous frame. Across seven rear positions per layout, the smallest centreline distances to a box were 30.11 mm for LDB, 31.85 mm for LBD with 10 mm inward shift and 32.97 mm for LBD with 20 mm. No endpoint fell inside the 10 mm comparison radius. The zero-pull starts still failed at two, one and zero positions respectively. These 42 endpoints do not check the transition, the frame on all survey drawings or powered motion. The [priced equipment and motion replay](nine-system-gaps.md) still differ.

## Reproduce

Use the existing survey and motion inputs, contact environment, Node and unused output paths. The generators check the earlier archives and save aggregate counts or synthetic results.

```powershell
$env:PYTHONPATH='tmp/pose-study'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_rows --output tmp/rows-repeat.json
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_row_step --output tmp/row-step-repeat.json
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_row_choice --output tmp/choice-repeat.json
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_row_frame --output tmp/row-frame-repeat.json
python -B -m unittest scripts.test_nine_rows scripts.test_nine_row_step scripts.test_nine_row_choice scripts.test_nine_row_frame
```
