# Does the waist drawing match the measured circumference?

**The mannequin's waist perimeter was shorter than the recorded circumference in 5,422 of 5,428 cases.** The median shortfall was 49.6 mm. Even the drawn inner lining had a smaller perimeter than the recorded circumference in 1,140 cases (21.0%).

This exposes a limitation in the [revised drawing](fit-flare.md). The lining can clear the illustrated waist while the mannequin misses a third measurement from the same record. A circumference alone cannot reveal where a real surface lies or whether anything touches it.

## Could the number of polygon sides explain the difference?

We repeated the comparison using 4,096 sides to approximate the smooth ellipses. That changed individual perimeter estimates by less than 0.79 mm for the torso and 0.35 mm for the lining. The large discrepancy remained.

| Waist outline | Median signed difference | Mean absolute | 95th percentile absolute | Worst absolute | Recorded circumference ≥ outline |
| --- | ---: | ---: | ---: | ---: | ---: |
| Torso, 52 sides | −49.62 | 49.78 | 77.98 | 110.08 | 5,422 |
| Torso, 4,096 sides | −49.11 | 49.25 | 77.42 | 109.55 | 5,420 |
| Inner lining, 80 sides | +13.07 | 17.38 | 40.34 | 78.48 | 1,140 |
| Inner lining, 4,096 sides | +13.32 | 17.52 | 40.59 | 78.74 | 1,113 |

All differences are in millimetres. Signed difference means drawn perimeter minus recorded circumference. No exact ties occurred. At the finer resolution, 27 lining comparisons and two torso comparisons changed from negative to positive. None changed the other way. The percentile uses the nearest rank.

## Which measurements are comparable?

The [ANSUR II handbook, §§6.4.87–89](https://mreed.umtri.umich.edu/Anthro/Hotzman_2011_ANSURIII_Measurements_a548497.pdf#page=173) locates all three measurements at navel level. The survey uses calipers for breadth and depth and a tape for circumference. Depth is measured with the right hand on the chest. The measurements can therefore differ in posture and how the instrument contacts the body. This check cannot separate those effects from the assumption that the outline is elliptical.

At the drawing's waist plane, Y = 0, the [model](../desk/fit-model.js) uses half the measured width and half the measured depth as ellipse radii. The inner lining adds 10 mm to each radius. The [lower-edge variant](../desk/fit-flare.js) preserves this plane. The [calculation](../scripts/fit_perimeter.py) sums straight chords at equal angular intervals including the closing edge. It leaves the survey circumference out of the shape calculation.

The [protocol](../work/fit-perimeter-v1/protocol.json) uses the same hash-checked 60–120 kg sample and all 81 grid counts as the [full drawing comparison](fit-sweep.md). The [results](../work/fit-perimeter-v1/summary.json) contain only aggregates. Keep the illustration explicitly schematic until independent evidence describes the contour in a common pose.

The [offline tests](../scripts/test_fit_perimeter.py) check actual model vertices on a synthetic form, a circle, exact equality and the aggregate counts. The second command reads the pinned survey in memory and needs a fresh output path.

```powershell
python -B -m unittest scripts.test_fit_perimeter
python -B -m scripts.fit_perimeter --output tmp/fit-perimeter-check.json
```
