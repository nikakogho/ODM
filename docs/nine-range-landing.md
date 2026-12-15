# What happened after the first landing? (#590)

**The floor force accumulated over 250 ms agrees within 0.4% across the two time steps. The peaks do not.** A later transfer of weight back to the floor produced the largest peak in each run. During that transfer the wall reaction fell to zero three times on both grids. The floor remained loaded, and the wall reaction was positive again for the final hold.

The [original 32 m return](nine-range-motion.md) still meets its completion criterion. That criterion checks the projected endpoint and the final hold. It does not require uninterrupted wall reaction throughout the preceding transfer. Zero reaction describes force. We did not measure a spatial gap from the wall.

## The first 50 ms missed a second floor interruption

Each column below sums floor force over time starting with the first contact reading. Units are N s. A longer window includes ordinary support as well as initial contact and subsequent returns to the floor.

| Elapsed ms | 0.25 ms step | 0.50 ms step |
| ---: | ---: | ---: |
| 10 | 0.631 | 0.636 |
| 25 | 1.186 | 1.195 |
| 50 | 2.545 | 2.563 |
| 100 | 3.526 | 3.535 |
| 150 | 3.710 | 3.722 |
| 200 | 3.886 | 3.894 |
| 250 | 4.506 | 4.522 |
| 500 | 9.638 | 9.678 |

On the fine grid, floor contact broke from 0.50 to 7.25 ms and from 90.50 to 138.75 ms after first touch. On the coarse grid the gaps were 1.00 to 5.50 and 90.00 to 138.00 ms. The first 250 ms therefore includes both interruptions and all three periods of floor contact. The next 250 ms alone adds 5.132 and 5.155 N s of continued support during approach. Counting that extra impulse as another impact would be misleading.

## The largest peak came later

The first 250 ms reached 2,051 N on the fine grid and 1,058 N on the coarse grid. At 22.77125 and 22.76950 s the respective peaks reached 3,230 and 2,020 N as force shifted from the front sole edge to the rear. Both events occurred while the foot remained in sticking contact. The pattern of loaded edges changed 18 and 14 times during the 22 to 23 s transfer. A separate 50 ms comparison from 22.75 to 22.80 s, chosen after seeing the coarse peak, gives 49.551 and 49.566 N s. The near agreement in integrated load does not establish a reliable peak or the exact time of the edge shift.

| Step ms | Transfer impulse, 22 to 23 s, N s | Hold impulse, 23 to 24 s, N s | Floor at 24 s, N | Wall at 24 s, N |
| ---: | ---: | ---: | ---: | ---: |
| 0.25 | 554.734 | 1,379.558 | 1,377.777 | 0.441 |
| 0.50 | 555.638 | 1,379.596 | 1,377.775 | 0.410 |

We checked every recorded step from first touch through the last interval ending at 24 s. The following times in seconds are the only intervals with exactly zero total wall reaction. The left endpoint is included and the right endpoint is excluded.

| Step ms | First | Second | Third | Total ms |
| ---: | --- | --- | --- | ---: |
| 0.25 | 22.71150 to 22.73625 | 22.77650 to 22.80550 | 22.83275 to 22.85375 | 74.75 |
| 0.50 | 22.71100 to 22.73600 | 22.77500 to 22.79900 | 22.82900 to 22.83650 | 56.50 |

The two grids agree on the count but differ by 18.25 ms in total duration. Sampling every 100 ms from 22 s catches a zero at 22.8 s on the fine grid and misses all three on the coarse grid. Sparse positive readings cannot establish uninterrupted support.

## How to read the measurements

Both instrumented returns reproduced the [32 m study](nine-range-motion.md) exactly, including both raw replay hashes, original 50 m control summaries, early landing metrics, final holds and stops. The model used the same synthetic tall body at 120 kg plus 29.0355 kg of equipment. No schedule, contact rule or target criterion changed.

Time zero in each comparison is the first solver reaction above 0.0000001 N on return. That falls at 21.37425 and 21.37450 s on the two grids. Small positive pre-step gaps remain possible because the solver computes the following interval. A first reading is neither the exact time of geometric contact nor necessarily the maximum force.

The [report](../project/nine-range-landing.json) retains every floor reaction for the first 500 ms, each uninterrupted contact, gaps, snapshots and cumulative totals. Each impulse sums vertical reactions multiplied by the time step, including zero during free intervals. A window counts its start and excludes its end. The final state at 24 s adds no extra step. Rear and front refer to edges of the sagittal sole. Floor work already includes the step duration and friction.

Two grids provide a comparison only. The model cannot establish a physical peak, a safe landing or a wearable design.

## Reproduce

Use the [original contact environment and archived controls](nine-range-motion.md) and new output paths. Recording uses two workers.

```powershell
$env:PYTHONPATH='tmp/pose-study'
$env:OPENBLAS_NUM_THREADS='1'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_range_landing --generate tmp/range-landing/repeat
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_range_landing --folder tmp/range-landing/repeat --output tmp/range-landing/check.json
.venv-contact-dev/Scripts/python.exe -B -m unittest scripts.test_nine_range_landing
```
