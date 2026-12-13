# How much equipment mass can we substantiate?

**Only the 2.8 kg motor pair matches a separate entry in the original model.** That is a manufacturer estimate for the product family. No owned item has a recorded scale measurement. The [40 kg trial](contact-mass.md) varied a single number. If both motors were retained at their listed weight, the other **37.2 kg** would still need an explanation. This calculation gives no evidence that a 40 kg machine is achievable.

## Owned items · 13 December 2026

The [purchase record](cost-review.md) establishes variants and spending. The manufacturer pages below supply product weights where stated. All purchases remain optional.

| Ordered line | Paid, USD | Product specification | Evidence limit |
| --- | ---: | ---: | --- |
| [Two 63100 140KV motors](https://flipsky.net/products/flipsky-sensored-outrunner-brushless-dc-motor-battle-hardened-63100-140kv-170kv-190kv-5500w?variant=41739712659643), 8 mm round shafts, no pulleys | $205.50 | 2 × 1.4 kg | Family figure across several variants |
| [Dual 75100, aluminium PCB](https://flipsky.net/products/flipsky-dual-75100-with-aluminum-pcb-based-on-vesc-for-electric-skateboard-electric-scooter-ebike-speed-controller) | $154.80 | Unknown | No explicit net mass found. “Pro” remains unconfirmed. |
| [VX1 Pro](https://flipsky.net/products/2-4ghz-remote-vx1-pro-for-diy-electric-skateboard?variant=42461093298417), VESC6 / VESC75 | $34.00 | Unknown | No verified handheld and receiver weights |
| [Bluetooth module](https://flipsky.net/products/bluetooth-module-2-4g-wireless-based-upon-the-nrf51_vesc-project?variant=9586399838268), VESC6 / VESC75 | $21.99 | 3.5 g net | No separate model entry |

Three of five purchased units have explicit weight figures. They sum to **2.8035 kg** before unknowns. The precision comes from arithmetic. The shop's variant metadata lists a different weight field even for the motor and module. Exclude these fields across all four products because their relation to unpacked mass is unclear.

## Reconcile the models

The [historical 66.743 kg package](../work/n10-whole-package-decision-v1/summary.json) includes 2.8 kg of motors, about 4.2% of the virtual total. The [earlier mass model](../scripts/n03_package.py) assigns 0.8 kg to the controller with cooling and 1.2 kg collectively to wiring, sensors, contactors and remote. Neither allowance establishes an individual product weight. Adding the Bluetooth module separately could count it twice.

The [subledger](../project/mass-evidence.json) subtracts the same motor pair from each [equipment-only comparison](../work/contact-mass-v1/summary.json), leaving 63.943 kg outside the matched line in the original case. Lighter cases assume that pair only for comparison. These differences are neither spare capacity nor measured missing mass. The original model contains other estimates beyond this review. No total or centre of mass follows from the receipts.

**Next check if reuse matters.** Record the controller label and unpacked weight of each owned item, keeping detachable accessories separate. Note what was on the scale and its resolution. Replace only matching entries. Keep the other masses and their positions open until documented. No spending is needed for this review.

Run `python -B -m unittest scripts.test_mass_evidence` to check the local ledger against the purchase and simulation files. Supplier pages require a separate recheck.
