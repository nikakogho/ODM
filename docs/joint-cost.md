# A lighter drive comparison leaves little room for the rest

**Do not select hardware yet.** A pair of robot joints plus a battery lists for about $663. Including the same harness and limiter examples and a different rope stock length brings the partial project cost to $1,932.56. That leaves **$67.44** against the historical $2,000 figure before braking, cooling, controls, integration, protection and review. These costs are incomplete. The budget is a comparison, not a spending commitment.

[Compare prices](http://127.0.0.1:8765/#budget) · [Dated inputs](../project/joint-inputs.json) · [Calculated results](../project/joint-cost.json) · [Round trip](stance-return.md)

## Does it cover the simulated motion?

The [earlier inexpensive drives](geared-screen.md) have insufficient evidence at 120 kg. The [separate components](drive-prices.md) and [commercial devices](system-screen.md) already overshoot the historical budget. We compared the RobStride RS04 because it combines the motor, reduction and drive electronics with published thermal data. It is a robot joint. No lifting, braking or wearable capability is assumed.

| Wearer | Largest line torque per side | Highest absolute output speed | Simulated pack energy |
| --- | ---: | ---: | ---: |
| 60 kg | 12.71 Nm | 36.58 rpm | 0.34 Wh |
| 90 kg | 17.34 Nm | 36.58 rpm | 0.52 Wh |
| 120 kg | 21.93 Nm | 36.58 rpm | 0.75 Wh |

Both integration steps give the same rounded figures over the six 24-second adjusted runs with 30 kg of gear. The maxima are separate. Line torque uses the simulated tension difference and 0.03 m radius. It excludes losses and accelerating the drive. The energy figures belong to the simulated motor and pack. There was no substitution of actual components.

- The [manufacturer's table](https://github.com/RobStride/Product_Information/blob/943682897b11f7b89f1886e9abf81b0587ec679d/README.md) lists 35 and 40 Nm with different aluminium cooling plates. The smaller plate is 220 by 200 mm. Neither plate is included in our mass accounting.
- The [English manual, printed pages 9–12](https://github.com/RobStride/Product_Information/blob/943682897b11f7b89f1886e9abf81b0587ec679d/Product%20Literature/CAN2.0/RS04/RS04User%20Manual260713.pdf) lists a 40 Nm test at 100 rpm. The [later Chinese manual, pages 7–8](https://github.com/RobStride/Product_Information/blob/943682897b11f7b89f1886e9abf81b0587ec679d/%E4%BA%A7%E5%93%81%E8%B5%84%E6%96%99/CAN2.0/RS04/RS04%E4%BD%BF%E7%94%A8%E8%AF%B4%E6%98%8E%E4%B9%A6261023.pdf) says 50 rpm. Both give 50 rpm overload data and a separate stall table showing 28.5 Nm as rated. Their plotted speed curves start at 90 rpm. None documents the full reversing cycle below 37 rpm with the cooling available on a wearable. Stall torque alone cannot establish this duty.
- The [pack listing](https://www.bicyclemotorworks.com/product-page/juice-box-v-52v-5ah-molicel-p50b-lithium-li-ion-ebike-battery) describes a 52 V, 260 Wh e-bike pack. The joint is rated at 48 V. Nominal voltage lies within the English manual's 24–60 V interval, but the catalogue gives a different lower limit. The complete voltage excursion, power flow on descent, current limits in both directions, controls and compatibility remain unresolved. Inferring repeat count from the existing simulation would mix two systems.

## Same carried inventory, different purchase quantities

The manufacturer lists CNY 1,199 per module. At the [14 December 2026 ECB rates](https://www.ecb.europa.eu/stats/exchange/eurofxref/shared/pdf/2026/12/20261214.pdf) the pair comes to $358.34. One pack adds $304.99. Retain [one EXPERT M/L example and two limiter allowances](drive-prices.md) at $319.99 and $258. These do not establish adjustment across the population or a working disconnect. The figures below include $416.29 already paid exactly once in the project column.

| Stock scenario | Rope USD | Listed new USD | Project USD | Room vs $2,000 |
| --- | ---: | ---: | ---: | ---: |
| Two 150 ft lengths | 419.90 | 1,661.22 | 2,077.51 | −77.51 |
| One 200 ft length, regular | 274.95 | 1,516.27 | 1,932.56 | 67.44 |
| One 200 ft length, sale | 219.96 | 1,461.28 | 1,877.57 | 122.43 |

The [previous calculation](line-inventory.md) charged two packages because 150 ft falls short of the 50 m in the model. [Petzl](https://www.petzl.com/US/en/Professional/Ropes/AXIS-11-mm?sfdcIFrameOrigin=null) also lists a 200 ft version. [OmniProGear](https://www.omniprogear.com/Petzl-Axis-p/pr074aa06.htm) displays both prices for R074AA06. This is a quantity comparison only. It assumes 60.96 m of stock can cover the same 50 m. No allowance for specific terminations, site layout or extra line is verified. The sale, availability, freight and taxes are uncertain.

**What would have to change?** Even setting aside the entire limiter price in the sale case leaves $380.43 for those functions and all gaps. The earlier $727.10 brake pair alone would exceed that by $346.67. This single listing is neither a market minimum nor a matched part. The next decision is whether a documented alternative can cover the stopping and holding duties within a defensible cost and mass. Keep these functions in scope even if their implementation changes.

## Weight remains uncertain

After removing the old 2.5 kg power placeholder, the retained mass is 16.62934 kg. That includes 50 m of line, one harness, frame, rollers, electronics and both limiter allowances. At the low end of the stated 1.42 ± 0.02 kg per joint and a pack weighing over 3 lb, the partial inventory exceeds **20.79 kg**. Using nominal joints and keeping the old 2.5 kg allowance instead gives **21.97 kg**. Neither is an installed weight or an upper bound. The earlier 30 kg motion assumption stays unchanged.

All comparisons are virtual. No equipment was ordered and the results do not authorise human use.

## Reproduce

The calculation uses tracked inputs. Write to a fresh path.

```sh
python -B -m scripts.joint_cost --output tmp/check-joint-cost.json
python -B -m unittest scripts.test_joint_cost scripts.test_stance_return scripts.test_line_inventory
```
