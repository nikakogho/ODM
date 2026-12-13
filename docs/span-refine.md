# What changed at half the timestep?

**Both controls held. Both models with changed balance still tilted.** All four comparisons met the energy, rise, tension and outcome checks. The overall verification failed because the 120 kg recording contains conflicting fault labels at 4.00 s.

| Simulated mass and condition | First recorded tilt at both steps | Final rise difference | Peak tension difference | New recording |
| --- | ---: | ---: | ---: | --- |
| 110 kg control | None | 0.0018 mm | 0.015 N | 519 paired readings |
| 120 kg control | None | 0.0015 mm | 0.013 N | 515 pairs and an exact duplicate final frame |
| 110 kg changed | 5.28 s | 0.0715 mm | 0.075 N | 461 pairs, final pose 11 ms later |
| 120 kg changed | 4.00 s | 0.0040 mm | 0.439 N | Fault labels disagree |

The [prescribed limits](../work/span-refine-v1/protocol.json) were 2 mm and 2 N. Both changed cases lost wall contact, fell below the minimum force share and reached the model’s utilization limit. Their final rise describes the position after a fault. Neither completed the climb. The reported fault hold does not demonstrate an effective stop.

## Why the overall check failed

The strict checker stopped at frame 200 of the changed 120 kg run. It preserved the rejection in the [summary](../work/span-refine-v1/summary.json) as `Sampled states disagree`. The corresponding `lower_zero_s` remains null because the check stopped before computing it.

A [separate offline test](../scripts/test_span_refine.py) reads the intact, hash-checked log. Here is the disagreement it found.

| Time | Frame | Supervisor reading |
| ---: | --- | --- |
| 3.98 s | Ascent, no fault | Ascent, no fault |
| 4.00 s | Ascent, no fault | Fault stop, tilt limit |
| 4.02 s | Fault stop, tilt limit | Fault stop, tilt limit |

Only the 4.00 s pair disagrees on the fault code. All 394 pairs match on time, centre of mass and velocity. The two reconstructed reactions sum to the recorded wall force in every pair. The first zero lower reaction appears at 2.18 s. The last sensor reading is at 7.86 s and the final pose is 3.625 ms later. This diagnosis supplies no missing reading and leaves the original rejection intact.

## What this checks

The [protocol](../work/span-refine-v1/protocol.json) was committed in `fbd77d4f` before the runs. The model adds 66.743 kg of estimated equipment to each person mass. At each mass one control starts in the prepared balance and a second run adds the same [turning moment](span-disturbance.md) as before. The model applies the change to the lower body from 1.50 s, increases it over one second and holds it. The controller, geometry and initial settings stay fixed within each pair. At each mass the first 76 saved frames through 1.50 s matched exactly.

The [four new runs](../work/span-refine-v1/summary.json) advance in 0.125 ms steps. Each controller update spans 40 steps and each regular output spans 160. The 0.25 ms references are the [110 kg control](../work/span-disturbance-v1/control-result.json), [120 kg control](../work/span-motion-v1/summary.json) and [two changed runs](../work/span-disturbance-v1/verified.json). Differences use the final rise at termination and peak tension on either line over the entire run. A fault can end at a different time from the last recorded reading.

The [earlier verification](span-disturbance.md) remains failed. Its coarser positive cases exceeded energy limits, and six earlier records lack complete tails. This comparison uses the saved 0.25 ms metrics and paired observations. It leaves those missing records unresolved. Two refinements of this simulation cannot establish physical stability, human fit or coverage between people.

## Rechecking the records

The [study script](../scripts/span_refine.py) saves complete traces before reduction. The [frame checker](../scripts/frame_audit.py) compares time, position, velocity and fault code at each paired observation. The contact check recomputes both forces from each lower-body pose and velocity, then compares their sum with the logged wall reaction. It never fills a missing sensor reading. The [tests](../scripts/test_span_refine.py) check the source digests, starts, event timing, angular impulse, step counts, energy limits and comparisons.

The first command checks the committed results. When the local traces are present, it also repeats the audit and rejects altered readings. The second command isolates the diagnostic check using the local 120 kg record. The third writes a fresh audit from the original logs in `tmp/span-motion-v1` and `tmp/span-refine-v1`. None of these commands integrates motion.

```powershell
python -B -m unittest scripts.test_span_refine
python -B -m unittest scripts.test_span_refine.StudyTests.test_observed_120kg_mismatch
python -B -m scripts.span_refine --output tmp/span-refine-audit.json
```
