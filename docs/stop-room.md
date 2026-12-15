# What is left for stopping and protection?

**The smaller service brake pair brings the three-size subtotal to $3,010.31.** Sale rope brings it to $2,955.32, leaving just $44.68 to the approximate stretch figure. Those figures exclude shipping and unfinished work. Even the direction of the weight result depends on which published mass applies.

[Change rope pricing on the desk](http://127.0.0.1:8765/#budget) · [Inputs](../project/stop-room-inputs.json) · [All 18 cases](../project/stop-room.json)

## What changed

Remove the $299.72 [holding example](stop-cost.md) from the [three-size TECHNIC estimate](technic-budget.md). This leaves $1,721.25 in listed new costs and $2,137.54 including prior spending. That is already $137.54 above the preferred total and leaves $862.46 to about $3,000 for **all** remaining costs.

We checked two fixed-torque versions of the INTORQ BFK458 against the [manufacturer's service table, page 7](https://www.kendrion.com/fileadmin/user_upload/Downloads/Brochures_and_Flyers/Industrial_Brakes_INTORQ/brochure-spring-applied-brake-bfk458-2022.10.pdf#page=7). It gives 32 and 60 Nm at 100 rpm. The [46 Nm size 12 page](https://www.kendrion.com/en/productfinder/group/product/brakes/bfk458-12) uses a dynamic torque definition for a **holding** version. We kept that separate from the 32 Nm operating version.

| KABEA listing, 15 December 2026 | Unit EUR | Pair USD | Listed new USD | With $416.29 spent | Room to $3,000 |
| --- | ---: | ---: | ---: | ---: | ---: |
| [BFK458-12N](https://www.becker-antriebstechnik.org/bfk458-12n.html) | 405.79 | 872.77 | 2,594.02 | 3,010.31 | $10.31 over |
| [BFK458-14N](https://www.becker-antriebstechnik.org/bfk458-14n.html) | 606.67 | 1,304.83 | 3,026.08 | 3,442.37 | $442.37 over |

These business-only listings exclude shipping. The 14N showed no stock. We retained the [14 December exchange rate](../project/joint-inputs.json) of 1.0754 USD per euro and converted pairs before rounding. The table assumes regular rope pricing. Two TECHNIC sizes instead of three put 12N at $2,835.32 and leave 403 surveyed heights outside the chart instead of 11. Actual fit is unknown. The $10.31 difference alone cannot decide affordability given price variation. The concern is how little remains for everything omitted.

## What travels with a 120 kg wearer

Keep the 30 kg [simulated allowance](lower-ascent.md) separate from the person. In the M/L example we count both drives (2.84 kg), power (2.50), electronics (2.00), both limiter examples (4.96), frame and rollers (3.46), all 50 m of line (4.10) and one harness (1.725). This is **21.58 kg** before brakes, leaving **8.42 kg**. We use the [earlier power allowance](joint-cost.md). The actual pack mass is unresolved. The two unworn harnesses and spare stock length cost money without adding to carried mass. S and XL worn weights are unknown.

| Operating version | Manufacturer kg each | Seller kg each | Partial kg using manufacturer | Partial kg using seller |
| --- | ---: | ---: | ---: | ---: |
| [Size 12](https://www.kendrion.com/en/productfinder/group/product/brakes/bfk458-12-1) | 3.5 | 6 | 28.58 | 33.58 |
| [Size 14](https://www.kendrion.com/en/productfinder/group/product/brakes/bfk458-14-1) | 5.2 | 7 | 31.98 | 35.58 |

The seller lists sets including rotor and hub. The sources do not establish whether the weight fields share the same scope. Neither is an installed measurement. With the lighter size 12 figure the model has 1.42 kg left. Assuming both units above, only 1.03 kg remains on the upper segment and 0.385 kg below. That keeps the prior 22.99 / 7.01 kg split and counts harness, rollers and line below. Even the lighter size 14 pair takes the partial estimate above 30.80 kg using the earlier battery lower estimate and lighter drive tolerance.

Site provision and fixed connections remain outside the worn subtotal and unpriced. Nothing here moves drive or power to the site. Cooling, mechanical interfaces, stopping controls, independent protection and recovery still need an allocation. Costs for integration, review, tax and delivery remain unresolved. None of these omissions is a saving.

## Does either figure explain the virtual interruption?

For each side on both numerically accepted 120 kg grids we reused the same [50 ms window](stop-cost.md) starting 285 ms after interruption. We subtracted constant torque times the recorded absolute angular travel from the simulated brake work. The 32 Nm comparison leaves **4.23 to 4.24 J** unexplained per side. The 60 Nm comparison exceeds the recorded work by about 1.77 J per side. This window was chosen in the earlier 40 Nm study. It need not be the worst window for either new value. The earlier failed grid remains excluded.

These are fixed-motion comparisons. A different response changes the motion, as the [limited replay](limited-stop.md) showed. The manufacturer's 100 rpm values do not establish the response through a simulated reversal or an interruption. No hardware was simulated, selected or approved.

**Next decision.** Check whether a lower virtual ceiling can still arrest the 120 kg descent in the model. Reuse the pre-event state only if the original trajectory can be reproduced. Keep the existing time limits and the earlier timeout visible. A negative result would redirect the design effort before further price searches.

## Reproduce

Use a fresh output path. No network or simulation run is needed.

```sh
python -B -m scripts.stop_room --output tmp/check-stop-room.json
python -B -m unittest scripts.test_stop_room scripts.test_technic_budget scripts.test_stop_cost
```
