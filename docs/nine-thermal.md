# Do the cooling assumptions fit the equipment allowance?

**We have no verified weight or price for cooling this drive through the simulated cycle.** The manufacturer reports two test conditions. Even the smaller fixture extends beyond the current drive box. Separately, adding just 100 g in total at the two drive centres reduced the combined standing and clearance count from 108 to 107 drawings. We found no priced, lighter alternative with comparable performance evidence.

[Saved inputs](../project/nine-thermal-inputs.json) | [Results](../project/nine-thermal.json) | [Calculation](../scripts/nine_thermal.py) | [Earlier hip comparison](nine-hip-joint.md)

## What the tests tell us

[RobStride's catalogue](https://github.com/RobStride/Product_Information/blob/943682897b11f7b89f1886e9abf81b0587ec679d/README.md) associates 35 Nm with a 220 by 200 mm aluminium heat sink and 40 Nm with 345 by 345 mm. We also checked the [English manual](https://github.com/RobStride/Product_Information/blob/943682897b11f7b89f1886e9abf81b0587ec679d/Product%20Literature/CAN2.0/RS04/RS04User%20Manual260713.pdf) and [Chinese manual](https://github.com/RobStride/Product_Information/blob/943682897b11f7b89f1886e9abf81b0587ec679d/%E4%BA%A7%E5%93%81%E8%B5%84%E6%96%99/CAN2.0/RS04/RS04%E4%BD%BF%E7%94%A8%E8%AF%B4%E6%98%8E%E4%B9%A6261023.pdf). Their rating passages leave thickness, mass and any shared fixture for two drives unresolved. Neither test establishes the cooling needed during the [slow return](nine-duty.md).

Treat each face as a solid rectangle and hypothetically count two. Multiply area by two and by the density range from four [aluminium alloy examples in Table 2](https://backend.orbit.dtu.dk/ws/portalfiles/portal/323447302/PESEI_1_s2.0_S0168900223001171_main.pdf#page=7), 2,680 to 2,810 kg per cubic metre. That gives the following mass per millimetre of thickness. We have no evidence for a particular thickness or alloy.

| Published face | Mass per mm for two solid faces |
| --- | ---: |
| 220 by 200 mm | 0.236 to 0.247 kg |
| 345 by 345 mm | 0.638 to 0.669 kg |

The [existing drive box](../project/nine-boxes.json) is 120 by 120 by 56 mm. Its longest diagonal is about 179 mm, shorter than even the 200 mm side. A different shape, shared structure or different heat path would need separate evidence. The fixture comparison alone cannot establish the installed mass.

## How sensitive is the standing result?

We retained the [revised hip panel](nine-hip-joint.md), nine frame variants, both equipment estimates and each drawing's original placement. We added net mass equally at the two drive centres. The static calculation updates the total, upper segment and box masses and their first moments. No new object was put into the clearance model. These are separate mass probes, with no assumed mapping from a fixture to any row.

| Net added across both sides | Starting from 30.51 kg | Starting from 31.56 kg | Passed both |
| ---: | ---: | ---: | ---: |
| 0 g | 115 | 108 | 108 |
| 50 g | 115 | 108 | 108 |
| 100 g | 115 | 107 | 107 |
| 200 g | 114 | 106 | 106 |
| 500 g | 112 | 105 | 105 |
| 1,000 g | 109 | 97 | 97 |

Each count requires the same drawing to clear the prior geometry checks and stand across the 60–120 kg wearer interval. Of 128 drawings, 116 cleared the original surfaces. We reproduced the prior counts separately in each group of 64. At 1 kg, eleven previously passing drawings lost the combined result. Existing mass allowances must be reconciled before treating any quoted weight as extra. Body clearance with a fixture, powered motion and actual fit remain unresolved.

## The drive price can also change the decision

The [14 December catalogue conversion](../project/joint-inputs.json) uses CNY 1,199 per RS04, 7.1966 CNY and 1.0754 USD per euro, giving $358.34 for two. On 15 December the [manufacturer's product page](https://www.robstride.com/products/robStride04) showed $255 each, or $510 for two. The $151.66 difference buys no verified extra function. Neither listing establishes a price for cooling.

Holding the [regular line comparison](nine-cost-room.md) fixed and substituting only the module pair gives $2,220.71 additional, or $2,637 including the $416.29 paid. This leaves $363 to the approximate $3,000 figure for the custom harness, cooling and every other omission. With two reference harness sizes and the optional measurement example, $2,725.69 additional becomes $3,141.98 including past spending. Neither case meets the preferred $2,000 total. Delivery, regional availability and taxes remain unresolved. The historical budget is unchanged.

Keep cooling unpriced and the drive comparison provisional. A matched performance record with a stated thermal configuration, net installed mass, envelope and cost would change this decision. The public examples cannot authorize human use.

## Reproduce

Use the contact environment and the scratch inputs from the [hip comparison](nine-hip-joint.md#reproduce). The optional cache avoids recomputing the original pose samples.

```powershell
$env:PYTHONPATH='tmp/pose-study'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_thermal --folder tmp/hip-repeat --output tmp/thermal-repeat.json
python -B -m unittest scripts.test_nine_thermal
```
