# Can we drive the 3D comparison with the recorded descent?

**The four planar replays reproduce the original records exactly.** This gives the spatial model the recorded motion of the drive at every step, including its speed. It also gives an electrical check on the same 28.16 kg simulation. The equipment mass is separate from the model wearer's mass.

[Summary and hashes](../project/nine-descent-input.json) | [Recorder](../scripts/nine_descent_input.py) | [Tests](../scripts/test_nine_descent_input.py) | [Earlier replay](nine-region-motion.md)

## Match the clocks

We record two arrays per run. At each input to the planar step we keep line length and speed, both segments' coordinates and rates, wall loads, line pull, floor load, sole gap and centre height. Separately, the electrical record covers each update interval. It ends one sample earlier because the final mechanical state has no following interval.

| Model | Step | States from 12 s through 24 s | First floor load | Suspended time after 12 s |
| --- | ---: | ---: | ---: | ---: |
| Short 60 kg | 0.25 ms | 48,001 | 21.3880 s | 9.3880 s |
| Short 60 kg | 0.50 ms | 24,001 | 21.3880 s | 9.3880 s |
| Tall 120 kg | 0.25 ms | 48,001 | 21.3745 s | 9.3745 s |
| Tall 120 kg | 0.50 ms | 24,001 | 21.3745 s | 9.3745 s |

The complete floor records and trip summaries must match the original byte hashes. We then check seven channels at every return sample and all ten position, rate and drive values at the [five earlier landmarks](nine-hold-state.md). Dividing consecutive lengths by the time step after subtraction gives an average over the interval. The recorded speed at a specific instant can differ. We retain both the observed rate and the maximum discrepancy.

## What this comparison can tell us

Prescribing the same drive history isolates how the two body models respond. A successful replay cannot establish that the drive would produce that history under different loads. The original simulation uses the larger storage shape, equal drives and the original electrical assumptions. These records do not establish a three-dimensional landing, actual battery behaviour or physical fit.

## Reproduce

Use a fresh local directory and output file. Intermediate arrays and simulation logs stay outside Git. The saved digests include the NumPy file headers.

```powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_descent_input --generate --folder tmp/descent-repeat --output tmp/descent-repeat.json
.venv-contact-dev/Scripts/python.exe -B -m unittest scripts.test_nine_descent_input
```
