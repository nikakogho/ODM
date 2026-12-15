# Line length helped estimate foot position, but small errors matter

**The revised short 120 kg model recovered 99.70% of its starting foot support without reading the true foot position.** This used simulated line length, line tension and a balance calculation. Giving the calculation a length just 0.3 mm higher moved the foot estimate by over 2 mm. The [earlier return](nine-revised.md) was sensitive to errors of that size.

[Dashboard](http://127.0.0.1:8765/#overview) | [Stance candidates](../project/nine-observe.json) | [Moving comparison](../project/nine-infer-return.json)

## Which observations help?

At 22 seconds we hid the simulated sole position and which edge touched the floor. We compared three estimates against the recorded position afterward. The ten readings cover five combinations of body shape, layout and timing at two time steps. Four come from the tall 60 kg example and six from the short 120 kg example. Each carries a separate assumed 30 kg.

- **Line tension and floor force alone.** The [force comparison](../scripts/nine_observe.py) imposed vertical and rotational balance and solved for the line direction. None of the ten moving readings yielded a resting position that passed the checks. At the revised fine-step reading, both candidates demanded more friction than the model allows.
- **Line length, tension and body balance.** We [estimated the stretched length](../scripts/nine_infer.py), tried both horizontal line directions and solved for rotational balance. All ten searches found a single remaining candidate with the correct front pivot. Position errors ranged from 0.009 to 0.041 mm. The predicted floor load differed from the withheld reading by less than 0.04 N.
- **Line length, tension and floor force.** Matching the measured floor force instead of rotational balance left a candidate on the six short-model readings and none on the tall model. The revised fine-step candidate still had a rotational imbalance of 3.26 Nm. We kept it as a diagnostic comparison.

The calculations ignore motion, line damping and transient floor reactions. A moving reading need not fit any resting position exactly. We searched a flat sole and rotations up to four degrees about either edge. Steps of 0.01 and 0.005 degrees gave the same classifications. A sign-change search can miss tangencies. In all five stationary controls, every method recovered the known flat start. The balance estimate also found a rear-pivot alternative in every control. The initial stance is ambiguous without further information.

## Did the moving return improve?

We [replayed the revised model](../scripts/nine_infer_cases.py) from the start with each estimate. The [audit](../scripts/nine_infer_return.py) matched the ascent, contact events and all 221 saved observations through 22 seconds against the exact-reading run. The exact position was only used for scoring. Both methods completed at 24 seconds. Percentages compare foot force with the starting value.

| Step | Estimate | Foot position error | Last second minimum | Last second maximum | Final |
| --- | --- | ---: | ---: | ---: | ---: |
| 0.50 ms | Body balance | +0.0405 mm | 99.70% | 100.65% | 99.70% |
| 0.50 ms | Floor reading | +0.4232 mm | 96.89% | 98.14% | 96.89% |
| 0.25 ms | Body balance | +0.0404 mm | 99.70% | 100.57% | 99.70% |
| 0.25 ms | Floor reading | +0.4260 mm | 96.87% | 97.98% | 96.87% |

The exact reading gave 99.998% at the end. The revised model still pressed against the wall. All earlier losses of foot contact remain. These are comparisons within one model and cannot establish real fit, measurement accuracy or human safety.

## Why keep looking?

We changed one input at a time in the estimate only. With the finer time step, a +0.3 mm line reading error gave a +2.18 mm foot position error. A -0.1 mm change left no candidate within the friction limit. In the force-only calculation, two hypothetical floor readings just 0.01 N apart admitted positions 2.11 mm apart at the same line tension. Both steps showed this sensitivity. None of these offsets represents a measured sensor error.

Next, check whether changes in the simulated line pull during the return distinguish too much from too little foot support without relying on the absolute length reading. Compare the same times across completed and stopped runs before proposing another moving test.

## Reproduce

First reproduce the [revised reference runs](nine-revised.md) in a local folder. Compare the stance report to the tracked result before running the final audit. Use fresh paths for generated files.

```powershell
$env:PYTHONPATH="tmp/pose-study"
$env:OPENBLAS_NUM_THREADS=1
python -B -m scripts.nine_observe --output tmp/observe-repeat.json
python -B -m scripts.nine_infer_cases --folder tmp/infer-repeat
python -B -m scripts.nine_infer_return --folder tmp/infer-repeat --baseline tmp/revised-repeat --output tmp/infer-repeat.json
python -B -m unittest scripts.test_nine_infer
```
