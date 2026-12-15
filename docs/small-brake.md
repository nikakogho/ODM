# Could a smaller pair save money and weight?

**The smaller priced example saves $200.41 but halves the operating rating.** Its two published weight estimates also disagree by 5.8 kg per pair. None of the examples below combines a span below the 150 mm drawing, an operating rating of at least 32 Nm and the earlier upper mass allocation.

[Dashboard](http://127.0.0.1:8765/#overview) | [Inputs](../project/small-brake-inputs.json) | [All costs and mass cases](../project/small-brake.json)

## What the price change buys

| Example | Pair | New items | Including $416.29 spent | Left to about $3,000 |
| --- | ---: | ---: | ---: | ---: |
| BFK458-12N | $872.77 | $2,069.05 | $2,485.34 | $514.66 |
| BFK458-10N | $672.36 | $1,868.64 | $2,284.93 | $715.07 |

We retained [regular rope, the same drive and battery allowances and all prior spending](harness-room.md). Even the smaller comparison exceeds the $2,000 preference by $284.93 before the custom harness, mounting, protection, review, taxes and delivery. The [10N listing](https://www.becker-antriebstechnik.org/bfk458-10n-spring-applied-brakes-intorq.html) displayed EUR 312.61 and the [12N listing](https://www.becker-antriebstechnik.org/bfk458-12n.html) EUR 405.79 per unit, excluding shipping. We kept the [same dated conversion](../project/joint-inputs.json) and rounded once per pair. Prices were checked on 15 December 2026. No purchase or configured quote is implied.

## What changes in the model

These are published comparison numbers, with approximate body spans. Partial equipment includes both units before adding a harness. The prior upper equipment allowance of 22.99 kg leaves 8.03066 kg for the pair and upper omissions. All equipment figures are separate from wearer mass.

| Source | Published torque | Span mm | Pair kg | Partial gear kg |
| --- | ---: | ---: | ---: | ---: |
| [Kendrion BFK458-12](https://www.kendrion.com/en/productfinder/group/product/brakes/bfk458-12-1) | 32 Nm dynamic | 152 | 7.00 | 26.86 |
| [Kendrion BFK458-10](https://www.kendrion.com/en/productfinder/group/product/brakes/bfk458-10-1) | 16 Nm dynamic | 132 | 4.20 | 24.06 |
| [KEB Type 38 size 04 N](https://www.kebamerica.com/wp-content/uploads/2020/03/Magnet-Technology-ct_mt_00000005mag_en-1.pdf#page=7) | 20 Nm dynamic | 127 | 6.00 | 25.86 |
| [KEB Type 38 size 05 N](https://www.kebamerica.com/wp-content/uploads/2020/03/Magnet-Technology-ct_mt_00000005mag_en-1.pdf#page=7) | 36 Nm dynamic | 147 | 9.00 | 28.86 |
| [Kendrion BFK470-12](https://www.kendrion.com/en/productfinder/group/product/brakes/bfk470-12-1) | 32 Nm dynamic | 148 | 11.60 | 31.46 |
| [Kendrion BFK557-12H](https://www.kendrion.com/en/productfinder/group/product/brakes/bfk557-12-h) | 32 Nm static | 147 | 7.54 | 27.40 |

- The [BFK458 service table on page 7](https://www.kendrion.com/fileadmin/user_upload/Downloads/Brochures_and_Flyers/Industrial_Brakes_INTORQ/brochure-spring-applied-brake-bfk458-2022.10.pdf#page=7) uses 100 rpm. The 23 and 46 Nm holding values are separate. The previous [150 by 54.9 mm proxy](box-audit.md) used the basic module body. The product page lists 152 by 67.5 mm. These dimensions have different scopes. Neither establishes installed clearance.
- The 10N seller lists 5 kg per unit including a rotor and hub. Using that field instead of the manufacturer's 2.1 kg yields 29.86 kg before a harness. The 12N gives 31.86 kg on the same seller basis. Installed weights are unknown. Keep both cases.
- KEB uses dimension A on the catalogue drawing. Its [manual, pages 19–20](https://www.kebamerica.com/wp-content/uploads/2021/06/COMBISTOP-Type-38-Instruction-Manual.pdf#page=19) distinguishes dynamic type N from static type H and rates torque after running in. A matching price and equivalent duty at 100 rpm remain unknown. The size 05 example exceeds the upper allocation by 0.97 kg. Its whole-equipment remainder of 1.14 kg is less than the 1.725 kg [reference harness](technic-budget.md).
- The last row is a holding example. A similar torque number cannot substitute for an operating rating. Missing prices remain unknown throughout.

The [32 Nm comparison](lower-stop.md) is a virtual response that produced a stop under one set of assumptions. It is neither a minimum requirement nor a verified hardware response. The next question is what changes at 16 and 20 Nm in that same model. Keep equipment at 30 kg for the comparison to isolate the response.

## Reproduce

```sh
python -B -m scripts.small_brake --output tmp/small-brake-check.json
python -B -m unittest scripts.test_small_brake
```
