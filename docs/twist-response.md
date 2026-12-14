# The lighter model needed almost twice as long

**The twist slowed enough to meet the hold condition at 27.525 seconds.** All four simulations had already missed the original 14 second deadline. Counting the extra time would change the comparison. We keep those failures and use the longer motion only to see what happened next.

[Dashboard](http://127.0.0.1:8765/#overview) | [Recorded results](../project/twist-response.json) | [Original disturbance comparison](high-response.md)

## What kept resetting the clock?

The 60 kg virtual wearer carried a hypothetical 40 kg of gear. The two drives received a shared command. The model had reached the target, but both body segments continued to turn together about the vertical axis. The model needs all hold conditions to remain satisfied for 200 consecutive readings at 5 ms intervals.

| Observed period | Peak angular speed of either segment | Peak magnitude about the vertical axis |
|---|---:|---:|
| Last three seconds before the deadline | 0.05250 rad/s | 0.05191 rad/s |
| Last three seconds before completion | 0.03396 rad/s | 0.03395 rad/s |
| Final qualifying second | 0.02990 rad/s | 0.02988 rad/s |

The table shows the positive disturbance at the finer time step. The limit on total angular speed was 0.030 rad/s. At the original deadline the longest qualifying stretch from 11 seconds onward was 0.525 seconds. After 11 seconds every failed hold reading had excessive rotation. Other limitations could have occurred simultaneously. In the final three seconds the peak was still above the limit, even though the last continuous second qualified. The solver stops on completion. We cannot say that the next second would also pass.

The vertical component measures angular velocity about the world’s vertical axis. It is distinct from the rate of change of a body orientation angle. These measurements cannot identify the source of the motion. The difference between the two segments’ vertical components stayed below 0.0041 rad/s after 11 seconds. The peaks declined overall, with occasional increases.

## What stayed the same?

We repeated only the two disturbance directions at integration steps of 0.5 and 0.25 ms. We allowed up to 28 seconds and left the earlier motion, hold and numerical checks unchanged. Through 14 seconds, every run reproduced all 701 distinct saved frames, 702 sensor records and 2,801 controller observations. The histories at every integration step matched too. The earlier solver recorded its terminal frame twice and did not send another command after that observation. We compared each distinct frame and every command actually sent.

The first fine-step attempts stopped at about 23.8 simulated seconds when a long wall-clock gap triggered both timeouts. We retained those records. Each coarse run took under four minutes, so one repeat of the two interrupted cases was justified to check agreement. The original ten-minute limit per case stayed in force. Both repeats reproduced every available integration trace value, sensor reading, controller observation and saved frame from the interrupted runs.

Both step sizes agreed on the completion time. The largest difference in peak line tension was under 0.002 N, although the difference at a single matched instant reached 2.23 N. The dashboard uses the positive direction at the finer step. The final bar covers a partial second. This test omits support flex and extra support inertia. It cannot establish physical fit or human safety.

## Follow-up

[Reducing the assumed gear to 30 kg](light-pulse-response.md) lowered late twisting but left the 60 kg model short of the original hold requirement.

## Original plan

The 40 kg figure is an assumption. Revisit the [30 kg comparison](light-balance.md) with the same virtual force points and shared commands. Keep the 24 kg upper allowance and change the lower allowance from 16 to 6 kg. Check both wearer endpoints against the original 14 second deadline. That comparison asks whether reducing the assumed lower mass also improves motion. It cannot show that the hardware fits that allowance.

## Reproduce

Use the local quiet archive and 45 cm motion runs described in the [original comparison](high-response.md). Choose a fresh folder and summary path.

```sh
python -B -m scripts.twist_cases --original tmp/roll-cases-299 --folder tmp/check-twist
python -B -m scripts.twist_response --folder tmp/check-twist --previous tmp/high-cases-320b --output tmp/check-twist.json
python -B -m unittest scripts.test_twist_response
```
