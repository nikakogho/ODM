# Does moving the upper centre of mass affect the start?

**The four-point hold survived both changes at 60 and 120 kg.** The weaker row carried a smaller share of the wall force in all four comparisons. The lowest share fell from 27.9% to 23.6%, still above the 10% simulation threshold. This is a four-second hold only.

[Dashboard](http://127.0.0.1:8765/#overview) | [Saved results](../project/torso-hold.json) | [Original holds](lower-ascent.md) | [Standing size comparison](size-spans.md)

## What varied

The [13 body drawings](rig-profiles.md) give waist-to-shoulder heights of 348 to 420.5 mm. We divided these endpoints by 379 mm, the height in the drawing called Middle height. We applied those ratios to the model's original 280 mm distance from the shared joint to the upper centre of mass.

The drawing's waist landmark has no measured correspondence to the simulated joint. Neither the shoulder heights nor their ratios locate a person's centre of mass. The test asks how sensitive the model is to one geometric change. It does not establish a torso sizing rule.

| Wearer | Upper centre distance | Starting shift toward wall | Weakest row | Peak on one row |
| --- | ---: | ---: | ---: | ---: |
| 60 kg | 257.1 mm | 9.29 mm | 24.0% | 80.7 N |
| 60 kg | 280.0 mm | 12.59 mm | 27.9% | 79.7 N |
| 60 kg | 310.7 mm | 16.99 mm | 23.6% | 78.1 N |
| 120 kg | 257.1 mm | 9.61 mm | 35.7% | 95.4 N |
| 120 kg | 280.0 mm | 12.64 mm | 40.1% | 88.4 N |
| 120 kg | 310.7 mm | 16.69 mm | 34.1% | 95.4 N |

## What stayed fixed

We reused six original records at 280 mm and ran the other 12 preparations. The same 30 kg distribution, local segment inertias, frame, line attachments and starting rule applied throughout. The model recalculated the starting position and line lengths. At 60 kg each initial line was 12.14 mm shorter in the closer case and 16.25 mm longer in the farther one.

Weakest share includes intermediate solver stages across 0.25, 0.5 and 1 ms steps. Peak forces use accepted states from the finest step. No point separated or saturated. The minimum force on any point exceeded 8 N. No ascent, independent limb motion, physical fitting or human use is covered. The [waist alignment comparison](waist-datum.md) explains why adjusting the drawing alone cannot resolve physical fit.

## Reproduce

```sh
python -B -m scripts.torso_hold --output tmp/check-torso-hold.json
python -B -m unittest scripts.test_torso_hold
```
