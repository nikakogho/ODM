# Does the return still work with 32 m? (#586)

**Both virtual trips finished at 24 seconds, with little wall force left.** In the last second the minimum was 0.41 to 0.44 N, about a quarter of the 10 m result. The 50 m controls still stop at 22 seconds. Both new runs briefly lost floor contact twice after landing. This comparison covers the same half-metre exercise with more inventory on board. Usable range remains unknown.

[Recorded results for 32 m and the original 50 m controls](../project/nine-range-motion.json)

| Step ms | Rise mm | Foot force at 22 s, N | Time off floor after landing, ms | Lowest wall force in final second, N | Lowest floor force as % of initial |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0.25 | 509.09 | 19.94 | 55.0 | 0.441 | 99.67 |
| 0.50 | 509.09 | 20.04 | 52.5 | 0.410 | 99.67 |

Each stationary reading at 22 seconds led to one accepted flat endpoint with only one contact row supporting it. The inferred foot position gave 0.750 and 0.719 N of projected wall force. Repeating the calculation with the true simulated foot position gave 0.441 and 0.411 N. This difference is large compared with the remaining wall force. Both rear-edge candidates still failed the wall criterion. The [10 m case](nine-stock-motion.md) retained at least 1.65 N. At 50 m the flat and rear-edge candidates both predicted zero wall force at both step sizes.

The first 50 ms of landing gave floor impulses of 2.545 and 2.563 N s. The corresponding peaks were 2,051 and 1,058 N. Peak force remains sensitive to the numerical time step. Deployed inventory varied from 2.51510 to 3.02077 m per side across both runs.

## What the pair tests

The [32 m comparison](nine-stock-scope.md) comes from an [earlier provisional inventory](nine-inventory-scope.md). It assigns 16 m per side before any extra allowance. At the archived 82 g per metre, that leaves the 120 kg wearer carrying 29.0355 kg of equipment. The [10 m sensitivity](nine-stock-motion.md) uses 27.2315 kg and the [50 m control](nine-tall.md) uses 30.5115 kg. All three use the tall drawing and the same revised frame.

We removed 1.476 kg from the original lower centre before frame transfer, re-centred the lower mass and applied the same diagonal inertia correction as in the 10 m case. The upper mass, drive, power model and geometry relative to the joint are fixed. We recalculated full support and reverse lengths for the changed mass. Both fresh runs used the original estimator, positive wall criterion and stop rules. The 50 m standing check reproduced exactly and both archived motion summaries matched the controls in the 10 m report.

The 32 m standing heel margin is 24.52 mm. The outward static state at 99.5% simulated line support has stationary floor contact and a unique pitch reading. It fails the unique final equilibrium check. The reverse static state at the same share passes and supplies the moving return reference, following the same rule in all three comparisons.

The calculation checks virtual deployment every solver tick. It represents carried inventory as a fixed point mass, with no separate moving material distribution or validated storage geometry. Required reserve and total physical inventory remain unknown. One body, one wearer mass and a half-metre climb cannot establish performance over other wearers or routes.

## Reproduce

Use the archived controls from [#533](nine-tall.md), the original contact environment and fresh output paths. The generator runs one pair with two workers.

```powershell
$env:PYTHONPATH='tmp/pose-study'
$env:OPENBLAS_NUM_THREADS='1'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_range_motion --generate tmp/range-motion/repeat
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_range_motion --folder tmp/range-motion/repeat --output tmp/range-motion/check.json
.venv-contact-dev/Scripts/python.exe -B -m unittest scripts.test_nine_range_motion
```
