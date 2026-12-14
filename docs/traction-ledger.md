# Which costs and weights belong to the climb?

**The four calipers belong to an older design.** The [climb model](contact-first-contract-2026-10-23.md) uses a traction drive that pulls line through a capstan. It borrowed the total weight of the winding design to compare motion. The code [passes that mass into a separate drive model](../scripts/contact_assisted_screen.py). It never selected the winding parts.

The old caliper price therefore cannot establish the cost of the climb. Compare two traction estimates below. The largest unresolved assumption we can examine next is the **9.483 kg of interfaces and supports** inherited in the second test. Keep the drive and power on the wearer. The 40 kg equipment trial and $2,000 project figure are historical comparisons. The design goal still covers 60 to 120 kg wearers with full-body adjustment at donning.

[Dashboard](http://127.0.0.1:8765/#carried) | [Dated inputs](../project/traction-inputs.json) | [Computed comparison](../project/traction-ledger.json) | [Old balance results](weight-study.md)

## What the old numbers mean

The [earlier comparison](r32-combined-caliper-envelope.md) assumed two drives with two calipers per disc. The [winding inventory](../work/n10-disconnect-package-v2/candidate.json) includes four at 2.49 kg each and two 25:1 gear units at 4.5 kg each. The [older loading study](carried-mass.md) and its balance exclusions still apply to their specific geometry and masses. Neither excludes a different drive.

[W.C. Branham lists the PFS47AF](https://www.wcbranham.com/brakes-caliper-disc/pneumatic-spring-applied-brakes/pfs47-series) at $677.28 each, checked 14 December 2026. Four would cost $2,709.12 in merchandise alone. This is one catalogue comparison. All 103 retained inventory rows lack prices in the archived model. We have no equivalent complete price for the traction design. The [paid ledger](../project/budget.json) records $416.29 even if the Flipsky items go unused. Staying within the old benchmark would leave **$1,583.71 for all further spending** including fabrication, review, delivery and taxes. No savings booked or purchases proposed.

## Reconcile the archive once

The [preattached comparison](climb-scope.md) sets aside four earlier entries totalling 4.600 kg from 66.743 kg. The following groups exhaust the remaining 103 entries. The right column describes treatment in the new calculation. Each excluded function still needs an explicit decision on its replacement or applicability.

| Older group | Rows | kg | Traction comparison |
|---|---:|---:|---|
| Motors, power, harness and line | 8 | 9.900 | Hold these estimates fixed |
| Gear units | 2 | 9.000 | Compare two family estimates |
| Calipers, discs, air hardware and gas | 15 | 16.523 | Use a separate brake estimate with release hardware open |
| Drums and traverse | 16 | 6.979 | Leave capstans and line handling open |
| Limiters | 2 | 4.960 | Test sensitivity to old amount |
| Interfaces and supports | 4 | 9.483 | Test sensitivity to old amount |
| Frame and mounts | 28 | 2.659 | Test sensitivity to old amount |
| Guides and articulation | 28 | 2.638 | Leave open |
| **Total** | **103** | **62.143** | **Actual carried mass unknown** |

## What fits on paper?

Each partial estimate uses 2.8 kg for the optional motor pair, 4.5 kg for power and electronics, 2 kg for the harness, and 0.6 kg for the full line inventory. The wearable interface is still provisional. The [earlier traction comparison](e04-brake-candidate.md) used two brake examples. The [Kendrion Classic Line table, page 4](https://www.kendrion.com/fileadmin/user_upload/Downloads/Brochures_and_Flyers/Industrial_Brakes/brochure-spring-applied-brake-classic-line-2019.11.pdf#page=4) gives 2.9 kg each for size 11. Those two examples account for another 5.8 kg.

The [original traction reference](stage-04c.md) motivates the PLE080 family. The [Neugart table](https://cdn.neugart.com/fileadmin/user_upload/Downloads/Catalog_Chapters/05_2026/PLE/PLE_2026_05_EN.pdf#page=3) and [stage breakdown](https://cdn.neugart.com/fileadmin/user_upload/Downloads/Catalog_Chapters/05_2025/PLE/PLE_05_2025_DE.pdf#page=3) give 2.6 to 2.7 kg per two-stage example. The [Mito table](https://www.nbmito.com/product/straight-tooth-series/plf-series-planetary-gearbox.html) includes both 16:1 and 25:1 in the two-stage family and gives 4.5 kg per PLF80 or PLF90. This explains why the heavier comparison can have the same mass as the old pair despite a different ratio. All three tables were checked 14 December 2026. Exact configurations, compatibility, installed weights and prices remain open.

| Two gearbox examples | Partial kg | Remaining to 40 kg | With old limiters, interfaces and frame | Difference from 40 kg |
|---|---:|---:|---:|---:|
| PLE080 family | 20.90 to 21.10 | 18.90 to 19.10 | 38.00 to 38.20 | 1.80 to 2.00 below |
| PLF80/90 family | 24.70 | 15.30 | 41.80 | 1.80 above |

The last two columns test adding the same 17.103 kg from the earlier estimates. Even the lighter case would exceed 40 kg if we also kept all 2.638 kg of guides and articulation. Those parts depend on the old geometry. No complete estimate follows from discarding them. Capstans, tail handling, release electronics, attachment, protection, contact equipment, restraint and site costs remain unresolved. The [older electrical comparisons](n10-electric-brake-comparator.md) used other assumptions about what remains connected. Treating every lighter unit as interchangeable would hide those differences.

## Does the distribution also matter?

Yes. As a separate stress test, assign only the motors, power, gears and brakes to the upper segment. They account for 18.30 to 18.50 kg or 22.10 kg. At a hypothetical 40 kg total the [previous equipment splits](carried-split.md) would leave the following room on that segment. A negative number already contradicts the proposed allocation. Positive space cannot establish that the remaining equipment fits.

| Share assigned lower | Upper allowance | PLE080 remaining | PLF80/90 remaining |
|---|---:|---:|---:|
| 40% | 24 kg | 5.50 to 5.70 kg | 1.90 kg |
| 45% | 22 kg | 3.50 to 3.70 kg | -0.10 kg |
| 50% | 20 kg | 1.50 to 1.70 kg | -2.10 kg |

Adding the old 4.96 kg limiter pair to the upper segment rules out the last two splits in both comparisons. These calculations check mass allocation alone. The old motion results used a different total. We cannot transfer their contact forces, balance results or clearances to either new case. No physical use has been evaluated.

**Next decision.** Trace the 9.483 kg group to its individual allowances. Compare which functions overlap with the new estimates and what still needs separate mass. Use that evidence to decide which mass distributions warrant a fresh virtual balance test.

```sh
python -B -m scripts.traction_ledger --output tmp/new-traction.json
python -B -m unittest scripts.test_traction_ledger scripts.test_carried_mass scripts.test_climb_scope
```
