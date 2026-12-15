# Can lower drive losses reverse the net energy flow?

**Yes, in the energy calculation.** At unchanged mechanical output, cutting total drive losses by 20% would turn the revised 60 kg return from a net draw of about 53 J into a net return of about 40 J. The 120 kg model would still draw about 94 J. A 40% reduction would flip both. We have no matching loss data for the priced drive.

[Eight calculations](../project/nine-loss-cross.json) | [Energy audit](../scripts/nine_loss_cross.py) | [Virtual returns](nine-row-motion.md) | [Power flowing both ways](nine-drive-gap.md)

## One movement, three loss assumptions

Each short virtual body carries 30.51 kg of gear. We compare both layouts and both time steps from 12 to 24 seconds, including the final hold. Positive values mean net energy drawn from the battery terminals. Negative values mean net energy sent back. Values below are rounded to whole joules, which agree across time steps. The last column is the percentage reduction in total drive losses that would bring net terminal energy to zero.

| Wearer | Layout | Original | 20% less loss | 40% less loss | Break-even reduction |
| --- | --- | ---: | ---: | ---: | ---: |
| 60 kg | Old | +52 J | -40 J | -133 J | 11.33% |
| 60 kg | Revised | +53 J | -40 J | -132 J | 11.40 to 11.43% |
| 120 kg | Old | +298 J | +96 J | -105 J | 29.54% |
| 120 kg | Revised | +296 J | +94 J | -107 J | 29.39% |

In the revised 120 kg run at 0.25 ms steps, the returning load delivered 710.50 J of mechanical energy to the simulated drives. The motors, controllers and transmissions lost 1,006.21 J. The difference came from the supply. That 295.71 J net draw includes **both** the 434.74 J drawn and 139.04 J sent back during separate portions of the return.

## What changes the decision?

Keep the mechanical work and electrical response separate when comparing drives. The observed 139 J of reverse flow applies to the original model. Neither that number nor the net draw sets an acceptance limit for another supply. Even a zero net value can hide flow in both directions. Compare candidates against the signed work and holding periods, and keep compatibility unknown wherever speed, torque, loss or reverse power data are missing.

The [solver](../scripts/floor_return.py) accounts for net terminal energy as signed differential work plus the change in rotor energy plus total drive losses. We subtract the ascent ledger from the full trip for each term. The rotor change is smaller than 0.000001 J in every case and remains in the calculation. Battery internal losses are accounted for separately. Dividing net terminal draw by total drive losses gives the break-even reduction.

The 20% and 40% cases are arithmetic sensitivities. They hold work and rotor energy change fixed and scale only total drive losses. They predict neither a new trajectory nor instantaneous power, stored charge or an attainable efficiency.

## Reproduce

The audit checks the recording hashes against the [60 kg](../project/nine-row-motion.json) and [120 kg](../project/nine-row-heavy-motion.json) reports. Use the two matched recording folders from the [reproduction steps](nine-row-motion.md#reproduce) and a new output path.

```shell
python -B -m scripts.nine_loss_cross --light tmp/row-repeat --heavy tmp/heavy-repeat --output tmp/loss-repeat.json
python -B -m unittest scripts.test_nine_loss_cross
```
