# What if the landing signal arrives late?

**A 20 ms delay erased most of the improvement at 60 kg. At 120 kg most of it survived.** Compared with a missed event, the delayed response cut time off the floor after landing by only 4 to 4.5 ms at 60 kg and by 16 ms at 120 kg. All four new virtual returns finished, each with two interruptions.

[Recorded comparisons](../project/nine-delay.json) | [Delayed event](../scripts/nine_delay_cases.py) | [Paired checks](../scripts/nine_delay.py)

| Wearer kg | Step ms | Signal | Time off floor after landing in ms | First 50 ms impulse in N s | First 250 ms impulse in N s | Lowest support in last second |
| ---: | ---: | --- | ---: | ---: | ---: | ---: |
| 60 | 0.25 | Missed | 34.0 | 1.612 | 2.812 | 97.20% |
| 60 | 0.25 | Instant | 2.25 | 1.373 | 2.342 | 96.02% |
| 60 | 0.25 | Delayed | 30.0 | 1.582 | 2.673 | 96.85% |
| 60 | 0.50 | Missed | 33.0 | 1.614 | 2.819 | 97.15% |
| 60 | 0.50 | Instant | 1.0 | 1.376 | 2.350 | 95.98% |
| 60 | 0.50 | Delayed | 28.5 | 1.584 | 2.676 | 96.80% |
| 120 | 0.25 | Missed | 59.0 | 2.402 | 4.397 | 99.68% |
| 120 | 0.25 | Instant | 38.25 | 2.081 | 3.873 | 99.68% |
| 120 | 0.25 | Delayed | 43.0 | 2.363 | 4.165 | 99.68% |
| 120 | 0.50 | Missed | 58.5 | 2.392 | 4.395 | 99.68% |
| 120 | 0.50 | Instant | 38.0 | 2.070 | 3.878 | 99.68% |
| 120 | 0.50 | Delayed | 42.5 | 2.353 | 4.165 | 99.68% |

Delaying the signal increased both impulse measures compared with instant delivery. They stayed below the missed-event values. At 60 kg the minimum support in the last second stayed near 96.8%, between the other two cases. At 120 kg the three support values differ by less than 0.01 percentage point. Every delayed pitch range remained inside its matched rigid-frame comparison.

Keep a missed event as a control. Test what changes if the controller can see contact only at discrete sampling times. The recorded delay comparison alone cannot establish a tolerable latency.

## What the delay means

Each run used the [same short model and revised layout](nine-row-motion.md), with 30.51 kg of equipment in addition to the wearer's mass. The model reports the first positive floor force after the climb. We changed only when the existing [slowdown](nine-contact.md) received that event.

- **Missed** uses the earlier no-action recording. With no event the controller always receives the original time and rate. The model still logs contact for comparison.
- **Instant** uses the earlier feedback recording. The event reaches the controller without a simulated transmission delay.
- **Delayed** delivers that first event 20 ms later. The same timing curve starts from delivery, with no attempt to recover time already lost before the event arrived. The simulation remembers the event even if contact breaks.

This gives four new delayed runs and eight reused references. The 20 ms value is a sensitivity test. It does not represent measured sensor latency. The separate position estimate at 22 seconds remains active in every case, including a missed initial event. Missing that later reading is a different failure.

## What the controller could change

The simulation updates its request every 5 ms. With delayed feedback the first changed request came 22.5 ms after touchdown at 60 kg and 24.25 to 24.5 ms after touchdown at 120 kg. The first interruption had already ended in all four cases. The simulations matched the no-action controls in both relative pitch and floor force through the first changed request.

The impulse columns sum foot force over the first 50 and 250 ms after first contact. The longer interval includes the transfer of support back to the feet. The last column compares the minimum foot force in the final second with the force at the initial tensioned stance. First-contact peak estimates still depend on the numerical time step. These tests cannot establish physical performance, actual sensing capability, fit on other shapes or the behaviour of the priced drive.

## Reproduce

Keep the archived raw recordings from the [contact comparison](nine-contact.md#reproduce). In the same study environment, use a fresh folder and output path. The summary verifies each archived no-action trace against its published hash.

```shell
python -B -m scripts.nine_delay_cases --folder tmp/delay-repeat
python -B -m scripts.nine_delay --folder tmp/delay-repeat --archive tmp/contact-repeat --output tmp/delay-repeat.json
python -B -m unittest scripts.test_nine_delay scripts.test_nine_contact
```
