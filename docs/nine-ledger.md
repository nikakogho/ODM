# The moving model and the priced equipment differ

**Keep the completed returns as evidence about the virtual model only.** The motion uses Flipsky motor parameters. The nine equipment boxes and the $2,485.34 partial budget use RobStride drives. The battery assumptions differ too. No complete configuration has a verified price, weight or motion result.

[Dashboard](http://127.0.0.1:8765/#budget) | [Calculation](../scripts/nine_ledger.py) | [Results](../project/nine-ledger.json) | [Virtual returns](nine-expand.md)

## What the 0.20 kg actually means

The [original 7.01 kg below the waist](layout-split.md) already contains **2.11 kg for a harness**, 4.10 kg of line and 0.80 kg of rollers. The [revised frame](nine-spans.md) adds 3.487 to 3.493 kg to that segment. This replaces the old 2.659 kg frame above the waist. The rollers are counted once.

We rebuilt the inputs for the three moving models. Subtracting the wearer's own mass on each segment leaves about 10.50 kg below and 19.50 kg above. With the lighter brake figures, the nine boxes occupy 19.30 kg above. That leaves 0.197 to 0.203 kg unassigned across the nine static drawings.

When replacing the harness allowance, **2.307 to 2.313 kg** is available for the entire custom harness and all other omissions. One 1.725 kg [reference harness](technic-budget.md) would leave 0.582 to 0.588 kg overall. This does not show that the reference fits or that weight can move freely between segments. The 30 kg total is a simulation assumption.

## Two partial budgets on the same basis

All prices below are historical USD comparisons using the [14 December inputs](joint-cost.md) and [15 December brake pair](stop-room.md). The $416.29 already paid stays in both project subtotals. The $2,284.93 [smaller brake example](small-brake.md) changes the model and rating, so it cannot price this drawing.

| Drive comparison | Listed new | Including paid | Over $2,000 | Left to $3,000 |
| --- | ---: | ---: | ---: | ---: |
| RobStride pair | $2,069.05 | $2,485.34 | $485.34 | $514.66 |
| Owned motors plus separate gears | $2,190.69 | $2,606.98 | $606.98 | $393.02 |

Both subtotals leave out the custom harness, structure, control integration, cooling, interfaces, protection, recovery, review, fabrication, taxes and delivery. The extra $121.64 for the reuse example buys a separate gear pair in place of the integrated drive purchase. It adds 5.16 to 5.36 kg in this comparison and offers no demonstrated advantage here. The gear price extrapolates one [open-box listing](drive-prices.md). This comparison cannot eliminate other reuse options.

| Shared item | Carried allowance | Listed new cost |
| --- | ---: | ---: |
| Power | 2.50 kg | $304.99 |
| Legacy controller | 0.80 kg | Unknown |
| Other electronics | 1.20 kg | Unknown |
| Limiter pair | 4.96 kg | $258.00 |
| 50 m line, purchased as 60.96 m stock | 4.10 kg | $274.95 |
| Rollers | 0.80 kg | Unknown |
| Revised structure and mounts | 3.487 to 3.493 kg | Unknown |
| BFK458-12N pair | 7 or 12 kg | $872.77 |
| Custom harness | Unknown | Unknown |

The replacement adds 2.84 kg and $358.34 for both drives. Reuse instead counts the [2.80 kg motor allowance plus 5.20 to 5.40 kg gears](../project/basket-limits.json) and $479.98 for gears. It does not add a second motor purchase. We keep the controller allowance in both comparisons. There may be overlap with electronics inside the integrated drives. The [legacy boxes](nine-boxes.md) do not establish which remaining functions would disappear. No saving is credited.

## Why the answer changes sign

| What is left before the harness and omissions | 7 kg brake pair | 12 kg brake pair |
| --- | ---: | ---: |
| Replacement drives | 2.31 kg left | 2.69 kg over |
| Owned motors and separate gears | 2.85 to 3.05 kg over | 7.85 to 8.05 kg over |

The mass columns describe different published figures for one example. The seller lists a set with rotor and hub. We cannot yet establish which items each mass includes. Even in the lighter case the 2.50 kg battery is an allowance. The 30 kg model has no demonstrated installed counterpart.

The [motion input check](../scripts/nine_ledger.py) found a Flipsky 63100 model with a 16 to 1 gear ratio and a 9 Ah battery in all three cases. The [box source](../project/box-audit-inputs.json) names the RS04, and the [priced pack](../project/joint-inputs.json) gives 260 Wh at 52 V, or 5 Ah nominal. Changing the price or mass does not update motor losses, battery response or fit. Neither reuse nor replacement has been demonstrated.

## Next decision

Check whether the two brake weight sources describe the same assembly. With the heaviest frame, replacement drives and the reference harness, the total mass budget leaves 7.582 kg for both brakes and **all remaining omissions**. The existing upper allocation alone has only 7.197 kg for that pair if everything else stays put. Use both figures when comparing sources. Keep both branches open if the scope cannot be established. Reconcile the power and motion assumptions before extending the moving comparison to more shapes.

## Reproduce

With the existing simulation dependencies and an unused output file, run

```text
python -B -m scripts.nine_ledger --output tmp/revised-ledger.json
python -B -m unittest scripts.test_nine_ledger
```

The calculation rebuilds the three engine inputs and checks the archived evidence. It does not rerun the trajectories. Prices are conditional subtotals. All complete costs and measured masses remain unknown.
