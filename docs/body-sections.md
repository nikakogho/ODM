# Why do the thigh drawings overlap?

**Two circles at the recorded thigh circumference exceed the recorded hip breadth in 5,392 of 5,428 cases.** The median excess is 49.5 mm. That discrepancy can occur in a stationary drawing before any simulated movement. It cannot establish where real thighs touch.

## Change shape, preserve circumference

The test puts two identical, upright cross sections side by side, with their centres on the same horizontal line. Their combined width must fit inside one hip breadth with no gap required. The sections can just touch. Positive excess means even this arrangement is too wide. Negative excess means width is left over.

| Depth / width | Too wide | Within breadth | Median excess | 95th percentile | Largest excess |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1.0 (circle) | 5,392 | 36 | +49.5 mm | +84.3 mm | +122.1 mm |
| 1.1 | 5,114 | 314 | +30.3 mm | +63.0 mm | +98.4 mm |
| 1.2 | 4,069 | 1,359 | +12.6 mm | +43.9 mm | +76.4 mm |
| 1.3 | 2,217 | 3,211 | −4.0 mm | +26.1 mm | +56.1 mm |

At 1.3 the median changes sign, yet 2,217 drawings still exceed the width. A different cross section changes the apparent overlap. These four ratios are hypothetical comparisons. None determines the actual shape.

## What the measurements allow

The [ANSUR II handbook](https://github.com/jocimarcan/antopometric-database/blob/4ca9fd8286420e3ad6931c8651c71859ada38ac2/ANSURII-TR11-017.pdf) describes two distinct measurements. Standing hip breadth uses lateral buttock landmarks (§6.4.51). Right thigh circumference uses a tape perpendicular to the thigh at the gluteal fold with the legs apart (§6.4.79). Those landmarks do not define a common plane. The survey does not supply the paired contours, centre positions or posture in the moving drawing.

The calculation assumes equal left and right sections, no fore–aft offset, fixed orientation and an outer width limited to the recorded hip breadth. It tests that combination of assumptions only. A narrower pair can still intersect at fixed centres. The result gives no evidence of physical fit, movement clearance or support.

## Reproduction

The [script](../scripts/body_sections.py) reads the same pinned 60–120 kg survey sample in memory. It scores each paired record once per ratio. The [aggregate file](../project/body-sections.json) also adds median standing hip breadth in millimetres to the [seven earlier subgroup profiles](body-sizes.md), checking their counts and original medians. Those profiles are illustrative and play no role in the counts above.

At each ratio let P be the perimeter of an ellipse of width one. Signed excess equals twice the measured circumference divided by P, minus hip breadth. P equals π for a circle. For ellipses the script integrates arc length by midpoint quadrature. The inscribed and circumscribed 4,096-sided polygons of a unit circle remain inner and outer bounds after scaling to an ellipse. Both bounds gave identical width classifications for every record and ratio. The 95th percentile uses nearest rank.

```powershell
python -B -m scripts.body_sections --output project/body-sections.json
python -B -m unittest scripts.test_body_sections scripts.test_body_sizes
```
