# Does the tall return still finish with the mass behind the hips?

**Both shifted runs finished at 24 seconds. The placement stays rejected.** The [extended harness check](../project/nine-offset-guard.json) found seven tall frames in which the left box crossed the left thigh band. Both mesh resolutions agreed. The motion model tests the mass change alone and cannot detect those crossings.

[Paired returns](../project/nine-offset-motion.json) | [Frozen mass assumptions](nine-offset-shift.md) | [10 m control](nine-stock-motion.md) | [Calculation](../scripts/nine_offset_motion.py) | [Checks](../scripts/test_nine_offset_motion.py)

## What happened on the return

The shifted case rose 509.01 mm at both time steps. The minimum wall force increased during both the final transfer and the hold. Every solver sample retained positive wall force throughout those two intervals. The two brief losses of floor contact after touchdown still occurred at the same ticks as in the [original 10 m recordings](../project/nine-light-landing.json).

| Step | Mass case | Minimum wall force, 22–23 s | Minimum wall force, 23–24 s | Time off floor after touchdown | First 250 ms floor impulse |
| --- | --- | ---: | ---: | ---: | ---: |
| 0.25 ms | Original | 0.698 N | 1.676 N | 54.75 ms | 4.479 N·s |
| 0.25 ms | Shifted | 2.420 N | 3.409 N | 54.75 ms | 4.470 N·s |
| 0.50 ms | Original | 0.703 N | 1.652 N | 53.50 ms | 4.488 N·s |
| 0.50 ms | Shifted | 2.425 N | 3.385 N | 53.50 ms | 4.479 N·s |

The largest return force changed from 1,988 N at the coarser step to 2,896 N at the finer step. These peaks remain sensitive to time resolution. At the 22 second reading, the shifted sole coordinate was about 0.231 mm closer to the wall than in the original run. The change in mass centre alone does not predict this displacement.

## What changed

We used each time step's own 22 second reading from the original tall 120 kg, 10 m run. We froze that split throughout the comparison. About 0.32550 kg moves from the original lower mass point to a uniform pair of virtual envelopes totalling 1.90 L. The remaining 0.49450 kg stays at the original point. Gear remains 27.2315 kg and includes the same drive and power allowances.

The mass centre of the stored portion moves about 141.6 mm rearward and 13.5 mm upward. The lower segment as a whole moves its centre only 0.630 mm rearward and 0.060 mm upward. We transformed the shift from standing coordinates into the lower segment's frame and preserved the joint-relative positions of the line and wall contacts. The foot geometry is already relative to the joint.

The lower pitch inertia rises from 6.492968 to 6.500798 kg·m², including the uniform spread. The sagittal solver uses only this inertia axis. The other two values in the saved body remain unchanged and cannot support a sideways stability claim. Both static comparisons reproduce the expected heel margin change from 24.142 to 23.829 mm.

Each shifted case has its own static reference lengths, recomputed with the same full-support and reverse procedures. The motion schedule, pitch estimator, friction, contact requirements and stop rules stay unchanged. No enclosure mass, changing distribution during travel or measured packing enters these runs.

## Reproduce

Use the contact environment and original archived inputs. Choose fresh output paths. Recording uses two single-threaded workers.

```powershell
$env:PYTHONPATH='tmp/pose-study'
$env:OPENBLAS_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
$env:NUMEXPR_NUM_THREADS='1'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_offset_motion --generate tmp/offset-motion/repeat
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_offset_motion --folder tmp/offset-motion/repeat --output tmp/offset-motion/check.json
.venv-contact-dev/Scripts/python.exe -B -m unittest scripts.test_nine_offset_motion
```
