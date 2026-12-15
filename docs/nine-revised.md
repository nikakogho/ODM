# A 2 mm reading error still stops the revised return

**Prioritize the return calculation before changing the hand paths again.** On the short 120 kg model, one direction of sole position error stopped the moving simulation. The opposite error left the feet carrying about 86% of their starting load. The exact reading recovered nearly all of it.

[Dashboard](http://127.0.0.1:8765/#overview) | [Earlier readings](nine-bias.md) | [Revised geometry](nine-spans.md) | [Results](../project/nine-revised.json)

## Same comparison on the revised frame

The [moving model](../scripts/nine_revised_cases.py) kept the wearer at 120 kg and carried equipment at an assumed 30 kg. The revised path shifted about 116 g of the allowance to the lower body segment. Each layout had its own calibrated full-support reference, differing by 0.029 mm in simulated line length. The lift timing and the time of the measurement were the same. The [independent hold check](../scripts/nine_revised.py) matched both line lengths and tensions on the revised model.

At 22 seconds we changed only the sole position reported to the balance calculation. The table gives the lowest foot support during the last second and the final support at 24 seconds, both relative to the starting force. The previous result uses the same error and time step.

| Time step | Error | Revised minimum | Revised final | Previous final |
| --- | ---: | ---: | ---: | ---: |
| 0.50 ms | -2 mm | Stopped | Stopped at 22.847 s | Stopped at 22.847 s |
| 0.50 ms | 0 mm | 99.998% | 99.998% | Approximately 100% |
| 0.50 ms | +2 mm | 86.02% | 86.02% | 87.36% |
| 0.25 ms | -2 mm | Stopped | Stopped at 22.85175 s | Stopped at 22.85175 s |
| 0.25 ms | 0 mm | 99.998% | 99.998% | Approximately 100% |
| 0.25 ms | +2 mm | 86.06% | 86.06% | 87.40% |

The two earlier failed runs reproduced byte for byte. The other previous results come from the [archived comparison](../project/nine-bias.json). Each revised trip matched its own ascent at 481 checks. Within each time step, all three revised runs matched through the first 221 saved observations, including the reading at 22 seconds.

In the finer failed run the last recorded line pull was 0.337 N, below the simulated lower limit of 0.434 N. There is no final foot load for a stopped run. The stop times differ between step sizes, so the timing remains approximate. Neither the actual measurement accuracy nor an allowable error has been established. This comparison covers one virtual body and no human use.

## Next decision

Test whether the model can infer the current stance from the simulated line and floor reactions already available at the time of the reading. Check for multiple positions consistent with those observations before trying another moving return. Keep the exact position hidden from the estimator and use it only to score the result.

## Reproduce

Use fresh paths for the private run files and the report.

```powershell
$env:PYTHONPATH="tmp/pose-study"
$env:OPENBLAS_NUM_THREADS=1
python -B -m scripts.nine_revised_cases --folder tmp/revised-repeat
python -B -m scripts.nine_revised --folder tmp/revised-repeat --output tmp/revised-repeat.json
python -B -m unittest scripts.test_nine_revised
```
