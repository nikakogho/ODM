# What moves below the waist? (#592)

**The extra movement groups improve leg coverage. The four added hand conflicts change little for the legs.** The 734 drawing poses have 734 distinct pairs of thigh directions, rounded to seven decimals. Hip origins and foot orientations each have only one setting per drawing in pelvis coordinates. Foot positions do move.

The [marker conversion](../scripts/rig_poses.py) builds a new pelvis frame at each sample. It infers thigh direction from a waist proxy to the knee marker and shin direction from knee to ankle. The [drawing](../desk/rig-model.js) applies those directions at fixed hip offsets, scales segment lengths with stature and chooses twist geometrically. It keeps the feet aligned with the pelvis even though the recordings include toe and heel markers. The three drawings thus share the same leg angles.

The [loaded simulation](../scripts/continuous_climb.py) instead advances vertical and forward displacement and two pitch angles. Its lower segment moves as a unit. The recorded leg poses have no time correspondence to the simulated climb. In particular, the [line mass point](nine-lower-match.md) stays fixed relative to the lower segment. A volume attached to a moving thigh cannot assume the same mass path.

## How much does the sample miss?

For each of the 7,910 complete recorded frames, find the closest **single** sampled pose. Score a pose by the largest angular difference among the selected directions, either both thighs or both thighs and both shins. Use the best score over all sampled poses, including standing and the synthetic step. Lower scores mean closer directional coverage.

| Set | Recorded frames | Thighs, 95th percentile | Thighs, worst | All four, 95th percentile | All four, worst |
| --- | ---: | ---: | ---: | ---: | ---: |
| First 51 | 49 | 11.03° | 20.98° | 17.81° | 26.05° |
| With neighbouring frames, 122 | 120 | 10.90° | 20.16° | 17.67° | 25.73° |
| With other movement groups, 730 | 728 | 3.50° | 17.53° | 5.94° | 17.74° |
| With four hand conflicts, 734 | 732 | 3.50° | 17.53° | 5.94° | 17.74° |

The worst remaining frame for both comparisons is 3666 in 01_04. Back waist marker spacing there is 117.1 mm, versus 108.2 and 105.8 mm in its immediate neighbours and a complete-frame median of 99.7 mm for that clip. Because those markers define the coordinate frame, the discrepancy could partly reflect measurement variation. We kept this sample.

Use the 734 poses to screen alternatives, then check surviving lower volumes against the omitted complete frames. Directional coverage cannot establish clearance. Both clips describe the same performer. Neither sampling more densely nor changing the drawing establishes loaded motion or fit.

[Recorded groups](nine-pose-holdout.md) · [Missed window](nine-box-frames.md) · [Fourth frame](../project/nine-box-trim.json) · [Results](../project/nine-leg-coverage.json)

Run `python -B -m scripts.nine_leg_coverage` with the verified local CMU inputs and pose dependencies. Run `python -B -m unittest scripts.test_nine_leg_coverage` offline.
