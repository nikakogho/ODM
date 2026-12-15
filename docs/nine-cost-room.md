# What can the project still afford?

**A complete system below $3,000 remains unproven.** The regular integrated-drive comparison leaves $514.66 for the custom harness and every missing cost. One optional measurement example would reduce that to $359.66. Buying two reference harness sizes instead of pricing the custom harness would then leave just **$9.68**. There is no allowance proving that the rest fits.

[All comparisons](../project/nine-cost-room.json) | [Calculation](../scripts/nine_cost_room.py) | [Preferences](../project/budget-preferences.json) | [Drive mismatch](nine-scope.md)

## One expense shared across four earlier proposals

All four [13 December study options](../project/cost-options.json) include the same $50 sensor and $105 interface. We counted that pair **once per project** as a sensitivity. It represents a single reading and [falls short of the archived measurement plan](cost-options.md). It sets neither a minimum nor a complete test budget. The other motor and controller purchases in those proposals were alternatives. None is added here. No borrowing, resale or free access is assumed.

Each row below uses the same [14 December drive, pack and regular line prices](../project/joint-inputs.json), [limiter pair](../project/drive-inputs.json) and [15 December service brake example](../project/stop-room-inputs.json). The subtotal includes the [$416.29 Flipsky order](../project/budget.json) once. All prices are historical USD comparisons. No purchase is proposed.

| Harness price basis | Heights excluded | Room to $3,000 before measurement | Additional with measurement | Including paid | Room to $3,000 after measurement |
| --- | ---: | ---: | ---: | ---: | ---: |
| Custom still unpriced | Unknown | $514.66 | $2,224.05 | $2,640.34 | $359.66 |
| One reference size | 1,395 | $339.67 | $2,399.04 | $2,815.33 | $184.67 |
| Two reference sizes | 403 | $164.68 | $2,574.03 | $2,990.32 | $9.68 |
| Three reference sizes | 11 | $10.31 over | $2,749.02 | $3,165.31 | $165.31 over |

The [TECHNIC listings](../project/technic-inputs.json) cost $174.99 per size. A second size reduces the [height exclusions](../project/harness-height.json) by 992 in a sample of 5,428. A third reduces them by another 392. That is the only quantified benefit here. A height inside an interval leaves fit unresolved. Extra stock affects cost while only one harness would be worn. The [2.11 kg harness allowance](nine-ledger.md) has no assigned price. The reference prices replace the custom line for comparison and do not establish that these products suit the design.

The [TECHNIC price reference](technic-budget.md) lists 150 kg. A 120 kg wearer plus the entire 30.51 kg equipment estimate would total 150.51 kg. The actual load carried through a harness and the change in equipment mass with a different harness remain unknown. These prices establish no load capability.

## Which costs can change the decision?

1. **Power and integration.** The $304.99 battery example differs from the simulated supply. Remove its price before comparing a different supply. Under the custom and measurement example above, a replacement supply, harness and all other missing work together have $664.65 to the stretch figure. With two reference sizes that falls to $314.67. Keeping the $304.99 example in that case leaves the $9.68 shown above. Frame, rollers, interfaces, cooling, electronics, protection, recovery, fabrication, test space, review, taxes and delivery lack a complete price.
2. **The $872.77 service pair is the largest priced item.** Holding the other prices fixed, the custom and measurement example leaves just $232.43 for that pair and all missing work at the preferred $2,000. With two reference sizes the other items alone exceed $2,000 by $117.55. A single price improvement on this pair cannot recover the preferred budget in that case. A lower-priced part with different characteristics would require a new comparison.
3. **Reusing the paid motors does not close the gap in this example.** Two [separate gears](../project/price-inputs.json) at $479.98 replace $358.34 of integrated drives. This extrapolates one open-box listing. The extra $121.64 buys no verified advantage. With two reference sizes and the optional measurement pair the subtotal reaches $3,111.96. Even the $54.99 sale discount on line would leave it $56.97 over.

Keep the lower-cost integrated drawing as a virtual comparison. Price a consistent power and control package and determine the scope of measurement access before treating any remaining room as available for the harness. The largest unknown cannot be ranked without evidence. Complete costs, installed weights and hardware compatibility remain unknown.

## Reproduce

Run from the repository root with a fresh output path. The script checks the existing subtotals against each component sum and stores the input hashes. The two replacement ceilings in a row are independent, so do not add them.

```sh
python -B -m scripts.nine_cost_room --output tmp/nine-cost-room-repeat.json
python -B -m unittest scripts.test_nine_cost_room
```
