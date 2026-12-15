# Does wall force also disappear in the 10 m case? (#600)

**No zero wall readings appeared on either grid from first floor contact through 24 seconds.** The minimum was about 0.70 N during transfer back onto the floor. Both 32 m runs reached zero three times during that same phase. The 10 m result depends on the original lower mass location and the short simulated trip. Two floor interruptions remain with either inventory.

| Carried m | Step ms | Minimum wall force during transfer, N | Time at zero wall force, ms | Minimum wall force in final hold, N | Time off floor after landing, ms | First 250 ms floor impulse, N s |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 | 0.25 | 0.698 | 0 | 1.676 | 54.75 | 4.479 |
| 10 | 0.50 | 0.703 | 0 | 1.652 | 53.50 | 4.488 |
| 32 | 0.25 | 0 | 74.75 | 0.441 | 55.00 | 4.506 |
| 32 | 0.50 | 0 | 56.50 | 0.410 | 52.50 | 4.522 |

The 10 m minima occurred at 22.72225 and 22.72200 s. Both fall between the 100 ms readings in the earlier summary. That slower sampling caught only one zero reading across both 32 m runs. The wall force comparison here uses all 4,000 fine or 2,000 coarse solver ticks during the transition.

At 10 m the first 250 ms floor peaks were 1,125 and 762 N. The largest peaks came later during transfer, reaching 3,143 and 1,901 N. Floor impulse during the one-second transfer was 546.51 and 547.28 N s. The grids give similar accumulated loads but different instantaneous peaks. Neither the peak nor its time is established reliably.

## What was compared

The [10 m replay](nine-stock-motion.md) carried 27.2315 kg in the model and the [32 m replay](nine-range-landing.md) carried 29.0355 kg. Each used the same 120 kg tall drawing, fixed virtual mass allocation rule, controller, contact model and return criteria. The freshly recorded 10 m runs reproduced both original raw payload hashes, their summaries and the 50 m controls exactly. We reused the published 32 m results without rerunning them.

Each wall reading is the total normal reaction at one solver tick. The transfer includes the tick at 22 s and excludes 23 s. The final hold runs from 23 to 24 s. We also checked the 24 s endpoint separately. Zero reaction does not measure a physical gap. Positive readings at discrete ticks cannot prove uninterrupted support in real time.

Floor impulse sums each vertical reaction times its step duration, starting at the first positive return reading above 0.0000001 N. The 250 ms window includes the two interruptions and continued support after contact returns. The [report](../project/nine-light-landing.json) preserves the first 500 ms of floor force, every 10 m wall reading during transfer, window totals and the paired zero-force intervals.

The 10 m comparison covers only the preattached half-metre exercise. It falls short of the [provisional 16 m per side](nine-inventory-scope.md). Neither inventory establishes required reserve, achievable route length, fitted storage or physical suitability.

## Reproduce

Use the same contact environment and original 50 m control archives as [#576](nine-stock-motion.md). Choose fresh output paths. Only the paired 10 m cases run.

```powershell
$env:PYTHONPATH='tmp/pose-study'
$env:OPENBLAS_NUM_THREADS='1'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_light_landing --generate tmp/light-landing/repeat
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_light_landing --folder tmp/light-landing/repeat --output tmp/light-landing/check.json
.venv-contact-dev/Scripts/python.exe -B -m unittest scripts.test_nine_light_landing
```
