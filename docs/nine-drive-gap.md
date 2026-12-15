# What the 120 kg replay leaves unanswered about the priced drive

**Keep the priced drive and battery out of the motion claim.** The short 120 kg model carried 30.51 kg. In both layouts and at both time steps the simulated drive stayed below the lowest moving test speed in the archived RS04 comparison. During the 12-second return the model also sent energy back toward the battery. The priced pack's response to that flow remains unknown.

[Four replays](../project/nine-row-heavy-motion.json) | [Comparison](../project/nine-drive-gap.json) | [Calculation](../scripts/nine_drive_gap.py) | [Earlier equipment comparison](joint-cost.md)

## What would a single power average miss?

The [virtual model](../project/nine-power.json) uses a 16:1 drive and a 9 Ah supply. The [priced comparison](../project/nine-power-inputs.json) uses a 9:1 integrated drive and a 5 Ah supply. The figures below describe the model's battery terminals across the pair of drives from 12 to 24 seconds. Both time steps give the same rounded energy figures in each row.

| Layout | Drawn | Sent back | Net drawn | Time flowing back | Peak reverse power |
| --- | ---: | ---: | ---: | ---: | ---: |
| Old | 437 J | 139 J | 298 J | 4.02 s | 53.42 W |
| Revised | 435 J | 139 J | 296 J | 4.02 s | 53.42 W |

Net draw conceals reverse flow totalling about a third of the return. Even averaging the reverse flow alone over all 12 seconds gives only 11.59 W. Each replay spent at least 2.20 seconds above that average in total. **Between 92.44 and 108.88 J** fell above that horizontal line. The line is a mathematical comparison. No rating for the priced battery is implied.

To reconstruct these bounds without an instantaneous power trace, take the positive magnitude of reverse flow, zero during draw. Call the reverse energy E, time flowing back T, peak P and whole-window average A. The energy below A, clipped to the trace, is at most A times T. It is at least E times A/P because the clipped power never falls below that fraction of each sample. Subtract both bounds from E to bracket the energy above A. Divide the lower bound by P minus A to bound the time above A from below. This counts separate intervals together.

## Which response is missing?

The [solver](../scripts/floor_return.py) recorded maximum absolute line speed across each whole trip. Using the same model radius gives an output speed ceiling of 36.58 rpm, including the descent. The [archived moving tests](../project/joint-inputs.json) list 50 and 100 rpm, with plotted curves starting at 90 rpm. The separate stall point covers zero speed. These references leave the moving interval unverified. They cannot establish failure at lower speeds either.

The next useful evidence is a signed response over this low-speed reversing cycle for the candidate drive and its supply. The missing drive losses and controls can change the power trace itself. Discharge figures do not establish reverse acceptance, and energy sent back at the terminals need not become stored energy. Keep compatibility and the priced return energy unknown until a matched model exists. Even a match would leave cooling, installed mass, contact behaviour and physical suitability open.

## Reproduce

Use the archived inputs and a fresh output path. No new simulation is required.

```shell
python -B -m scripts.nine_drive_gap --output tmp/drive-gap-repeat.json
python -B -m unittest scripts.test_nine_drive_gap
```
