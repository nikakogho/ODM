# Is a 25 kg model worth testing?

**Yes, as a new mass assumption.** Three catalogue examples put a partial inventory between 23.91 and 24.71 kg with all 40 m of rope counted. That is enough to justify a lighter simulation. It leaves just 0.29 to 1.09 kg before 25 kg for uncounted parts. No complete rig, available saving or suitable drive has been established.

[Compare the examples](http://127.0.0.1:8765/#budget) | [Inputs](../project/geared-inputs.json) | [Results](../project/geared-screen.json) | [Previous inventory](basket-limits.md)

The [line inventory check](line-inventory.md) compares these figures with the 50 m available in the straight climb simulation. Two of the three partial estimates then exceed 25 kg.

## What makes the difference?

The earlier 32.11 to 32.31 kg estimate includes two motors, two gearboxes and two brakes totaling 13.8 to 14 kg. Test an optimistic accounting assumption that two geared motors include those functions. Keep 18.309 kg for power, electronics, limiters, frame, rollers, one full-body EXPERT M/L harness and 40 m of rope. No mass credit for other functions. The power and electronics allowances are placeholders. None of the old controller or battery behavior transfers to these examples.

All three sellers use the MY1016ZL name on mobility products. Their specifications disagree. On 14 December 2026 we compared two units at each displayed tax-inclusive unit price using the [11 December ECB reference](https://www.ecb.europa.eu/stats/exchange/eurofxref/shared/pdf/2026/12/20261211.pdf) of 100.0040 INR and 1.0820 USD per euro. Each price row stays with its own weight and torque description.

| Example | Each INR | Each kg | Reported torque | Pair USD | Partial gear kg | New listed USD | With $416.29 paid |
|---|---:|---:|---|---:|---:|---:|---:|
| [Robokits](https://robokits.co.in/e-bike-parts/e-bike-motor/e-bike-my1016z2-24v-250w-120rpm-electric-wheelchair-pmdc-motor-with-brake?cPath=2_259) | 6,274 | 3.16 | 15 Nm rated | 135.76 | 24.63 | 923.70 | 1,339.99 |
| [Xrobo](https://xrobo.in/products/e-bike-wheelchair-my1016zl-24v-250w-120rpm-geared-pmdc-motor-with-brake) | 6,215 | ~3.20 | ~20 Nm rated | 134.49 | 24.71 | 922.43 | 1,338.72 |
| [Robodo](https://robodo.in/products/my1016zl-24v-250w-electric-wheelchair-pmdc-motor-with-electromagnetic-brake) | 6,950 | 2.80 | 30 Nm, category unclear | 150.39 | 23.91 | 938.33 | 1,354.62 |

Robokits also uses a Z2 label in its URL. Xrobo describes the brake both as integrated and as optional. Robodo includes it in the package description. None establishes the required service braking, timing or behavior under interruption. Treat the three rows as separate comparisons. At the listed 120 rpm, 30 Nm would imply about 377 W of mechanical output if simultaneous. The same listing says 250 W. We cannot assume those numbers describe one rated operating point.

The earlier purchase remains spent even though its motors are set aside here. The new subtotal includes the two units, both limiter examples, harness stock and rope. It excludes a compatible battery and controller, mounting, line handling, disconnects, independent protection, installation, review, freight and further taxes. The earlier cell prices belong to a different electrical model. Stocking all three sizes leaves just $5.40 to $21.30 before these gaps under the historical $2,000 comparison. Even three sizes miss 11 survey heights. No physical fit or donning adjustment has been demonstrated.

## What the existing movement actually demanded

We rechecked both sides of all 12 [four-contact climbs](wide-contact.md), including straight and disturbed runs at both time steps. The old dynamics still use 30 kg. For each line the resisting torque is the difference between the modeled line tension and 40 N tail tension, multiplied by the modeled 0.03 m radius. We counted take-up above 1 mm/s using each interval's starting speed to exclude near-zero motion. This is line demand alone, excluding inertia, brakes and losses.

| Wearer model | Total time per side taking up line | Range during take-up | Mean weighted by travel |
|---|---:|---:|---:|
| 60 kg | 6.07 to 6.20 s | 11.70 to 12.71 Nm | 12.22 to 12.23 Nm |
| 120 kg | 5.46 to 5.59 s | 20.16 to 22.05 Nm | 21.18 to 21.19 Nm |

The 120 kg case stayed above 20 Nm throughout the counted intervals. Output speed peaked below 46 rpm. A catalogue rating at 120 rpm cannot tell us the available torque at that speed or for that duration. A rated value alone gives no peak or duty limit.

**Could less weight reverse that finding?** In an ideal steady comparison, two vertical lines carry all the weight with no vertical wall reaction. At least one line must support half the total. Using the [fixture gravity](../simulation/configs/contact-fixture-v1.json), the lower bound on the larger line torque is `0.03 * ((personKg + gearKg) * 9.80665 / 2 - 40)`. At 120 kg plus Xrobo's partial inventory that is 20.09 Nm. The difference from approximately 20 Nm is smaller than the precision of the estimate. Excluding all carried rope weight gives 19.60 Nm. Neither calculation establishes the dynamics of a lighter rig. The assumption about carried rope matters.

## Can separate parts compete?

A [Kendrion BFK557-08](https://www.kendrion.com/en/productfinder/group/product/brakes/bfk557-08) lists 1.34 kg and 10 Nm. Its operating mode is holding. The [earlier model](e04-brake-candidate.md) used a service-brake comparison. Its response cannot be inferred from similar torque. We found no confirmed price for this exact brake.

- Keeping the previous PLE080 examples and using that holding-brake weight gives 28.99 to 29.19 kg. With one M/L and the two earlier sold-out cell price examples, only $92.07 to $148.07 remains for both brakes and everything else.
- The [EGL34-G16](https://www.frankhumotor.com/egl-series-planetary-gearbox-gear-ratio-16-1-backlash-15arc-min-for-nema-34-stepper-motor) lists $120 each and 90 Nm rated. The pair would leave $332.05 to $388.05 under the same assumptions. A corresponding mass is missing. Both gears and all uncounted mass would need to fit within 6.21 kg to reach 30 kg.
- The [ZPLF90](https://www.frankhumotor.com/zplf90-low-backlash-precision-right-angle-planetary-gearbox-8-arcmin-for-80mm-servo-motor) page shows $199 and 6.1 kg for the two-stage family that includes the 16:1 entry. The price for that precise variant is unconfirmed. Even this lighter brake mass leaves the combination at 35.99 kg.

The [25 kg follow-up](light-gear.md) tested both the same split and a revised weight distribution. At 120 kg the simulated line torque stayed above 20 Nm for at least 89% of the counted travel. Both trials kept the original simulated drives. There is no component selection or human-use recommendation.

## Reproduce

Use the [archived movement prerequisites](wide-contact.md#reproduce) for the full trace reduction. The public regression tests check the archived run identifiers, inventory, prices and analytical comparison without those traces.

```sh
python -B -m scripts.geared_screen --folder tmp/check-wide --output tmp/check-geared.json
python -B -m unittest scripts.test_geared_screen scripts.test_basket_limits desk.test_server
```
