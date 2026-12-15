# Three virtual bodies returned nearly all the load to their feet

The revised model lifted about half a metre and completed a 24-second round trip on three combinations of body shape and weight. All three briefly lost floor contact after first touching down. A good final reading can hide that interruption.

[Dashboard](http://127.0.0.1:8765/#overview) | [Two new cases and control](../project/nine-expand.json) | [Short 120 kg study](nine-observe.md)

## How much of the starting foot load came back?

The model uses a line length and tension reading at 22 seconds to estimate foot position. The true position is available for comparison in a separate run. The percentages below compare simulated floor force to its starting value, when the lines already carried some weight. The range covers every integration step from 23 to 24 seconds. Time off the floor counts only interruptions after the first 50 milliseconds of landing.

| Body model | Time step | Position error | Time off floor | Last second | At end |
| --- | ---: | ---: | ---: | ---: | ---: |
| Tall 60 kg | 0.50 ms | +0.0095 mm | 36.00 ms | 99.87-100.72% | 99.87% |
| Tall 60 kg | 0.25 ms | +0.0094 mm | 36.25 ms | 99.87-100.64% | 99.87% |
| Middle 90 kg | 0.50 ms | +0.0190 mm | 50.00 ms | 99.81-100.82% | 99.81% |
| Middle 90 kg | 0.25 ms | +0.0190 mm | 50.25 ms | 99.81-100.81% | 99.81% |
| Short 120 kg | 0.50 ms | +0.0405 mm | 64.50 ms | 99.70-100.65% | 99.70% |
| Short 120 kg | 0.25 ms | +0.0404 mm | 64.50 ms | 99.70-100.57% | 99.70% |

The first four rows cover the two new combinations. We reran the short 120 kg example at 0.50 ms and reproduced its archived trace and final pause. The new cases with the exact position returned over 99.99% at the end.

## Where the simulation is weak

- **Landing force.** On the middle model, halving the time step changed the largest floor force in the first 50 ms from 374 N to 1,330 N. The integral of that force changed by less than 0.3%, from 1.697 to 1.701 N s. The peak remains unresolved. Both interruptions in each new run preceded the reading.
- **Ideal observations.** At 22 seconds each new case had one feasible position in the search. At the initial stationary stance each allowed two. The estimate needs a stationary contact check and uses a model of body balance. The floor force value is diagnostic once contact is established. The [earlier error test](nine-revised.md) shows how sensitive the return can be to a wrong position. We have no real sensor accuracy data.
- **Scope.** Each shape is paired with a different weight. This leaves most combinations untested in motion. The simulation is symmetric and planar. It cannot establish harness fit, full-body clearance or human safety. The assumed 30 kg of equipment is separate from the person. The [revised frame](nine-spans.md) left as little as 0.20 kg unassigned after reserving 2.11 kg for a harness. The [equipment comparison](nine-ledger.md) found different drives and battery capacities in the motion and price models.

## What to check next

Reconcile that equipment allowance and the [partial cost comparison](small-brake.md) for the same configuration. Identify every uncounted item and any double counting before expanding the motion study. Keep the short and tall shapes at a fixed 90 kg as the next shape comparison.

## Reproduce

Run with the existing motion study dependencies, an unused folder and a new output path.

```text
python -B -m scripts.nine_expand_cases --folder tmp/expand
python -B -m scripts.nine_expand --folder tmp/expand --output tmp/expand-results.json
python -B -m unittest scripts.test_nine_expand
```

The [motion study](../scripts/nine_expand_cases.py) rebuilds the selected geometry and mass distribution separately for each model. The [audit](../scripts/nine_expand.py) checks each reference against a four-second two-line hold. Each return matches its own fresh ascent at 481 samples and the energy ledger at 12 seconds. The two estimates share all 221 saved readings through 22 seconds, floor events and the first contact interval. A second search at half the angular step checks the inferred position and target. The sensitivity rows change one simulated input at a time without rerunning the motion.
