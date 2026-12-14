# Where did the 9.483 kg come from?

**Two separate estimates were added together.** The old winding inventory kept 1.500 kg for supports and added 7.983 kg for a pair of bare disconnects. The arithmetic checks out. The older allowance originally included disconnects too, and no record isolates how much it assigned to them. There is no defensible weight saving to book.

[Comparison data](../project/traction-support.json) | [Drive estimates](traction-ledger.md) | [New motion study](traction-motion.md)

## Trace the names across both inventories

The [early allocation](../scripts/n02_feasibility.py) grouped disconnects and bearings at 1.5 kg. The [first itemised estimate](../scripts/n03_package.py) split it into two 0.75 kg allowances. Both remained estimates in the [105-entry inventory](../work/n10-air-package-screen-v2/candidate.json).

The [later accounting code](../work/n10_disconnect_package_candidate.py) renamed each old row to an interface support and reused its original name for a new catalogue comparison. Matching names alone would lose the retained allowances. The [archived comparison](../simulation/configs/n10-ogura-disconnect-comparator.json) gives 8.8 lb per unit, or 3.991612856 kg after conversion. Reversing the rename and removing just those two new comparisons recovers every original mass in the [107-entry inventory](../work/n10-disconnect-package-v2/candidate.json).

| Original function per side | Original kg | Retained kg | Added kg |
|---|---:|---:|---:|
| Left combined allowance | 0.750 | 0.750 | 3.992 |
| Right combined allowance | 0.750 | 0.750 | 3.992 |
| **Total before rounding** | **1.500** | **1.500** | **7.983** |

The [older sensitivity check](n10-disconnect-hardware-screen.md) considered both retaining and replacing the original allowance. The [traction model](e04-brake-candidate.md) groups these functions differently. Neither amount gives the installed mass of the traction interfaces.

## Does the distinction change the 40 kg comparison?

We kept the [previous estimates](traction-ledger.md) for the frame, limiters, drive, power, harness and lines. We also restored the separate 0.8 kg traction and tail roller allowance from the early model. It is a stress assumption. We did not import a storage spool or stack the old guide group on top of that allowance.

The values below are kilograms remaining before reaching the historical 40 kg equipment comparison. The first column of numbers must cover **all** interfaces and unfinished functions. The last two test alternate treatments of the old entries.

| Gear family | Before interfaces | Count 7.983 kg | Count 9.483 kg |
|---|---:|---:|---:|
| PLE080 | 10.48 to 10.68 | 2.50 to 2.70 | 1.00 to 1.20 |
| PLF80/90 | 6.88 | -1.10 | -2.60 |

Even setting aside the entire 1.5 kg does not change which partial estimates exceed 40 kg. A positive remainder still has to cover the missing items, including capstans, further line handling, supports, electrical release, attachment and contact equipment. We have no installed total or complete price.

## Which distributions should we test?

Assume motors, power, brakes, gear units and the earlier limiter pair all move with the upper body. At 40 kg of equipment, assigning 40% to the lower segment leaves **0.54 to 0.74 kg** on the upper segment in the lighter example. The heavier example is already 3.06 kg over its upper allocation. Adding the 7.983 kg pair to the upper segment breaks every tested allocation in both examples, even before the support allowance.

The [motion study](traction-motion.md) therefore tests 40% as the only one of the earlier 40%, 45% and 50% splits with any upper capacity left in this comparison. It also tests 50% as a deliberately optimistic sensitivity control because [the prior heavier simulation](carried-split.md) was sensitive to it. Neither represents a complete parts layout. Equipment mass stays separate from the wearer and nothing is moved to a fixed site to make the numbers work.

```sh
python -B -m scripts.traction_support --output tmp/new-support.json
python -B -m unittest scripts.test_traction_support
```
