# What could make the rig both lighter and cheaper?

**Compare brakes and gearboxes together first.** With one EXPERT M/L, the current examples reach **32.11 to 32.31 kg** and **$2,411.31 including past spending**. Repricing the limiters alone cannot close the gap. Changing just the brakes could do so on paper, but at the two example cell prices that leaves only **$92.07 to $148.07** for both new brakes and every other unfinished cost. A pair of cheaper gears alone would already run out of money.

These are comparisons against 30 kg of gear and a historical $2,000 project figure. Neither is a new requirement. The 30 kg used in the [climb](single-motor.md) is an assumption. This separate calculation does not measure the finished rig or the equipment in [JLaser's video](reference-weight.md).

[Try the comparisons](http://127.0.0.1:8765/#budget) | [Calculated results](../project/basket-limits.json) | [New sources](../project/basket-inputs.json) | [Existing prices](drive-prices.md)

The [follow-up comparison](geared-screen.md) checks lighter brake and gearbox examples and contrasts them with compact geared motors.

## What we counted

One modeled wearer carries the drive and power supply. For this comparison we charge the wearer with the full 40 m inventory. We pay for one 150 ft stock rope. Only one harness is worn, regardless of stock count.

| One EXPERT M/L comparison | Carried kg | Listed new USD |
|---|---:|---:|
| Two motors, power and electronics | 7.30 | Battery and remaining electronics unknown |
| Two brake examples | 5.80 | 727.10 |
| Two gear examples | 5.20 to 5.40 | 479.98 |
| Two limiter examples | 4.96 | 258.00 |
| Earlier frame and roller allowance | 3.46 | Unknown |
| 40 m of line | 3.28 | 209.95 |
| Full-body harness | 2.11 | 319.99 |
| **Partial estimate** | **32.11 to 32.31** | **1,995.02** |

The [purchase ledger](../project/budget.json) records $416.29 already spent, including both optional motors. The [packed layout](../project/packed-layout.json) allocates 2.8 kg for the motors, 2.5 kg for power and 2 kg for the controller and other electronics. The [drive mass comparison](drive-comparison.md) supplies family weights and provisional allowances. The [price comparison](drive-prices.md) includes used brakes and extrapolates one gearbox listing. Conditions, exact variants and installed masses are unresolved. The earlier limiter does not establish the required disconnect function. There is no purchase or component recommendation.

With no line weight assigned to the wearer the estimate falls to 28.83 to 29.03 kg. Counting all the line but setting aside the frame and roller allowance gives 28.65 to 28.85 kg. Neither sensitivity case changes the price, establishes that those items can be omitted, or accounts for deployed line forces. The weight conclusion depends on inventory. The price gap survives both tests.

## What is left if the brakes and gears both change?

Keep the two limiter examples and all fixed allowances. The replacements plus all unfinished mass have **8.89 kg** left with EXPERT M/L worn. The spending limits below include all remaining costs. Buying multiple sizes is just one way of modeling shared equipment. Height coverage alone cannot establish adjustment at donning.

| EXPERT sizes stocked | Heights missed out of 5,428 | Before cells | After $167.72 in cells | After $223.72 in cells |
|---|---:|---:|---:|---:|
| M/L | 1,395 | $795.77 | $628.05 | $572.05 |
| M/L and XL | 403 | $475.78 | $308.06 | $252.06 |
| S, M/L and XL | 11 | $155.79 | $11.93 short | $67.93 short |

**Three sizes change the decision.** With these prices and either cell example all three drive groups must change to leave any money. Even then just $190.07 to $246.07 remains for all three groups and missing costs. The two-size result before counting cells is sensitive to prices. Even setting the example brake bill to zero leaves a $4.20 shortfall if the gears and limiters stay. The alternatives include a different harness cost, different drive prices or revisiting the historical comparison. A stock of three harnesses is not required by the project.

### Evidence and limits

- [Singing Rock](https://www.singingrock.com/expert-3d-standard) and its [size sheet](https://es.singingrock.com/data/downloads/katalogove_listy/kl_w0078d_expert_3d_standard_en.pdf#page=1) give 2,110 g for the Standard M/L. The [US listing](https://singingrock-usa.com/activities/singing-rock-expert-3d-harness-ntn18413.html) shows $319.99 per size. S and XL weights stay unknown. The dashboard uses only M/L mass in all three EXPERT cases. [AVAO International](https://www.petzl.com/US/en/Professional/Harnesses/AVAO-International-Version) weights span only the sizes stocked. The stature intervals match the [height study](harness-height.md). [Petzl AXIS](https://www.petzl.com/US/en/Professional/Ropes/AXIS-11-mm-%28length-in-feet%29) supplies the 82 g/m comparison.
- The [battery model](stage-04b.md) counts 28 P45B cells. At [Molicel's maximum of 70 g each](https://www.molicel.com/cn/wp-content/uploads/INR21700P45B_1.4_Product-Data-Sheet-of-INR-21700-P45B-80109.pdf), 1.96 kg falls inside the existing 2.5 kg power allowance, leaving 0.54 kg for the rest of the pack at that mass. No cell mass is added twice.
- On 14 December 2026 [IMR](https://imrbatteries.com/products/molicel-p45b-21700-4500mah-45a-battery) showed $5.99 per cell and [18650 Battery Store](https://www.18650batterystore.com/products/molicel-p45b) showed $7.99. **Both showed sold out.** These two prices only test sensitivity. A [pack listing](https://energy.eementor.co/products/52v-9ah-lithium-battery-pack-14s2p-molicel-p45b) required a quote. No quote was requested. Assembly, enclosure, power protection, line handling, mounts, guards, fit, independent protection, fabrication, review, delivery and taxes remain open. Keep the budget unchanged.
- For each of six harness options the script enumerates all seven nonempty subsets of the three drive groups. It subtracts retained items from each comparison. A positive remainder on both axes is necessary to leave room for replacements and gaps. It is insufficient to establish an achievable design. No function is deleted or assumed free. No physical compatibility, load rating or human use follows from these estimates.

## Reproduce

```sh
python -B -m scripts.basket_limits --output tmp/check-basket.json
python -B -m unittest scripts.test_basket_limits scripts.test_drive_prices scripts.test_system_screen desk.test_server
```
