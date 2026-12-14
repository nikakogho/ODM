# One adjustment for both rows

**Keep a single depth adjustment for the next simulation.** Moving both rows together on one virtual frame held in all 12 cases. Leaving the same frame at its average position held in eight. The model chose each adjustment using an already balanced start. How to select it independently remains open.

[Dashboard](http://127.0.0.1:8765/#overview) | [Results](../project/shared-depth.json) | [Source](../scripts/shared_depth.py) | [Separate row calibration](soft-contact.md)

## What held

Each case started at the prepared body position or 2 mm toward or away from the wall. Each ran at two time steps, for 48 simulations across the two frame choices. The last three columns show the lowest share of wall force on either row with the single adjustment. Both steps agreed on all outcomes.

| Wearer | Gear | Model offset from mean | Fixed mean held | 2 mm away | Start | 2 mm closer |
| --- | --- | --- | --- | --- | --- | --- |
| 60 kg | 30 kg | -5.03 mm | 3 of 3 | 24.7% | 30.0% | 26.5% |
| 60 kg | 25 kg B | -8.24 mm | 1 of 3 | 22.2% | 25.1% | 21.1% |
| 120 kg | 30 kg | +9.64 mm | 1 of 3 | 37.9% | 40.3% | 41.5% |
| 120 kg | 25 kg B | +3.63 mm | 3 of 3 | 37.2% | 38.5% | 35.8% |

- With the fixed mean, the 120 kg model carrying 30 kg lost upper contact immediately at zero and 2 mm away. The 60 kg model carrying 25 kg dropped below 10% share after about 111 ms at zero and 99 ms at 2 mm closer. This rules out the mean setting for these cases. Other fixed settings remain untested.
- With the single adjustment, the weakest point stayed above 5.87 N and peak virtual compression stayed below 14.02 mm. The four offsets spanned 17.88 mm. They describe a simulated coordinate. They are neither a hardware specification nor a fit chart.
- The 25 kg B case uses [6.19 kg on the lower segment](light-gear.md). These four starts represent two body masses and two equipment loads. They leave body shape, donning, independent adjustment, getting into balance and motion untested.

## How the comparison works

Average each row's body-local position across the four [separately matched starts](soft-contact.md), centring the lateral coordinates at zero. This gives one common shape. The fixed version uses that mean geometry throughout. The adjustable version shifts both rows equally along the lower segment's local Z axis until their mean Z matches that case's calibrated mean. Local Z tilts with the body. The subsequent 2 mm body shifts are along the world wall normal. The frame stays fixed to the body during each run.

Both versions retain the softer model's stiffness, damping and capacity. Body state and line lengths come from the same prepared start. Initial forces and moments may change with the geometry. Use the [four-second checks](start-shift.md) on every accepted state and solver stage. Stop at the first failed accepted state. The two steps differed by less than 0.001 percentage points on minimum share for the adjustable layout. The wall power discrepancy stayed below 1e-9 W throughout.

## Next prediction

Freeze the frame and interpolate only the offsets for an unseen 90 kg virtual body. The predictions are +2.30489 mm with 30 kg of gear and -2.30489 mm with 25 kg B. Compare those settings before fitting any new geometry. Even a pass would leave the model's dependence on a prepared pose unresolved.

The [90 kg check](midpoint.md) found both the prediction and the fixed setting held. [Starting with the four points already installed](contact-entry.md) exposed a different problem before the hold.

## Reproduce

Start from the [earlier runs](soft-contact.md#reproduce) and write to a new output file. Tests read the public summaries.

```sh
python -B -m scripts.shared_depth --reference tmp/check-wide --allocated tmp/check-allocated --output tmp/check-shared-depth.json
python -B -m unittest scripts.test_shared_depth scripts.test_soft_contact scripts.test_start_shift desk.test_server
```
