# Does a lighter inventory recover the tall 120 kg return? (#576)

**Yes, in both simulated runs.** With 3.28 kg removed from the lower assembly, both trips finished at 24 seconds under the original wall requirement. Only one wall contact row supports the predicted flat endpoint. Wall force fell as low as 1.65 N in the last second. Both runs still lost floor contact twice after landing. The original 30.51 kg case remains rejected.

[Paired observations, original stops and projected poses](../project/nine-stock-motion.json)

| Step ms | Rise mm | Foot force at 22 s, N | Time off floor after landing, ms | Lowest wall force in last second, N | Lowest floor force as % of initial |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0.25 | 509.05 | 19.73 | 54.75 | 1.676 | 99.66 |
| 0.50 | 509.05 | 19.81 | 53.50 | 1.652 | 99.66 |

The 22-second reading selected one admissible flat resting pose in each lighter run. Its projected wall force was 1.984 and 1.959 N, respectively. Repeating the calculation at the true simulated foot position gave 1.676 and 1.652 N. The rear-edge candidate stayed off the wall in both calculations. These small positive forces warrant a sensitivity check before treating the result as robust.

The first 50 ms of landing gave 2.536 and 2.538 N s of floor impulse. The peak changed from 1,125 to 762 N with time step, so the peak remains unresolved. Floor contact interruptions totalled 54.25 and 54.0 ms in the original runs up to their stops. The lighter cases provide no consistent improvement in those interruptions. The original model did not retain comparable landing impulses.

## What changed

The [original case](nine-tall.md) carries 30.5115 kg of equipment on the tall 120 kg model. It stands flat and passes the static reverse check. Both recorded trips stopped at 22 seconds with stationary foot readings of 20.13 and 20.21 N. The projected resting poses all had zero wall force. We recalculated the original standing case, then reconstructed both original motion summaries and projected targets from their archived traces. No new motion was needed for those controls.

For the sensitivity case, 10 m replaces 50 m in the virtual inventory. The accounting difference of 3.28 kg leaves 27.2315 kg of equipment. We removed a point mass at the original lower centre before frame transfer, matching the [independent mass check](nine-stock-moments.md). We shifted the lower centre, re-expressed joint, eye and wall contact coordinates, and adjusted the lower diagonal inertia by the parallel-axis theorem. All upper masses and their positions were fixed. The lower geometry relative to the joint stayed fixed. This model treats carried material as concentrated in one place throughout the trip.

The flat standing heel margin fell from 24.82 to 24.14 mm. At 99.5% simulated line support the outward static case changed from sticking to sliding. That direction fails the stationary-reading condition. The reverse case remained stationary and supplied the return reference in both comparisons. The updated model uses its own full-support and reverse lengths, as in the original procedure. The pitch estimator, positive wall force requirement, timings and stop rules stay fixed.

The model checks deployed length on each solver tick against 5 m per side. The observed range was 2.51519 to 3.02076 m per side in both cases. That is an inventory sensitivity only. The required standing reserve, fitted volume, equipment response and physical suitability remain unknown.

## Reproduce

Use the original environment and the local control archives from [#533](nine-tall.md). Choose fresh output paths. The generator uses two workers.

```powershell
$env:PYTHONPATH='tmp/pose-study'
$env:OPENBLAS_NUM_THREADS='1'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_stock_motion --generate tmp/stock-motion/repeat
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_stock_motion --folder tmp/stock-motion/repeat --output tmp/stock-motion/check.json
.venv-contact-dev/Scripts/python.exe -B -m unittest scripts.test_nine_stock_motion
```
