# Can spare speed make up for lower torque?

**The cheaper drives remain worth comparing on paper.** The 120 kg climbs needed more torque than the two rated examples list, but the simulated line drives also turned much more slowly. One fixed speed reduction could cover take-up under optimistic assumptions. We have no verified output curve, braking behaviour or complete mass for either example.

[Change the assumptions](http://127.0.0.1:8765/#budget) | [Saved comparison](../project/drive-window.json) | [Catalogue inputs and qualifications](geared-screen.md) | [Simulation runs](light-gear.md)

The larger issue for the 25 kg target is the remaining weight. The partial inventories leave **291 g for Xrobo or 371 g for Robokits**, rounded to the nearest gram. That has to cover both additional transmissions and every other missing item. We have no allowance proving that it fits. The lighter Robodo listing has no confirmed torque category, so we leave its result blank.

## What the two lines actually did in simulation

These are maxima per side across both integration steps and all three disturbances (straight, left and right). The two wearer masses are independent of the mass of the equipment. The values come from the original virtual drives. No compact drive was simulated.

| Wearer | Gear | Peak line torque | Peak line drive speed | Peak take-up power | Peak reverse power |
|---|---|---:|---:|---:|---:|
| 60 kg | 30 kg | 12.71 Nm | 45.03 rpm | 57.9 W | 20.5 W |
| 60 kg | 25 kg, same split | 11.97 Nm | 45.13 rpm | 54.5 W | 19.2 W |
| 60 kg | 25 kg, more below | 11.97 Nm | 45.10 rpm | 54.5 W | 19.4 W |
| 120 kg | 30 kg | 22.05 Nm | 45.77 rpm | 101.7 W | 30.5 W |
| 120 kg | 25 kg, same split | 21.30 Nm | 45.59 rpm | 97.8 W | 29.3 W |
| 120 kg | 25 kg, more below | 21.30 Nm | 45.47 rpm | 97.5 W | 28.8 W |

The highest torque occurred at only 13.02 rpm, drawing 30.1 W at that instant. The highest mechanical line power occurred at 21.23 Nm and 45.75 rpm. The calculation multiplies torque and speed **at the same instant on the same side**. Multiplying separate maxima would overstate peak power.

Every side also let out line under load during the ascent. Each side paid out a cumulative 52 to 81 mm, with 29.9 to 39.2 J of reverse line work across these runs. These are totals per side per run. The work could go into several parts of the system. It cannot be counted as recovered battery energy or attributed entirely to a brake. The [return energy comparison](return-energy.md) separates the battery, brakes and other losses on the 30 kg trips.

## What the listings would have to deliver

Use the [archived listing figures](../project/geared-inputs.json) as independent ceilings over the entire speed range. This deliberately generous assumption gives a simple test. Let R be the ratio of geared motor speed to simulated line drive speed, and let efficiency apply only to an extra transmission. A single R has to satisfy every interval on both sides and both wearer weights.

- The largest line torque divided by available output torque and efficiency sets the lower bound on R.
- Available speed divided by the largest line drive speed sets the upper bound.
- Peak simultaneous line power divided by efficiency must fit within the assumed 250 W ceiling. This treats 250 W as available mechanical power for the comparison, which the listings do not establish.

The table shows the intersection over all 36 climbs. The reduced figures use 75% of both quoted speed and torque. The 250 W ceiling stays fixed. The 75% and 85% assumptions are sensitivity tests. The real speed and torque relationship and losses are unknown.

| Catalogue example | Full figures, lossless | Full figures, 85% efficiency | Reduced figures, 85% efficiency | Minimum efficiency with reduced figures |
|---|---|---|---|---|
| Robokits, 15 Nm | 1.47 to 2.62 | 1.73 to 2.62 | No overlap | 99.7% |
| Xrobo, about 20 Nm | 1.10 to 2.62 | 1.30 to 2.62 | 1.73 to 1.97 | 74.7% |

The values are rounded mathematical bounds. At 70% efficiency neither example has overlap with the reduced figures. Using only the 25 kg runs changes the reduced minimums to 95.9% and 71.9%, respectively. Both comparisons exclude inertia, transient peaks inside an integration step, holding, braking and reverse flow. The available curves and the extra weight could change the conclusion. No purchase or human use follows from this screen.

## Reproduce

The [analysis](../scripts/drive_window.py) verifies the recorded motion hashes, checks the original torque and travel calculations, and checks net integrated travel against paid length. It uses the left endpoints of 2,404,580 intervals over 72 side histories. Take-up above 1 mm/s accounts for 1,262,050 intervals. Payout uses the opposite threshold. Peak take-up power differed by less than 0.002 W between matching 0.5 ms and 0.25 ms runs.

Use the folders from the [25 kg study](light-gear.md#reproduce) and [30 kg study](wide-contact.md#reproduce). The tests need only tracked files.

```sh
python -B -m scripts.drive_window --reference tmp/check-wide --proportional tmp/check-light-gear --allocated tmp/check-allocated --output tmp/check-drive-window.json
python -B -m unittest scripts.test_drive_window scripts.test_light_gear desk.test_server
```
