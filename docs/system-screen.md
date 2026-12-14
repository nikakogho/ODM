# Which project decisions are worth pursuing?

**Pause the eleven-box layout search.** The [movement replay](slide-ranges.md) caught hand or arm conflicts on every selected shape. It gives us a useful rejection test for the next layout. More precise placement of these particular boxes would still leave us without a complete weight or price.

The goal remains a low-cost, adjustable full-body system for 60–120 kg wearers with drive and power carried by the wearer. The [half-metre climb](approach-range.md) worked with an idealised centred load at seven sampled weights. The [more explicit layout](loaded-study.md) lost one wall contact during startup. No version combines full fit, a complete inventory and successful motion. Descent, interruption, protection, recovery and independent review remain open. All studies are virtual and unoccupied.

[Dashboard](http://127.0.0.1:8765/#overview) · [Inputs](../project/system-inputs.json) · [Results](../project/system-screen.json) · [Earlier drive inputs](../project/drive-inputs.json)

## Same accounting for four drive comparisons

Count two powered units including batteries, one harness and 40 m of the same rope. The final mass column adds the earlier 3.45934 kg frame and roller allowance to each as a sensitivity check. Some functions may already be inside commercial housings. None of these figures is a measured rig weight.

| Comparison | Powered pair kg | With harness and rope kg | Also counting frame and rollers kg | Listed new USD | Including paid USD |
|---|---:|---:|---:|---:|---:|
| Separate parts | 23.26–23.46 | 28.48–28.82 | 31.93–32.27 | 1,047.90 | 1,464.19 |
| ACE-51 | 8.91 | 14.13–14.27 | 17.58–17.72 | 5,789.90 | 6,206.19 |
| ICX | 16.20 | 21.42–21.56 | 24.87–25.01 | 17,095.78 | 17,512.07 |
| ACX | 27.40 | 32.62–32.76 | 36.07–36.21 | 39,714.58 | 40,130.87 |

**The price columns have different gaps.** For separate parts they cover only one example harness, one stock rope and two [limiter examples](https://www.dfrobot.com/product-1771.html). The [earlier study](drive-comparison.md) explains why those do not resolve the disconnect function. The integrated rows use listed package prices with the same harness and rope. ACE-51 batteries are counted in mass but unpriced. The [paid $416.29](../project/budget.json) stays in every project subtotal regardless of reuse. No change to actual spending. Installation, missing controls and protection, site equipment, verification, delivery and taxes are unresolved.

Two accounting choices change the conclusion.

- With no rope weight charged to the wearer, the separate comparison including frame and rollers is 28.65–28.99 kg. Counting all 40 m adds 3.28 kg. The earlier [estimate](reference-weight.md) used only 0.60 kg. These extremes test inventory accounting. Neither simulates a deployed rope or establishes that 30 kg is a requirement.
- The old $2,000 comparison leaves $793.81 after the earlier purchase, harness and rope. Two limiter examples leave **$535.81** for everything else. Even if all that money went to the two gearboxes and two brakes, they could average about $133.95 per item. This test applies only to this basket.

## How many harnesses would we have to pay for?

The [AVAO International](https://www.petzl.com/US/en/Professional/Harnesses/AVAO-International-Version) stature intervals match the earlier [European height study](harness-height.md) exactly. The script checks all six endpoints before reusing the survey counts. We transfer only height exclusions. We retain the International prices and weights. Buying interchangeable sizes for one shared drive is an option. Only one harness contributes to carried weight.

| Best sizes by height | Outside chart among 5,428 | Separate parts plus paid USD |
|---|---:|---:|
| 1 alone | 1,346 | 1,464.19 |
| 0 and 2 | 403 | 2,044.14 |
| All three | 403 | 2,624.09 |

No combination covers even this military sample by height. Heights inside a chart do not establish fit. Keep base size separate from adjustments made when putting the system on. One could also price one harness per individual rather than a shared set.

## Why keep the lightest example?

[ASAT](https://www.asatsafe.com/en/index.php?c=article&id=601&pid=) lists a bare mass of 3.5 kg, a rated working load of 100 kg and a separate limit of 150 kg. [Skyward](https://skyward.supplies/asat-ace-51-power-ascender) lists $2,500 each before batteries and names an 8 Ah option. [Bosch](https://www.bosch-professional.com/qa/en/products/procore18v-8-0ah-1600A016GK) gives 0.955 kg for an example pack. The pair is a mass benchmark only. We cannot add ratings, assume shared load, infer suitability at 120 kg or substitute these products in the existing simulation. [JLaser's gear weight](reference-weight.md) remains unknown.

Catalogue observations on 14 December 2026 use one AVAO International at $579.95 and 1.935, 1.975 or 2.075 kg. One white [AXIS 11 mm R074AA00](https://www.petzl.com/US/en/Professional/Ropes/AXIS-11-mm-%28length-in-feet%29) stock length of 150 ft lists at $209.95. We charge the whole price and count only 40 m at 82 g/m. These are comparison prices with no destination assumed. For ICX and ACX see the [manuals and listings](drive-comparison.md).

## Next decision

Cost & sourcing owns the comparison. Price the missing paired gear and brake costs, compare a lower-cost harness and seek a cheaper integrated reference. Stop each price check when a partial basket alone exceeds the historical benchmark or the missing evidence is explicit. Keep missing functions visible. Resume layout work only for a credible mass, cost and dimension estimate. Test recorded movement before a timed climb with the same load.

```sh
python -B -m scripts.system_screen --output tmp/system-check.json
python -B -m unittest scripts.test_system_screen desk.test_server
```
