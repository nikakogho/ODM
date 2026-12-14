# Repositioning and resetting the lines kept both rows loaded

**All six virtual starts maintained contact for four seconds at all three time steps.** Only one had done so in the [original preparation](contact-entry.md). Peak force on a single row fell in five cases. For the 120 kg model with 30 kg of gear it rose by about 10 N.

[Dashboard](http://127.0.0.1:8765/#overview) | [Saved comparison](../project/entry-distance.json) | [Source](../scripts/entry_distance.py)

## Peak force on a row during preparation

| Wearer | Gear | Change in starting position toward the wall | Original | Repositioned | Lowest share on either row |
| --- | --- | --- | --- | --- | --- |
| 60 kg | 30 kg | 18.53 mm | 278.5 N | 79.4 N | 29.4% |
| 60 kg | 25 kg B | 18.85 mm | 280.9 N | 78.9 N | 23.9% |
| 90 kg | 30 kg | 10.66 mm | 188.8 N | 79.7 N | 35.9% |
| 90 kg | 25 kg B | 12.87 mm | 221.6 N | 78.6 N | 30.4% |
| 120 kg | 30 kg | 3.91 mm | 80.5 N | 90.4 N | 40.3% |
| 120 kg | 25 kg B | 7.80 mm | 90.5 N | 88.7 N | 38.6% |

The table uses the 0.25 ms step. Peaks use accepted states. The share calculation also includes all four intermediate solver stages. The original 60 kg peak varied by up to 20.5 N with integration step. The new peaks differed by less than 0.002 N across 0.25, 0.5 and 1 ms steps. The comparison changes both position and line lengths together.

## How the start was chosen

Before any motion, the model shifts the centre of mass along the wall normal. It keeps orientations, frame geometry, line attachment locations and the mass split from the earlier comparison. The original setup calculation recomputes both paid line lengths and their tension for each trial position. It balances the vertical line reaction against weight. A bisection search within 25 mm either way matches the horizontal reaction toward the wall to the initial force from the four virtual contacts. Both residuals must be below 0.000001 N.

The search never uses the subsequent trajectory. Initial pitch moments of 10.7 to 16.8 Nm remain, so the body still moves as it settles. The continuous contact check requires all four points to stay loaded, each row to carry at least 10% of the total, no saturation and a settled final state. The lowest force on an individual point was above 9.19 N. Earlier failed cases stay in the [original record](../project/contact-entry.json).

## What remains open

The simulation starts in the predicted pose with both lines already attached and under tension. It does not explain how to reach that pose, what happens when only the body moves on fixed-length lines, or whether a physical harness fits. There is no ascent, ground contact or recovery here. The [fixed frame comparison](fixed-entry.md) tests whether this initialization still requires different contact and line positions for each mass.

## Reproduce

Use the [earlier inputs](contact-entry.md#reproduce) and a fresh output path. The tests use public results.

```sh
python -B -m scripts.entry_distance --reference tmp/check-wide --allocated tmp/check-allocated --output tmp/check-entry-distance.json
python -B -m unittest scripts.test_entry_distance scripts.test_contact_entry
```
