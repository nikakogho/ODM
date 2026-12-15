# The seller's 12 kg is shipping weight

**Remove the 12 kg pair from wearable mass estimates.** We previously interpreted the English shop field as a second estimate of carried weight. The [German page for the same BFK458-12N set](https://www.becker-antriebstechnik.org/bfk458-12n.html?language=de) calls it *Versandgewicht*, meaning shipping weight. The [English page](https://www.becker-antriebstechnik.org/bfk458-12n.html) gives the same 6 kg per unit, model and EUR 405.79 price. This corrects the mass comparison. It does not change the [partial cost](nine-ledger.md) of $2,485.34 including past spending.

[Dashboard](http://127.0.0.1:8765/#budget) | [Source records](../project/nine-weights-inputs.json) | [Calculation](../scripts/nine_weights.py) | [Results](../project/nine-weights.json)

## What might travel with the wearer?

[Kendrion's size 12 operating brake page](https://www.kendrion.com/en/productfinder/group/product/brakes/bfk458-12-1) lists 3.5 kg and 32 Nm. It does not identify the exact assembly behind the weight. Keep the 7 kg pair as the original modelling assumption. The [manufacturer's diagram on page 17](https://www.kendrion.com/fileadmin/user_upload/Downloads/Datasheets_Operating_instructions/Industrial_Brakes_INTORQ/operating-instructions-spring-applied-brake-BFK458.pdf#page=17) distinguishes the N stator, rotor, hub and flange. The seller names the first three in the complete set. The separate flange is outside this comparison.

We added the three technical descriptions on the spare pages. The result gives two alternative estimates for a pair, **8.46 and 8.56 kg**. Neither is a measured installed mass.

| Item | Technical weight per item | Seller evidence checked 15 December 2026 |
| --- | ---: | --- |
| Size 12 N stator | 3.90 kg | [24 V](https://www.becker-antriebstechnik.org/bfk458-12n-stator-24v.html), [103 V](https://www.becker-antriebstechnik.org/bfk458-12n-stator-103v-32nm.html), [180 V](https://www.becker-antriebstechnik.org/bfk458-12n-magnetteil-180v/en.html), [205 V](https://www.becker-antriebstechnik.org/bfk458-12n-stator-205v.html) |
| Standard aluminium rotor | 0.23 kg | [00396214](https://www.becker-antriebstechnik.org/bfk458-12-rotor-standard.html) |
| Hub, one per unit | 0.15 or 0.10 kg | [20 mm](https://www.becker-antriebstechnik.org/bfk458-12-hub-20mm.html) or [25 mm](https://www.becker-antriebstechnik.org/bfk458-12-hub-25mm.html) |

The [German spare list](https://www.becker-antriebstechnik.org/bremsen/einzelteile/bfk458-12/?language=de) also identifies the header fields as shipping weights. For the 103 V stator the shipping figure is 3.5 kg while the description gives 3.9 kg. That inconsistency limits confidence in the part totals. The 20 mm example adds to EUR 405.80, one cent above the set listing. Similar prices cannot prove identical contents. We neither add the spare prices to the set price nor add any spare weights to the maker's 3.5 kg.

## How the estimates change the design decision

We kept the revised frame, replacement drives, 2.50 kg battery allowance and 30 kg carried total fixed. Each wearer mass is separate. This table uses the heaviest of nine frame estimates. The first column of margins holds the equipment on its current body segments. The other two allow all remaining mass to be pooled. Only the last column includes a 1.725 kg reference harness.

| Brake pair | Upper segment | Whole rig before harness | Whole rig with reference |
| --- | ---: | ---: | ---: |
| 7.00 kg catalogue | 0.20 kg left | 2.31 kg left | 0.58 kg left |
| 8.46 kg parts | 1.26 kg over | 0.85 kg left | 0.88 kg over |
| 8.56 kg parts | 1.36 kg over | 0.75 kg left | 0.98 kg over |

The conclusions hold across all nine drawings. Under either parts estimate, even the most favourable [battery mass bound and drive tolerance](layout-split.md) cannot close the upper gap on their own. Together they could save less than 1.180 kg. The smallest gap is 1.257 kg. Credit no savings until the assumptions are checked. The harness weight, installed brake assembly, mounting hardware, fit and physical performance remain open.

The German listings also identify the [10N](https://www.becker-antriebstechnik.org/bfk458-10n.html?language=de) and [14N](https://www.becker-antriebstechnik.org/bfk458-14n.html?language=de) seller weights as shipping figures. The dashboard excludes these three seller entries from the carried comparisons. Earlier records retain their original numbers for traceability.

## Next decision

Keep the catalogue and both parts estimates separate. Reconcile the motion model's 9 Ah battery and Flipsky parameters with the priced 5 Ah pack and integrated drives. Check for overlap with the legacy controller allowance before extending motion to additional bodies. No hardware selection follows from this comparison.

## Reproduce

```text
python -B -m scripts.nine_weights --output tmp/weight-check.json
python -B -m unittest scripts.test_nine_weights
```
