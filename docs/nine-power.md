# The returning model sends power back toward the battery

**All six virtual trips needed power to flow both ways.** The model drew more energy than it returned during each descent. Looking only at the total hid several seconds of reverse current. The priced equipment still lacks a matched response for that part of the trip.

[Dashboard](http://127.0.0.1:8765/#overview) | [Published inputs](../project/nine-power-inputs.json) | [Six results](../project/nine-power.json) | [Earlier returns](nine-expand.md)

## What changed

We [replayed](../scripts/nine_power_cases.py) the revised return on the same three body models. Each carries an assumed 30 kg in addition to the wearer. We recorded current, voltage and power at the simulated battery terminals on every step. The original saved motion samples, ascent checks, final pause and trip statistics matched. This was an observation of the existing Flipsky model. No priced component was substituted.

The table covers the return from 12 to 24 seconds. Time counts all steps when power flowed toward the battery. Energy in either direction is measured at the terminals. Resistive losses mean that energy sent back is not the amount stored.

| Wearer and shape | Step | Time flowing back | Peak reverse power | Drawn on return | Sent back |
| --- | ---: | ---: | ---: | ---: | ---: |
| 60 kg, tall | 0.25 ms | 4.8028 s | 38.05 W | 168.85 J | 116.31 J |
| 60 kg, tall | 0.50 ms | 4.8030 s | 38.05 W | 168.84 J | 116.31 J |
| 90 kg, middle | 0.25 ms | 4.4757 s | 48.82 W | 277.21 J | 140.20 J |
| 90 kg, middle | 0.50 ms | 4.4760 s | 48.82 W | 277.19 J | 140.20 J |
| 120 kg, short | 0.25 ms | 4.0297 s | 53.39 W | 433.96 J | 139.24 J |
| 120 kg, short | 0.50 ms | 4.0295 s | 53.39 W | 433.55 J | 139.24 J |

No reverse steps appeared in the first 12 seconds. Even counting only reverse flow above 1 W, every trip had at least 3.9 seconds of it. The [audit](../scripts/nine_power.py) checks the difference of the two energy totals against the signed electrical work and adds simulated battery losses to reproduce the pack energy ledger.

## Why the priced rig has no equivalent replay yet

| Quantity | Moving simulation | Priced comparison |
| --- | --- | --- |
| Motor and reduction | Flipsky 63100 model, 16 to 1 | RS04 integrated actuator, 9 to 1 |
| Control | Current commands and model losses, sampled every 5 ms | Integrated field-oriented control. Equivalent response and loss data for this motion remain missing. |
| Battery | 14 series groups with two cells in parallel, 9 Ah | 14 cells in series, 5 Ah, 52 V nominal |
| Output current | 90 A model limit | 40 A continuous and 60 A maximum listed. Maximum duration unspecified in the listing. |
| Reverse current | 9 A model limit | Acceptance through the output connection during descent remains unknown. |

The [RobStride comparison table](https://github.com/RobStride/Product_Information/blob/943682897b11f7b89f1886e9abf81b0587ec679d/README.md) gives ratings with different cooling plates. The [earlier manual review](joint-cost.md) found no equivalent reversing cycle in this speed range. The [battery listing](https://www.bicyclemotorworks.com/product-page/juice-box-v-52v-5ah-molicel-p50b-lithium-li-ion-ebike-battery) identifies the pack and output figures. We found no corresponding reverse-current limit there. A separate charging specification would not establish this behaviour.

The model's peak battery current was about 6.32 A, while the peak motor phase current was 22.13 A. These are different quantities. Neither establishes a current requirement for the priced drive. We cannot infer compatibility, runtime or number of climbs from these replays.

## Can we remove 0.8 kg because the drive has its own controller?

The [old inventory](../scripts/n03_package.py) groups controller **and cooling** in one 0.8 kg allowance. Another 1.2 kg covers wiring, sensors and other electrical items. We traced both to the [current ledger](nine-ledger.md). The controller portion could overlap. We do not know the split or the replacement cooling mass. No savings are credited.

The table uses the heaviest frame, the 2.5 kg battery allowance, the replacement drive masses and one 1.725 kg reference harness. The final two columns deliberately remove the whole 0.8 kg to test the most optimistic possible saving from that line alone.

| Brake pair | Overall room today | Overall if all removed | Upper segment if all removed |
| --- | ---: | ---: | ---: |
| 7.00 kg catalogue | 0.58 kg left | 1.38 kg left | 1.00 kg left |
| 8.46 kg parts | 0.88 kg over | 0.08 kg over | 0.46 kg over |
| 8.56 kg parts | 0.98 kg over | 0.18 kg over | 0.56 kg over |

Both [parts estimates](nine-weights.md) still exceed the upper allocation across all nine drawings. The installed weights, harness adjustment, cooling, costs and human suitability remain unverified.

## Next decision

Check how the heavier brake estimates change balance when the upper equipment mass increases. Keep the old 30 kg result as the control. Do not silently subtract controller or battery weight to compensate. Carry the priced equipment's unknown response forward separately.

## Reproduce

Use the motion study dependencies and new output paths.

```text
python -B -m scripts.nine_power_cases --folder tmp/signed-power
python -B -m scripts.nine_power --folder tmp/signed-power --output tmp/signed-results.json
python -B -m unittest scripts.test_nine_power
```
