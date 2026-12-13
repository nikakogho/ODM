# Thirteen body examples for the motion model

**Start with the two examples near 80 kg.** The group with broader hips relative to its chest has a 40 mm wider median hip breadth, a 21 mm narrower chest and a 67 mm larger thigh circumference. Median mass differs by 0.2 kg. The groups also differ in height, back length and other dimensions. A change in the simulation cannot be attributed to just one of those differences.

Each [example](../project/rig-profiles.json) combines medians from one group of paired survey records. Dimensions are in millimetres. These synthetic combinations represent no particular individual.

| Group | Records | Mass (kg) | Height | Chest width | Hip width | Thigh circumference | Back waist length |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Broader hips relative to chest | 75 | 79.8 | 1,684 | 273 | 373 | 668 | 450 |
| Broader chest relative to hips | 76 | 80.0 | 1,747 | 294 | 333 | 601 | 473 |
| Lower 5% by height | 274 | 65.9 | 1,563 | 271 | 355.5 | 626.5 | 412 |
| Upper 5% by height | 274 | 95.5 | 1,879 | 299 | 356.5 | 643 | 500 |
| Lower 5% by mass | 279 | 61.6 | 1,623 | 262 | 335 | 583 | 425 |
| Upper 5% by mass | 273 | 110.7 | 1,809 | 310 | 382 | 714 | 510 |

## How the examples were chosen

- The first seven examples preserve the IDs, labels, counts and all prior medians from the [middle-height analysis](body-sections.md). Every profile now includes chest and waist widths and depths, shoulder landmark breadth, chest and shoulder heights above the navel, a hip depth proxy and measured mass.
- The four tails include ties at the nearest-rank 5th and 95th percentiles of the 5,428 records. Their medians are inside the observed ranges. They do not represent the 60 or 120 kg endpoints.
- Of the 300 records from 79 through 81 kg, the two contrast groups cover the bottom and top quarters by **each record's chest breadth divided by its hip breadth**, including ties. This deliberately selects different proportions. Groups overlap across comparisons, so their counts cannot be added.

## What the numbers represent

The [survey handbook](https://github.com/jocimarcan/antopometric-database/blob/4ca9fd8286420e3ad6931c8651c71859ada38ac2/ANSURII-TR11-017.pdf) defines standing buttock depth at the height of the most prominent point of the right buttock (§6.4.18). The model field `hipDepth` uses that depth as a proxy. It does not locate a hip joint or establish front and rear contours. Shoulder breadth spans the acromial landmarks. Relative heights are computed per record before aggregation. `torso` is back waist length and `thigh` is right thigh circumference.

The survey provides no segment masses, joint centres or equipment motion through these fields. The examples cannot establish physical fit or coverage of the wider population.

## Reproduce

The [script](../scripts/rig_profiles.py) checks both pinned files in memory against the [original study](fit-study.md), verifies all 81 waist and back group counts and compares the seven existing profiles before exporting aggregate values only.

```powershell
python -B -m scripts.rig_profiles --output project/rig-profiles.json
python -B -m unittest scripts.test_rig_profiles scripts.test_body_sizes scripts.test_body_sections
```
