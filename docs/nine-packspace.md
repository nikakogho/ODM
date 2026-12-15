# How optimistic is 4.24 litres of line storage?

**Three bag labels give comparison volumes of 11.64 to 17.02 litres at the peak of the same virtual trip.** That is 2.75 to 4.02 times the nominal cylinder volume. The labels describe bag capacity. They do not measure the volume the project's particular line would occupy or establish a minimum space requirement.

[Manufacturer inputs](../project/nine-packspace-inputs.json) | [Calculated comparisons](../project/nine-packspace.json) | [Original cylinders](nine-volume.md) | [Earlier side blocks](nine-reserve.md)

## What the labels measure

We checked three manufacturer tables on 15 December 2026. Each states a bag volume and a corresponding length of nominal 11 mm rope. We divided that volume by the volume of a circular 11 mm cylinder of the stated length. At the same nominal diameter, applying this factor to the original storage estimate is equivalent to multiplying the length outside the active spans by the catalogue litres per metre.

| Example | Bag label | Listed length | Line cylinder | Ratio | Project comparison with 50 m carried |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Petzl BUCKET 15](https://www.petzl.com/us/en/professional/products/rope-bags/bucket-15/BUCKET-15_PRO_a2m5I000000TNJSQA4.html) | 15 L | 45 m | 4.28 L | 3.51 | 14.53 to 14.87 L |
| [Petzl BUCKET 30](https://www.petzl.com/us/en/professional/products/rope-bags/bucket-30/BUCKET-30_PRO_a2m5I000000TNJXQA4.html) | 30 L | 115 m | 10.93 L | 2.75 | 11.37 to 11.64 L |
| [CMC Rope Bag #2 black, 430205](https://cmcpro.com/rope-bags-black) | 29 L | 76 m | 7.22 L | 4.02 | 16.63 to 17.02 L |

The first example is closest in length to the model's largest remainder of 44.60 m. The two Petzl ratios differ even within one family. Petzl describes an exterior pocket and interior loops without specifying other contents during the capacity comparison. [CMC's indexed catalogue](https://www.cmcpro.com/equipment/rope-bags/) describes new rope packed to the base of the closure. Its two diameter entries are alternatives. We used the published metric figures, which include rounding.

## What changes in the model?

The [four symmetric returns](nine-line-cost.md) used a short body at 60 and 120 kg with 30.51 kg of equipment. The 4.14 to 4.24 L estimate already includes both sides. Each factor applies once to that combined remainder. At the smallest factor, even the 40 m inventory comparison reaches 9.03 L, more than the 8.05 L occupied by the nine equipment boxes. Those boxes provide no known free space.

Keep 4.24 L as the idealized control and show sensitivity to larger volumes. The capacities leave the packing method, usable interior space, routing and compressed shape unresolved. Some of the remainder may run outside storage. Dividing nominal cylinder volume by bag capacity cannot identify actual packing efficiency. None of these comparisons validates an installed shape, loaded motion or human use.

## Cost of one whole example

For a separate price comparison we added each item once to the [regular 50 m subtotal](nine-line-cost.md) of $2,069.05 additional plus $416.29 already paid. Each example substitutes for the unpriced storage line alone. We assigned no extra price for the rope already counted. A single catalogue item does not represent two installed containers.

| Example | Listed empty mass | Listed USD | Additional | Including paid | Room to $3,000 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Petzl 15 | 0.465 kg | $64.95 | $2,134.00 | $2,550.29 | $449.71 |
| Petzl 30 | 0.735 kg | $84.95 | $2,154.00 | $2,570.29 | $429.71 |
| CMC #2 | Unresolved | $124.00 | $2,193.05 | $2,609.34 | $390.66 |

The [indexed CMC price](https://www.cmcpro.com/equipment/rope-bags-black/) is historical. Its tables give 369 or 372 g, while an [older sheet](https://www.cmcpro.com/wp-content/uploads/2016/01/RopeBags_ProductSheet.pdf#page=1) gives 520 g under the same item number. We left that mass open. Installed mass remains unknown for every example. All three partial totals exceed $2,000 before harness, structure, cooling, protection, integration, review, tax and delivery. No purchase is proposed.

## Reproduce

Run from the repository root using a fresh output file. These are offline checks of the published inputs.

```shell
python -B -m scripts.nine_packspace --output tmp/packspace-repeat.json
python -B -m unittest scripts.test_nine_packspace scripts.test_nine_volume
```
