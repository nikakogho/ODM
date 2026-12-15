# Does the budget charge twice for a function?

**No duplicate charge was verified.** Some products include electronics, batteries or a brake. Existing comparisons already leave out the separate controller or battery price where applicable. None of the lower-price examples documents the service and load-limiting response used by the model. Keep the verified saving at $0.

[Source records](../project/nine-scope-cost-inputs.json) | [All 90 price comparisons](../project/nine-scope-cost.json) | [Calculation](../scripts/nine_scope_cost.py)

## Give an integrated pair every possible credit

Start from the [18 reference budgets](nine-package-room.md), which already exclude both drives and the supply. Allow a single replacement price to cover both service units and both limiters too. This gives the most optimistic comparison without dropping any function. The $872.77 and $258 charges disappear only in this sensitivity. All rows keep the $416.29 already spent, both storage prices, a whole stock purchase and every reference harness size.

| Reference sizes | Lowest retained new costs | Including paid | Most left at $2,000 | Most left at $3,000 | Gap after $2,088.10 pair |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | $514.84 | $931.13 | $1,068.87 | $2,068.87 | $19.23 over |
| 2 | $689.83 | $1,106.12 | $893.88 | $1,893.88 | $194.22 over |
| 3 | $864.82 | $1,281.11 | $718.89 | $1,718.89 | $369.21 over |

The first row with the discounted pair costs $2,602.94 additional and $3,019.23 including past spending. Even that assumes the [unbranded coupon](../project/price-inputs.json) applies twice. Battery inclusion and variant remain unknown. The $19.23 difference is too small to exclude a different harness or storage price. Leaving both unpriced would leave **$285.66** for them and every other gap. None of the reviewed examples establishes a complete $3,000 project.

## Which functions are actually included?

- The [RS04 reference](../project/nine-power-inputs.json) includes motor control. The [ledger](nine-ledger.md) charges no separate controller purchase. The earlier paid inventory remains spent even if unused. No evidence supports removing its entire mass allowance.
- SKYLOTEC's [ACX kit flyer](https://www.skylotec.com/media/content/images/PDF/SKYLOTEC%20Product%20Flyer%20-%20ACX.pdf#page=2) includes two batteries and a charger with POA-001. The [seller's exact article](https://www.colsafety.com/skylotec-actsafe-acx-power-ascender) costs $19,462.34 each. The $38,924.68 pair comparison adds no battery expense. The [ICX regional listing](https://www.skylotec.com/int_en/ACTSAFE-ICX-POWER-ASCENDER/P-POA-030) describes emergency stopping and descent but has a different battery designation from the [archived $16,305.88 pair](../project/drive-inputs.json).
- The [ACE-51 distributor](https://skyward.supplies/asat-ace-51-power-ascender) lists overload protection, distinguishes a 100 kg rated load from a 150 kg working load limit and excludes the battery and charger. The bare pair costs $5,000. Those labels cannot establish the model's two-sided response.
- [Robodo](https://robodo.in/products/my1016zl-24v-250w-electric-wheelchair-pmdc-motor-with-electromagnetic-brake) lists a brake in the package. Its torque entry gives no service brake rating. In the lowest retained case the [archived $150.39 pair](geared-screen.md), limiters and service comparison already exceed $2,000 by $212.29 before power. If that package covered the entire service function, $660.48 would remain for the supply and all omissions. This is the largest unresolved saving in that comparison.

## What would change the decision?

The [half-metre virtual return](nine-duty.md) involves both electrical draw and reverse flow under mechanical load. A holding rating, emergency stop label or controller feature cannot on its own establish the [separate stopping comparison](small-stop.md), signed low-speed response and supply acceptance. A matched package record and price for those functions would justify revisiting the credit. The reference prices still omit structure, cooling, integration, recovery, protection, fabrication, review, delivery and tax. No installation, physical fit or human use is established.

Run `python -B -m scripts.nine_scope_cost --output tmp/scope-cost-repeat.json` using a new path and `python -B -m unittest scripts.test_nine_scope_cost`.
