# A drop in line pull meant different things across models

**Keep the pull comparison as a diagnostic.** At 22.7 seconds the size of the drop separated completed and stopped returns on the short 120 kg model. The tall 60 kg model completed a return with an even larger drop. No single cutoff on that measurement separated the outcomes across both models at any of the eight sampled times.

[Dashboard](http://127.0.0.1:8765/#overview) | [Earlier estimate](nine-observe.md) | [Comparison data](../project/nine-warning.json) | [Replay](../scripts/nine_same_request.py) | [Analysis](../scripts/nine_warning.py)

## What the command already tells us

For each sample we measured the fall in simulated pull relative to the same run at 22 seconds. We also compared the change in length requested over the final ramp. We used the earlier short frame's three sole readings at the coarser time step as references. For each quantity we placed dividing lines halfway between the exact case and each of the two biased cases. These are retrospective comparisons.

On the revised short frame the requested length alone distinguished the -2 mm, exact and +2 mm examples. The pull changes placed them in the same groups at every sampled time on both grids. The apparent warning could simply reflect the command already issued.

## What if the request is the same?

We took the requested change from the earlier short model's exact-reading run and replayed it on the original and revised layouts at both time steps. This matched relative travel from each layout's own calibration. The absolute lengths and preceding motion differed. The comparison cannot isolate the effect of geometry.

The table shows the finer 0.25 ms runs. The first three rows share a relative request. The last row is a separate completed example with its own request. Foot support compares final and starting floor force.

| Model and layout | Pull drop at 22.6 s | At 22.7 s | At 22.8 s | Final foot support |
| --- | ---: | ---: | ---: | ---: |
| Short 120 kg, original | 34.6% | 65.3% | 95.5% | Stopped at 22.826 s |
| Short 120 kg, earlier | 34.8% | 48.7% | 78.1% | 100.0% |
| Short 120 kg, revised | 34.9% | 45.5% | 75.2% | 96.9% |
| Tall 60 kg, original | 28.7% | 68.2% | 93.2% | 100.0% |

The original short layout stopped at 22.822 seconds on the 0.50 ms grid. The first sample that separated all stops from completions on the short model came 122 to 126 ms before this stop. That interval does not establish enough time to act. Neither grid distinguished all cases by 22.6 seconds. At 22.7 and 22.8 seconds, the tall example would cause a false alarm.

## Checks and limits

- We compared 30 runs including four new replays. Each layout used both time steps, with 30 kg of assumed equipment separate from wearer mass. We matched the ascent and the first 221 saved samples within each layout. Stopped runs have no final load.
- At each time we compared the smallest pull drop in any stopped run to the largest drop in **all completed runs**, including those with poor load recovery. We also checked the reverse ordering. Across the two body models, ranges overlapped in both directions at every sampled time. Among just the short cases, the two +2 mm examples with under 90% recovery also separated from the exact readings at the last two samples.
- Relative to an exact-reading replay, higher pull usually coincided with lower floor force. At 22.7 seconds the earlier short +2 mm case instead had both higher pull and higher floor force. The excess floor force changed from 783 N to 1,923 N when the time step halved. This transient is unresolved. The exact replay is available only for analysis.
- These runs vary shape, mass, frame and timing together. The results cannot establish which factor caused the difference. They do not validate a warning, a correction or human use.

Next, test the same revised layout and stance estimate on the tall 60 kg and middle 90 kg models. Retain failures before the estimate and compare the actual last second of foot support.

## Reproduce

Use the private runs from [the earlier estimate](nine-observe.md), [revised return](nine-revised.md), [bias comparison](nine-bias.md) and [stance comparison](nine-recovery.md). Choose fresh output paths.

```powershell
$env:PYTHONPATH="tmp/pose-study"
$env:OPENBLAS_NUM_THREADS=1
python -B -m scripts.nine_same_request --folder tmp/same-repeat
python -B -m scripts.nine_warning --stance tmp/stance-repeat --bias tmp/bias-repeat --revised tmp/revised-repeat --infer tmp/infer-repeat --same tmp/same-repeat --output tmp/warning-repeat.json
python -B -m unittest scripts.test_nine_warning
```
