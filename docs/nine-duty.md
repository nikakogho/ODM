# How much of the climb happens under load at very low speed?

**More than five seconds of each 24-second replay combined near-zero speed with at least 90% of peak line torque.** For the 120 kg model, the drive drew electrical power while receiving mechanical power from the line for about 4.88 seconds of the return. A single peak power figure would miss both conditions.

The [priced drive comparison](nine-drive-gap.md) has isolated stall evidence and moving tests from 50 rpm. The virtual output stayed below 37 rpm in magnitude. The next useful comparison needs a model that accounts for electrical draw while nearly stationary under load and power flow in both directions at low speed. The archived tests leave that response unresolved. These figures establish no hardware compatibility or human suitability.

## Where the peaks occurred

Each row combines measurements from a single time interval on one side of the drive, using the finer 0.25 ms step. The maximum torque and maximum power happened at different speeds. Negative line power means the line transferred mechanical energy back to the drive. Negative electrical power means the simulated drive returned energy to the supply.

| Wearer | Event | Torque, Nm | Speed, rpm | Line power, W | Electrical power, W |
| --- | --- | ---: | ---: | ---: | ---: |
| 60 kg | Peak torque | 12.57 | 1.27 | 1.67 | 37.21 |
| 60 kg | Peak outward power | 12.26 | 36.58 | 46.96 | 90.62 |
| 60 kg | Peak reverse power | 12.26 | -36.58 | -46.96 | -19.10 |
| 120 kg | Peak torque | 21.31 | 1.53 | 3.41 | 78.69 |
| 120 kg | Peak outward power | 21.18 | 36.58 | 81.11 | 173.41 |
| 120 kg | Peak reverse power | 21.18 | -36.58 | -81.11 | -26.71 |

## Stationary and slow operation

We counted an interval as loaded if absolute line torque reached 1 Nm and near-stationary if the absolute mean speed was at most 1 rpm. These reporting thresholds help separate small fluctuations from the loaded part of the cycle. The fourth column keeps only those intervals that reached 90% of the trip's peak absolute torque. The final column counts only loaded time in the solver's explicit stationary state, including fractions of a time step. That state depends on the model's provisional static friction assumption.

| Wearer | Step | Loaded within 1 rpm | Also at least 90% of peak torque | Loaded stationary state |
| --- | ---: | ---: | ---: | ---: |
| 60 kg | 0.25 ms | 5.5738 s | 5.0608 s | 0.1023 s |
| 60 kg | 0.50 ms | 5.5740 s | 5.0610 s | 0.0968 s |
| 120 kg | 0.25 ms | 5.3312 s | 5.2328 s | 0.0976 s |
| 120 kg | 0.50 ms | 5.3275 s | 5.2335 s | 0.0920 s |

The exact duration depends on the speed window. At 0.1 rpm the loaded time falls to 3.65–3.67 seconds. At 5 rpm it rises to 9.34–9.44 seconds. Within 1 rpm under load, one side drew about 111 J at 60 kg and 268 J at 120 kg. Resolving the stationary state alone would leave most of the slow movement untested.

## Where the energy went

The line supplied mechanical energy to the drive on the return, yet each drive still drew net electrical energy. The last column measures when both happened in the same interval, counting only mechanical inflow above 1 W and electrical draw above 1 W. Electrical energy sent toward the supply appears as a positive magnitude in its own column and is already subtracted from net draw. It does not measure stored energy.

| Wearer | Step | Net work on line | Net electrical draw | Sent to supply | Mechanical inflow with electrical draw |
| --- | ---: | ---: | ---: | ---: | ---: |
| 60 kg | 0.25 ms | -205.06 J | 26.31 J | 58.39 J | 3.6133 s |
| 60 kg | 0.50 ms | -205.06 J | 26.31 J | 58.39 J | 3.6135 s |
| 120 kg | 0.25 ms | -355.25 J | 147.70 J | 69.52 J | 4.8775 s |
| 120 kg | 0.50 ms | -355.25 J | 147.69 J | 69.52 J | 4.8770 s |

## What was measured

We repeated [four contact feedback runs](nine-contact.md) on the short virtual body. Wearer mass was 60 or 120 kg, equipment mass 30.51 kg and the two time steps 0.25 and 0.50 ms. The model uses symmetric drives. Every point in the table refers to one side. Ticks in the [results](../project/nine-duty.json) count from the start of the named window. The ascent covers 0–12 seconds and the return 12–24 seconds.

At every integration interval, we recorded the difference between line and tail tensions expressed as torque at the model output, signed angular travel, electrical power and the duration of the solver’s stationary branch. Positive rotation means taking up line. Mean angular speed is travel divided by interval duration. Multiplying the torque and angular travel gives signed line-side work. A reversal within the interval can cancel in that total. The reported load torque excludes drive inertia and losses. It is a different quantity from motor torque.

For each of the four replays we checked the [original motion and landing file hashes](../project/nine-contact.json). Twice the integrated line work recovered the solver’s differential work for both sides. Adding the change in rotor energy and drive losses recovered the electrical energy at the battery terminals to within 0.000001 J. The time, work and electrical energy totals also close when the samples are grouped by signed speed.

## Reproduce

Use a fresh scratch directory and the motion study environment. The [recording script](../scripts/nine_duty_cases.py) runs at most four workers. The [analysis](../scripts/nine_duty.py) retains the durations and paired observations for each occupied speed band. The tests run against the published summary without repeating the trajectories.

```shell
python -B -m scripts.nine_duty_cases --folder tmp/duty-repeat
python -B -m scripts.nine_duty --folder tmp/duty-repeat --output tmp/duty-repeat.json
python -B -m unittest scripts.test_nine_duty
```
