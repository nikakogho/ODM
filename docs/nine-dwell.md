# Did waiting give the feet time to settle?

**The short 60 kg model kept sliding for every solved step of the wait.** Floor support fell below 0.001 N by 23 seconds in all four runs. Each simulation stopped early when the floor calculation found two possible solutions.

The [earlier returns](nine-weighted.md) stopped at 22 seconds because estimating foot position required stationary contact. We repeated the approach, matched the original readings and held the requested line length fixed instead of asking the feet to take back the weight. The planned hold lasted until 24 seconds.

| Equipment | Time step | Floor force at 22 s | At 23 s | First unsolved step |
| ---: | ---: | ---: | ---: | ---: |
| 30.00 kg | 0.50 ms | 0.1546 N | 0.00021 N | 23.11900 s |
| 30.00 kg | 0.25 ms | 0.1543 N | 0.00021 N | 23.11825 s |
| 30.51 kg | 0.50 ms | 0.1965 N | 0.00033 N | 23.10200 s |
| 30.51 kg | 0.25 ms | 0.1969 N | 0.00033 N | 23.10200 s |

The [saved runs](../project/nine-dwell.json) show no change of contact mode after 22 seconds before the stop. At each equipment weight the two time steps agreed on the stop time within 0.75 ms. The [floor solver](../scripts/timed_floor.py#L22) requires one solution. Two force combinations met its [numerical criteria](../scripts/foot_response.py#L15). The record cannot tell us what happens next. We have no result at 24 seconds or for the final weight transfer.

In the separate [heel comparison](nine-heel.md), all three drawings with 30.51 kg of gear gave the same 22-second reading at each time step. Those runs ended at the reading. Only the original drawing continued into this wait.

Next, [compare one reverse step](nine-reverse.md) from full line support. That tests whether a small change in the simulated request can produce stationary contact where holding the request fixed did not.

## Reproduce

Use the local raw folder from the [equipment comparison](nine-weighted.md#reproduce) and a fresh output path. The [hold calculation](../scripts/nine_dwell.py) checks the saved ascent files against the recorded hashes.

```shell
python -B -m scripts.nine_dwell --folder tmp/weighted-repeat --output tmp/dwell-repeat.json
python -B -m unittest scripts.test_nine_dwell scripts.test_nine_heel
```
