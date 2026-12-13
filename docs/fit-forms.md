# How much does a size label leave out?

**The same D5 label covers different torso shapes.** In two contrasting D5 groups, the deeper group's median waist was 15 mm narrower and 26 mm deeper. The labels describe waist circumference and back length. For the drawing, keep the widths, depths and landmark heights visible separately.

## Five examples for the drawing

Each row combines group medians in millimetres. These are synthetic forms for an unoccupied, non-load-bearing illustration. They describe no individual. The two extra D5 groups are subsets of D5.

| Label | Records | Waist width × depth | Waist circumference | Chest width × depth | Back length | Shoulder height above navel |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| C6 | 301 | 305 × 212 | 861 | 284 × 238 | 482 | 383 |
| D5 | 517 | 326 × 234 | 938 | 285 × 254 | 460 | 374 |
| D4 | 277 | 322 × 233 | 930 | 280 × 260 | 435 | 361 |
| D5 wider | 130 | 332 × 223 | 929 | 287.5 × 253 | 460 | 374 |
| D5 deeper | 130 | 317 × 249 | 945.5 | 282 × 256.5 | 460.5 | 374 |

The two D5 subsets deliberately contrast low and high ratios of waist depth to width. We included the bottom and top quarters, counting ties at each cutoff. Their median circumferences differ by 16.5 mm. This comparison alone cannot separate the effect of label rounding from other variation.

## What if both measurements match exactly?

Across the 5,428 [survey records](fit-study.md), 808 records belonged to at least one pair with the same recorded waist circumference and back length to the millimetre. The 434 distinct pairs still differed in the other measurements. Each pair counts once, so larger groups contribute more pairs. The pairs are not independent. Differences can include measurement error.

| Measurement | D5 10th–90th percentile | Median absolute difference in exact pairs | 90th percentile of absolute difference |
| --- | ---: | ---: | ---: |
| Waist width | 310–341 mm | 8 mm | 23 mm |
| Waist depth | 220–253 mm | 9 mm | 23 mm |
| Chest width | 268–303 mm | 13 mm | 33 mm |
| Chest depth | 236–275 mm | 14.5 mm | 36 mm |
| Shoulder breadth | 370–429 mm | 20 mm | 54 mm |
| Shoulder height above navel | 353–397 mm | 15 mm | 38 mm |

Across the [grid](adjustment.md), 25 cells had at least 30 observations each, accounting for 5,216 records. We computed the 90th minus 10th percentile in each eligible cell and assigned that spread to each of its records. Median spreads were 31 mm in waist width, 32 mm in waist depth, 52 mm in shoulder breadth and 44 mm in shoulder height. Back length itself still spanned 21 mm by this measure.

## What the drawing assumes

The [survey handbook](https://mreed.umtri.umich.edu/Anthro/Hotzman_2011_ANSURIII_Measurements_a548497.pdf) defines the landmarks in §§6.4.2, 9, 24, 26–27, 51 and 86–91. Back length follows the surface from the back of the neck to waist level. Chest and shoulder heights here subtract each record's standing navel height before taking medians. Shoulder width is the seated distance between shoulder landmarks. Chest breadth was taken at full inspiration, and chest depth during quiet breathing.

These measurements do not specify one simultaneous pose, the shape of a cross-section, where its centre sits or how to join sections. An ellipse made from the two median diameters need not reproduce the measured circumference. The survey is a military sample. The forms cannot establish population coverage, pressure, reach, fit, load capacity or suitability for use.

## Evidence

The [protocol](../work/fit-forms-v1/protocol.json) was committed in `1cad30c5` before aggregation. The [script](../scripts/fit_forms.py) checked both pinned survey files in memory, selected measured masses from 60 through 120 kg inclusive and reproduced all 81 existing cell counts. It uses nearest-rank quantiles and averages the middle two observations for even medians. The [output](../project/fit-forms.json) stores aggregates only. The [offline tests](../scripts/test_fit_forms.py) cover label counts, tied ratios, pair weighting, landmark subtraction and agreement with earlier survey summaries.

```powershell
python -B -m unittest scripts.test_fit_forms
python -B -m scripts.fit_forms --output tmp/fit-forms-check.json
```
