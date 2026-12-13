# Do the five drawings hide other overlaps?

**Yes. With separate waist width and depth, 1,535 of 5,428 drawings had at least one surface crossing (28.3%).** The [five examples](fit-shell.md) used to revise the drawing all missed these cases. With a fixed waist ratio, 3,465 drawings had a crossing (63.8%).

| Which drawings had contact for the same input? | Survey records |
| --- | ---: |
| Both versions | 1,487 |
| Separate dimensions only | 48 |
| Fixed ratio only | 1,978 |
| Neither version | 1,915 |
| **Total** | **5,428** |

**Keep separate waist dimensions for the next drawing comparison.** They reduced the total number of drawings with contact by 1,930, but 48 records changed in the opposite direction. The inner liner accounted for most of the remaining overlaps. The shoulder region had more overlaps with separate dimensions.

| Region with contact | Separate dimensions | Fixed ratio |
| --- | ---: | ---: |
| Waist surround | 1,314 | 3,348 |
| Shoulder yoke | 311 | 256 |
| Back panel | 17 | 83 |

Every waist contact included the inner liner. Region counts can overlap. All drawings counted as having contact included at least one crossing, so excluding cases with only a touch would leave these totals unchanged. A lack of intersections could also mean a large gap. The comparison does not establish which drawing would fit a person.

## What was compared

The [protocol](../work/fit-sweep-v1/protocol.json) was pinned in `a2804e62` before running the comparison. We kept each survey record's dimensions together, using the [same measurements](fit-forms.md) as the five median drawings. The hashes of both survey files, all 81 grid counts and the drawing and audit code were checked. No individual inputs or results were saved.

All 5,428 records in the 60–120 kg sample had positive dimensions and strictly ordered torso sections from waist to shoulder. Both modes completed for every record, giving 10,856 drawings with no exclusions or model errors. This is the same survey used to develop the examples and the fixed ratio.

Each record produces two versions of the same unoccupied drawing. The torso, shoulder height and model rules stay fixed. Independent mode uses the measured waist width and depth. Linked mode chooses the best scale for the [fixed ratio](waist-shape.md) of 0.776504298. This ratio minimizes the largest waist dimension error on the same survey. The drawing also uses waist dimensions to position parts above the waist, so the comparison affects more than the band.

The [surface check](../desk/fit-intersections.js) compares each non-torso triangle against the torso group, including the base and neck cap. Any crossing, touch or coplanar overlap within a projection tolerance of 0.0000001 mm counts once per drawing. A fully enclosed part can escape detection. This check omits contacts between vest parts, motion, clothing, pressure and any physical fit assessment.

## Reproduction

The [Python coordinator](../scripts/fit_sweep.py) reads the pinned survey into memory and passes only measurements to up to six [Node workers](../scripts/fit_sweep.js) through standard input. They return aggregate counts. The [saved summary](../work/fit-sweep-v1/summary.json) records both the compared drawings and exclusions. The first two commands run offline. The third needs network access for the survey and a fresh output path.

```powershell
node --test scripts/test_fit_sweep.js scripts/test_fit_intersections.js
python -B -m unittest scripts.test_fit_sweep
python -B -m scripts.fit_sweep --output tmp/fit-sweep-check.json
```
