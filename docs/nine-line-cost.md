# Can the shorter stock price reduce the budget?

**Only if the virtual inventory changes.** One shorter catalogue length would reduce listed costs by $65 at regular prices. It falls 4.28 m short of the 50 m carried in the current comparison. Keep that comparison intact. The half-metre motion gives us a reason to test less inventory in simulation, without establishing a physical length requirement.

[Four recorded trips and costs](../project/nine-line-cost.json) | [Calculation](../scripts/nine_line_cost.py) | [Separate mass comparison](nine-stock.md)

## Where the 50 m came from

An [early study](stage-04a.md) treated 25 m per side as provisional. The [later inventory audit](line-inventory.md) confirmed that available length equals the sum of stored and paid length in earlier straight runs. The current [climb comparison](system-scope.md) starts with the lines already attached. Its four short-body [contact replays](nine-duty.md) still allocate 25 m per side.

We reconstructed the amount outside storage on one side of the symmetric model. Starting at the calculated standing length, we applied each signed change from the archived rotation history using the [same update as the solver](../scripts/floor_return.py). We checked all 288,000 intervals against the run hashes, all 964 saved travel samples and the four absolute readings at 22 seconds. Both time steps gave the following rounded results.

| Wearer | Model rise | Least outside storage per side | Most outside storage per side |
| --- | ---: | ---: | ---: |
| 60 kg | 506.67 mm | 2.70157 m | 3.20461 m |
| 120 kg | 508.03 mm | 2.69936 m | 3.20461 m |

All maxima occurred at the start. None of these runs reached the inventory limit. They used a 30.51 kg equipment model. They do not test a different equipment mass, a longer route or a physical system. The catalogue product has no matched response in the motion model.

## Keep stock, carried mass and spending separate

The [Petzl US catalogue](https://www.petzl.com/US/en/Professional/Ropes/AXIS-11-mm?sfdcIFrameOrigin=null) lists white AXIS 11 mm in both lengths at 82 g/m. The comparison uses the [150 ft R074AA00 price](../project/system-inputs.json) and the [regular 200 ft R074AA06 price](../project/joint-inputs.json) recorded on 14 December 2026. We checked the catalogue references again on 15 December. Actual availability and delivered cost are unknown.

| Whole stock priced | Virtual inventory | Line mass | Line price | Listed additional | Including $416.29 paid | Room to $3,000 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 200 ft (60.96 m) | 50.00 m | 4.100 kg | $274.95 | $2,069.05 | $2,485.34 | $514.66 |
| 150 ft (45.72 m) | 45.72 m | 3.749 kg | $209.95 | $2,004.05 | $2,420.34 | $579.66 |
| 150 ft (45.72 m) | 40.00 m | 3.280 kg | $209.95 | $2,004.05 | $2,420.34 | $579.66 |

Carrying 40 m saves no further money in this comparison. Every row pays for a whole stock length. Neither shorter case includes the missing 4.28 m. If the 50 m assumption stays fixed, two whole 150 ft lengths would cost $419.90, more than one 200 ft length. The [earlier $219.96 sale comparison](joint-cost.md) narrows the difference between one long and one short purchase to $10.01, with current discount eligibility unknown.

The table holds the [other prices](nine-cost-room.md) fixed, including the $358.34 integrated drive pair. Even the reduced subtotal exceeds the preferred $2,000 by $420.34. At the [separate $510 drive pair price](nine-thermal.md), the shorter cases cost $2,155.71 additional and $2,572 including past spending. Neither basis covers the custom harness, frame, integration, cooling, protection, recovery, review, fabrication, tax and delivery. All totals are partial. No purchase or line selection is proposed.

## Reproduce

Use the [recording folder from the duty comparison](nine-duty.md#reproduce) in the contact study environment and a new output path. The tests include a separate reconstruction if the local records are present.

```powershell
$env:PYTHONPATH='tmp/pose-study'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_line_cost --folder tmp/duty-repeat --output tmp/line-cost-repeat.json
python -B -m unittest scripts.test_nine_line_cost
```
