# Can the feet take back the load?

**The short 60 kg model completed the return with both equipment weights.** Changing the approach gave the model a stationary reading at 22 seconds. All eight runs ended with the feet carrying within 0.03% of their starting load. All still lost contact twice after touchdown.

[Dashboard](http://127.0.0.1:8765/#overview) | [Moving comparison](../project/nine-reverse.json) | [Original stop](nine-weighted.md) | [Waiting longer](nine-dwell.md) | [Heel sensitivity](nine-heel.md)

## Change one part of the simulated return

The original reference was a computed pose in which the lines supported the full weight. Requesting that length at the reading left the short 60 kg model sliding with less than 0.2 N on the floor. Waiting reduced the floor force even further.

We compared adjacent static poses in the original sequence of 200 equal changes in line support. Direction mattered. Moving from 99% to 99.5% line support gave sliding contact. Starting from 100% and moving back to 99.5% produced a stationary solution with a unique inferred position at both angular resolutions. That second pose supplied the new length estimate. The fraction selects the static comparison. The moving model determines the load.

The revised request departs from the old one at 20.5 seconds. It smoothly adds about 0.028 mm to the requested length by 22 seconds. This changes the approach before touchdown. The comparison cannot separate landing effects from the change at the reading itself. Both cases still use the same virtual drive. The difference in requested length is a property of the simulation and we have no evidence a physical system could resolve it.

## What happened?

The table uses estimated foot position. The foot load percentages compare the floor force to its value at the start, when the lines already carried some weight. Interruption time includes every loss of contact after first touching down.

| Equipment | Time step | Force at 22 s | Off floor | Lowest support in last second | Support at end |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 30.00 kg | 0.50 ms | 9.64 N | 32.00 ms | 91.07% | 100.017% |
| 30.00 kg | 0.25 ms | 9.59 N | 33.75 ms | 91.08% | 100.017% |
| 30.51 kg | 0.50 ms | 9.58 N | 32.50 ms | 88.20% | 100.027% |
| 30.51 kg | 0.25 ms | 9.53 N | 33.00 ms | 88.14% | 100.026% |

The four comparisons with exact foot position also completed. Their final loads were within 0.007% of the starting value. They retained the two interruptions and much the same variation during the last second. For comparison, the [original request](nine-weighted.md) stopped with sliding contact under both position methods.

There are two reasons to keep this result provisional. The change is very small, so adjacent references need testing. And the simulated landing peak for 30.51 kg changed from 285 N to 1,043 N when the time step was halved. These are inconsistent numerical estimates. Do not use them to predict landing loads. None of these runs tests the priced drive, physical fit or a real person's movement.

The [movement calculation](../scripts/nine_reverse.py) verified the saved ascent against the previous raw file and rechecked the moving body at startup. Each return was integrated from the beginning, with the archived ascent available for comparison. Both position methods still require stationary contact.

## Reproduce

Use the raw folder from the [equipment comparison](nine-weighted.md#reproduce) and a new output path. The script records the [static comparison](../scripts/nine_partial.py) alongside each moving run.

```shell
python -B -m scripts.nine_reverse --folder tmp/weighted-repeat --output tmp/reverse-repeat.json
python -B -m unittest scripts.test_nine_reverse scripts.test_nine_dwell scripts.test_nine_heel
```
