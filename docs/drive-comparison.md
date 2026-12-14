# Can we carry less than 30 kg?

**The current layout needs a redesign to reach 30 kg.** Even before we count mounts, the upper body has 23.26 to 23.46 kg assigned. Its share of a 30 kg trial would be 18 kg. The model would have to move or remove at least **5.26 to 5.46 kg** above the hips, then still fit everything else. A change to the 60% upper share would require a new balance study.

[Interactive comparison](http://127.0.0.1:8765/#carried) | [JLaser footage](reference-weight.md) | [Dated inputs](../project/drive-inputs.json) | [Calculated results](../project/drive-comparison.json)

## Where the 16 kg comes from

The two gear units account for 5.20 to 5.40 kg, the two brakes for 5.80 kg and the two historical limiters for 4.96 kg. All three are [catalogue comparisons](traction-ledger.md). The [limiter listing](https://www.dfrobot.com/product-1771.html) confirms 2.48 kg and $129 each. Its friction mechanism re-engages after overload. The [prior review](r31-market-screen-2026-09-16.md) explains why this leaves the commanded disconnect unresolved.

The current comparison also counts 7.30 kg for motors, power and electronics, 2 kg for the harness and 0.60 kg for the entire line inventory. Add the historical frame and roller allowances of [2.659 and 0.8 kg](traction-support.md) as a sensitivity check. This leaves the following room for **all three groups combined**, before the unfinished functions.

| Trial | Space for the three groups | After counting the current 15.96 to 16.16 kg |
|---|---:|---:|
| 20 kg | 6.64 kg | 9.32 to 9.52 kg over |
| 30 kg | 16.64 kg | 0.48 to 0.68 kg left |
| 40 kg | 26.64 kg | 10.48 to 10.68 kg left |

The frame and roller check leaves out interfaces, disconnects, remaining rope handling, monitoring, guards and the full installed attachment system. The 2 kg harness remains an allowance. Moving weight down the body cannot solve a deficit in total mass.

## What integrated products change

We compared two battery-powered commercial ascenders against the separate parts on mass and listed merchandise alone. Both comparisons count two units because the model has two channels. That is an accounting convention. There is no evidence for operating them together on a wearable rig.

| Partial equipment | Powered pair | With harness, no line carried | With harness, all 40 m charged | Listed price for two |
|---|---:|---:|---:|---:|
| Separate parts | 23.26 to 23.46 kg | 25.26 to 25.46 kg | 25.86 to 26.06 kg | Unknown |
| ICX | 16.20 kg | 18.20 kg | 21.48 kg | $16,305.88 |
| ACX | 27.40 kg | 29.40 kg | 32.68 kg | $38,924.68 |

The powered pair counts the motor, battery and drive electronics once. The commercial manuals give whole-unit weights including batteries. We cannot isolate the weight of their gear, brake or overload functions. Their enclosures and rope handling are included in the product weights. The separate parts lack a comparable enclosure and complete rope handling. This table excludes external frames and rollers, additional controls, independent restraint and site equipment. We have no evidence matching either product to the model's [fault response](e04-brake-candidate.md), load sharing, geometry or mounting. The difference between columns cannot be booked as a saving.

- [ICX manual, page 72](https://timbershop.ch/wp-content/uploads/Skylotec_ICX_Manual_Master_Rev2_v4.pdf#page=72) gives 8.1 kg with BLi200. [Hanes Supply POA-030](https://www.hanessupply.com/skylotec-poa-030) lists a kit at $8,152.94.
- [ACX manual, page 72](https://cdn.ccbsafety.com/downloads/MAT-BA-0302-09_Skylotec_ACX_Manual_ENG_9-2024_v4.pdf#page=72) gives 13.7 kg with battery. [Columbia Safety POA-001](https://www.colsafety.com/skylotec-actsafe-acx-power-ascender) lists $19,462.34. The exact package contents and availability are unverified.
- The [historical line allowance](../scripts/n03_package.py) covers 20 m per side at 15 g/m. The commercial manuals call for approved 11 mm ropes. We used the [Petzl AXIS 11 mm](https://www.petzl.com/US/en/Operators/Ropes/AXIS-11-mm) value of 82 g/m solely to test mass sensitivity. Compatibility is unverified. The two columns bound how much inventory we charge to the wearer. They do not describe a deployed line or its forces.

These are 14 December 2026 price observations. Add [$416.29 already spent](../project/budget.json) to give $16,722.17 or $39,340.97 before other costs. Both exceed the historical $2,000 comparison. For the separate design, only the $258 limiter pair is priced here. No complete price, purchase or savings follow.

## Could we just move some weight down?

We checked all 128 ways to distribute seven groups from the [refined layout](../project/packed-layout.json) between the two segments, keeping each left and right pair together. In the 30 kg trial we charged the 2.60 kg harness and line allowance to the 12 kg lower share. We optimistically left out the frame, rollers and all other unassigned equipment. Exactly **29** splits fit both mass estimates. All 29 split the mechanical parts between body segments. We have no evidence that such a connection could work across a moving joint.

Even moving the battery, controller and other electrical equipment down together leaves **18.76 to 18.96 kg** in motors, gear units, brakes and limiters. This exceeds both the 18 kg upper allowance and the 9.4 kg remaining below. No geometry search can rescue an intact group under those assumptions. The 60/40 allocation is a model choice.

## What to test next

At 30 kg the gear weighs half as much as a 60 kg wearer and a quarter as much as a 120 kg wearer. With the existing upper boxes, even the most generous 30 kg split assigns at least 77.53% to 78.20% above the hips, depending on gearbox mass. The [earlier motion comparison](approach-range.md) used a different split and 40 kg throughout.

**Next, hold the upper layout at 24 kg and test 6 kg below instead of 16 kg.** This removes 10 kg of unassigned lower mass in the virtual model. It keeps every upper box in place. Compare equilibrium with the 40 kg control before running motion. The test cannot show that the missing functions fit in the remaining mass. No lighter configuration has passed the balance or motion checks. This is an unoccupied accounting comparison.

## Reproduce

```sh
python -B -m scripts.drive_comparison --output tmp/drive.json
python -B -m unittest scripts.test_drive_comparison desk.test_server
```
