# Would periodic checks notice the first landing?

**The simulated controller missed the first touch in all four runs.** Checking for a positive foot load every 5 ms still caught the next contact. The later response eliminated the second interruption at 60 kg and shortened it at 120 kg. The initial interruption remained in every case.

[Four sampled returns](../project/nine-sample.json) | [Timing code](../scripts/nine_sample_cases.py) | [Comparison](../scripts/nine_sample.py) | [Delayed or missing signal](nine-delay.md)

## Four ways to observe the same landing

The short model carried 30.51 kg in addition to the wearer. We kept the revised layout, length request, instant-response timing curve and separate 22-second position estimate. Each cell reports total milliseconds off the floor after landing at two time steps, 0.25 and 0.50 ms in that order.

| Wearer | No event | Immediate event | Check every 5 ms | Event delayed 20 ms |
| --- | ---: | ---: | ---: | ---: |
| 60 kg | 34 / 33 | 2.25 / 1 | 2.25 / 1 | 30 / 28.5 |
| 120 kg | 59 / 58.5 | 38.25 / 38 | 36.75 / 37 | 43 / 42.5 |

Only the periodic checks are new runs. The [controls](nine-contact.md) and [delay](nine-delay.md) share the same starting conditions. No event means no timing change. The other feedback and final reading remain available. Periodic checking observes the current load on a fixed clock. The 20 ms case delivers the original event after a fixed delay even if the foot has already lifted again.

## When the model responded

Every 5 ms, starting at time zero, the experiment checks the simulated floor force. Only the return from 12 seconds onward can trigger a response. The calculation for that tick's timing request already ran, so the first changed command follows at the next controller sample. The full-rate observation is used for comparison only.

| Wearer | Time step | First positive sample after touchdown | First changed command after touchdown | First 50 ms impulse | First 250 ms impulse |
| --- | ---: | ---: | ---: | ---: | ---: |
| 60 kg | 0.25 ms | 7.5 ms | 12.5 ms | 1.477 N s | 2.494 N s |
| 60 kg | 0.50 ms | 2.5 ms | 7.5 ms | 1.412 N s | 2.402 N s |
| 120 kg | 0.25 ms | 9.25 ms | 14.25 ms | 2.250 N s | 3.998 N s |
| 120 kg | 0.50 ms | 9.5 ms | 14.5 ms | 2.243 N s | 4.005 N s |

As a separate check we shifted the observation clock through each possible solver tick on the original traces. Only two of 20 alignments on the finer grid and two of ten on the coarser grid saw the first burst. These counts depend on the grid. We did not rerun the response at those alternative offsets or estimate a real detection probability.

All four new returns finished at 24 seconds and matched the original motion through the first changed command. The two impulse measures were higher than with immediate observation and lower than with no event. At 120 kg the periodic case spent slightly less time off the floor than the immediate case. Ranking by that number alone hides the impulse tradeoff. Peak force estimates still disagree across time steps. The comparison assumes an ideal floor reading without noise, thresholds or any proven physical source. It cannot establish physical landing loads or suitability.

## Reproduce

Use the [earlier recordings](nine-contact.md#reproduce) for the matched comparisons, the contact environment and new paths for outputs.

```shell
python -B -m scripts.nine_sample_cases --folder tmp/sample-repeat
python -B -m scripts.nine_sample --folder tmp/sample-repeat --archive tmp/contact-repeat --output tmp/sample-repeat.json
python -B -m unittest scripts.test_nine_sample
```
