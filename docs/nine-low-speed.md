# What do the slower RS04 tests actually cover?

**Keep the candidate drive’s low-speed losses and reverse efficiency unknown.** An older manufacturer test and an independent bench study both reach speeds in the simulation. Neither measures how much electrical power the candidate draws or returns under the modelled load. The earlier [50 rpm comparison](nine-drive-gap.md) applies to its archived moving tests only.

We checked the [manufacturer’s repository](https://github.com/RobStride/Product_Information/tree/943682897b11f7b89f1886e9abf81b0587ec679d) on 15 December 2026. The two CAN 2.0 manual files still match the [archived versions](../project/joint-inputs.json). The [English manual](https://github.com/RobStride/Product_Information/blob/943682897b11f7b89f1886e9abf81b0587ec679d/Product%20Literature/CAN2.0/RS04/RS04User%20Manual260713.pdf) separates its 50 rpm overload test from a stationary thermal test. The [contact replays](nine-duty.md) spent more than five seconds within 1 rpm at 90% or more of peak load torque. The model’s loaded stationary state lasted about a tenth of a second.

## A speed match alone would be misleading

The [December 2024 RS04 manual, PDF pages 4–5](https://github.com/RobStride/Product_Information/blob/d269055132ca31f48e8c42b1840e014b8d828e5d/Product%20Literature/RS04/RS04_instruction_manual_En_241217.pdf) gives an overload test at 24 rpm with 25 °C ambient and a 130 °C winding constraint. The table labels 40 Nm as rated. Timed results start at 50 Nm. This is an older thermal comparison with different test conditions.

In each of four replays the virtual output spent about 1.63 seconds in each direction between 20 and 30 rpm. Within that band the highest absolute line torque on one side was 12.30 Nm at 60 kg and 21.25 Nm at 120 kg. Even the highest line torque over the entire cycle stayed below 21.31 Nm. The band contains the older test speed, but neither the torque nor the measured quantity matches. Line torque also excludes drive inertia and losses.

## An independent measurement narrows the friction question

The [July 2026 bench record, sections 7.1–7.6](https://github.com/takarakasai/misa-actuator/blob/acd186f3b7b1319867a61255855d5a787a3bf632/doc/bench-measurements-2026-07-30.md#L288-L354) reports an RS04 at 23.91 V. At roughly 0.76, 3.82 and 9.55 rpm the author inferred moving friction of 0.584, 0.531 and 0.530 Nm respectively. The corrected breakaway estimate was 0.902 Nm. Discard the earlier 0.054 figure from section 2.3 because the author identified a unit error and a false motion trigger.

These measurements constrain a low-load friction example on one unit. They do not establish a constant friction term under the virtual load. The study provides no simultaneous calibrated external load and signed supply power for those conditions. Keep these observations separate from the simulation.

**Next decision.** Reopen the candidate response comparison when a source pairs signed speed and load with measured electrical power in both directions at low speed. Until then the simulation’s electrical results belong to its existing drive. No hardware suitability follows.

## Reproduce

The [input record](../project/nine-low-speed-inputs.json) pins both sources and the archived calculations. The [comparison](../scripts/nine_low_speed.py) reads the published speed bands without rerunning the model.

```shell
python -B -m scripts.nine_low_speed
python -B -m unittest scripts.test_nine_low_speed
```
