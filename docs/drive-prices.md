# Will a cheaper harness fix the cost?

**No, for these listings.** After the $416.29 already spent, the three component pairs and one rope bring the subtotal to **$2,091.32 before a harness**. The historical $2,000 figure is a comparison. We have no complete cost or minimum market price. Stop refining the layout around these particular examples.

[Budget comparison](http://127.0.0.1:8765/#budget) · [Dated inputs](../project/price-inputs.json) · [Calculated prices](../project/drive-prices.json) · [Earlier weights](system-screen.md)

[Compare the same inventory by mass and price](basket-limits.md) to see how much is left for replacement parts, battery cells and missing costs.

## What changed

On 14 December 2026 we added two missing price comparisons to the [separate drive](drive-comparison.md). Assume reuse of the optional Flipsky purchase with no new motor or controller charge. The examples test price sensitivity only. There is no selection, order or evidence of suitability for carrying people.

| Additional merchandise | Quantity and price | Subtotal USD |
|---|---|---:|
| [DFRobot limiter](https://www.dfrobot.com/product-1771.html) | 2 at $129 | 258.00 |
| [Neugart PLE080-016](https://www.ebay.com/itm/257537735694) | 2 at the same $239.99 open-box listing | 479.98 |
| [Binder 77 60011A00](https://www.mt24.com/elektrotechnik/weitere-elektrokomponenten/elektrische-baugruppen/federdruckbremse-77-60011a00.html) | 2 used at €336 net | 727.10 |
| [AXIS stock rope](https://www.petzl.com/US/en/Professional/Ropes/AXIS-11-mm-%28length-in-feet%29) | 1 at $209.95 | 209.95 |
| **New items before harness** | | **1,675.03** |

The brake listing showed two used items. We converted the pair once using the [11 December ECB reference](https://www.ecb.europa.eu/stats/exchange/eurofxref/shared/pdf/2026/12/20261211.pdf) of $1.0820 per euro. The [service brake table on page 4](https://www.kendrion.com/fileadmin/user_upload/Downloads/Brochures_and_Flyers/Industrial_Brakes/brochure-spring-applied-brake-classic-line-2019.11.pdf#page=4) identifies the family and size. Exact configuration, condition and compatibility are unresolved. The gearbox pair extrapolates one listing. We have no confirmation of a second at that price. These listings do not establish installed weights. The battery, remaining line handling, supports, controls, protection, assessment, fabrication, freight and taxes are still open.

## Separate new spending from the project subtotal

The [EXPERT 3D Standard listing](https://singingrock-usa.com/activities/singing-rock-expert-3d-harness-ntn18413.html) gives $319.99 in each size, $259.96 below the [AVAO International](https://www.petzl.com/US/en/Professional/Harnesses/AVAO-International-Version). The [EXPERT chart](https://es.singingrock.com/data/downloads/katalogove_listy/kl_w0078d_expert_3d_standard_en.pdf) matches the intervals used in the [height study](harness-height.md). Choose the best group by height at each stock count and charge for the drive only once.

| Example stock | Heights outside the chart out of 5,428 | Listed new USD | Including prior spending USD |
|---|---:|---:|---:|
| One AVAO | 1,346 | 2,254.98 | 2,671.27 |
| One EXPERT | 1,395 | 1,995.02 | 2,411.31 |
| Two EXPERT | 403 | 2,315.01 | 2,731.30 |
| Three EXPERT | 11 | 2,635.00 | 3,051.29 |

Only one harness is worn at a time. The survey covers 60–120 kg people. Height alone cannot establish fit or adjustment. One EXPERT leaves $315.79 for the brakes and **everything else** after the earlier purchase, rope, gearboxes and limiters. Even excluding the entire limiter price from this subtotal leaves a $153.31 overrun with the brake examples.

A cheaper [unbranded powered ascender listing](https://www.ebay.com/itm/147499438559) showed $1,099 or $1,044.05 with a coupon. Even granting that discount twice gives $2,088.10 for the pair alone. The exact variant, battery inclusion, weight, function and eligibility for that discount are unknown. We excluded this listing from mass and motion comparisons.

## Do the left and right sides actually move differently?

The newer [four-contact comparison](equal-motion.md) found a 24 to 32 mm travel difference in sideways runs. Enforcing equal travel changed the motion and kept both drives in the model.

We [checked the recorded travel](../project/shared-travel.json) in nine [earlier straight simulations](span-motion.md). Seven wearer masses used a 0.5 ms integration step. The 60 and 120 kg models also ran at 0.25 ms. All used the older 66.743 kg equipment assumption. The script checks the archived trajectory hashes, retains the second initial sample and compares 4,755 readings. These runs used separate drives.

For each side subtract the recorded paid length from its initial length. The average travel at each instant minimises the larger absolute error of reproducing both with one value. That error is half the left–right difference. The largest recorded difference was **0.000576 mm** rounded, in the finer 120 kg case. The finer run showed a larger difference than the coarser one. This measures near symmetry of the model, with no physical precision claim.

We did not simulate a shared drive. Off-centre movement, unequal loading, independent control, interruptions and recovery remain unresolved. No component or saving can be removed from the estimate on this evidence. The [turn comparison](turn-travel.md) checks a mirrored control and varies the assumed virtual endpoints. Equal movement leaves a median peak error of 43.1 mm per side in the matched windows.

## Reproduce

Use fresh output paths. Rebuilding travel requires the local trace files from [the archived study](span-replay.md). Its tests check the published trace identifiers even without those files.

```sh
python -B -m scripts.drive_prices --output tmp/prices.json
python -B -m scripts.shared_travel --output tmp/travel.json
python -B -m unittest scripts.test_drive_prices scripts.test_shared_travel desk.test_server
```
