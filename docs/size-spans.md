# Could more base sizes make adjustment easier?

**Keep three groups in the virtual design comparison.** A simple three-group rule reduced the largest remaining range to 73.6% of its original span. Even the best possible two-group assignment needs 86.8%. Extra groups also create more chances to select a group whose measured range misses a dimension. Keep independent adjustment at donning and test the cost of carrying more sizes before choosing a layout.

[Dashboard](http://127.0.0.1:8765/#overview) | [Aggregate results](../project/size-spans.json) | [Method](../scripts/size_spans.py) | [Earlier size study](fit-study.md) | [Balance check](torso-hold.md)

The [second-choice check](size-choice.md) revisits missed records and stock costs. The [panel comparison](panel-spans.md) finds a smaller benefit from a third group in the drawing.

## What the percentages mean

For each group, measure the span from smallest to largest waist circumference, thigh circumference and back waist length. Divide each by its full-sample span. Report the largest fraction across all dimensions and groups. A smaller value means less variation within a group on this measure. It gives all three dimensions equal weight relative to their observed ranges. It is sensitive to extreme records.

We reused the [same paired survey](body-sizes.md) of 5,428 records from 60 to 120 kg, keeping all rows. Equipment mass is separate. Each column below reports the largest span for that measurement across groups. The three maxima can come from different groups.

| Selection rule | Waist span | Thigh span | Back span | Largest fraction |
| --- | ---: | ---: | ---: | ---: |
| One group | 670 mm | 393 mm | 212 mm | 100% |
| Two by stature, best cut | 652 mm | 379 mm | 204 mm | 97.3% |
| Two by mass, best cut | 586 mm | 326 mm | 190 mm | 89.6% |
| Two by thigh and back, midpoint | 556 mm | 319 mm | 184 mm | 86.8% |
| Three by thigh and back, two fitted cuts | 493 mm | 280 mm | 155 mm | 73.6% |

Neither a body measurement span nor a smaller fraction specifies strap travel or predicts fit. The data do not locate an attachment on a real wearer. A group here is a set of records. No stock harness or physical size corresponds to it.

## Why two groups cannot do better on these records

Scale each dimension from zero to one. If both groups are to span less than one, opposite extremes of each measurement must go to different groups. Fix the waist direction to remove mirror duplicates. There are four ways to assign the remaining extremes. In each orientation one group must reach the low end of every oriented dimension, the other the high end.

For each record compute its largest coordinate distance from each of those two corners. Its nearer corner gives a lower bound on the width needed, and assigning it there attains that bound for that orientation. Taking the largest such distance across records, then the smallest result across orientations, gives 184/212. Exhaustive small examples check the calculation. Many assignments tie.

## How we chose the groups

The two-group rule adds the normalized thigh and back measurements and splits at one. It assigned 3,555 and 1,873 records and matched the unrestricted bound. We still score waist in both groups.

For three groups the same sum has cuts near 0.903 and 1.226, producing groups of 2,746, 2,169 and 513. Exact integer scores and thresholds are in the saved results. We tested single measurements, mass, stature and sums of normalized dimensions. At each trial width we took the longest prefix of the sorted records that fit all three spans, keeping ties together, and repeated for the next group. Extending a prefix cannot make the remaining records harder to cover. Binary search gives the smallest feasible width for each ordering. The three-group result is the best of these orderings. We have no unrestricted three-group optimum.

## What could reverse the result?

We froze the two rules. We then allowed each selection reading to differ independently by up to the specified amount in either direction. Each record counts in every group it could select, using its original body dimensions to measure spans. The error amounts are illustrative. There are no repeatability measurements for this project.

| Uncertainty per reading | Two groups | Three groups | Records that could change group under the three-group rule |
| --- | ---: | ---: | ---: |
| None | 86.8% | 73.6% | 0 |
| ±1 mm | 86.8% | 81.1% | 196 |
| ±5 mm | 90.1% | 81.1% | 945 |
| ±10 mm | 90.1% | 86.8% | 1,831 |
| ±23 mm | 90.8% | 95.2% | 3,996 |

On a 1 mm grid, the three-group rule first lost its advantage over the ideal two-group result at ±9 mm. Against the two-group midpoint with the same uncertainty, the first reversal was at ±23 mm. These are properties of the chosen cutoffs and sample.

## Check on records left out of the calculation

We split the pinned survey into five folds by hashing row order. For each fold, the other four determined normalization, cutoffs and the observed ranges inside each group. We scored each omitted record once without widening a range first. This is a check within the same survey after choosing the score. It cannot establish performance in a different population.

| Groups | Outside the selected group's ranges | Outside every group's ranges |
| --- | ---: | ---: |
| One | 5 | 5 |
| Two | 11 | 8 |
| Three | 17 | 10 |

For seven of the 17 three-group misses another group contained all three dimensions. In a separate check we widened each assigned group's spans to include the omitted records. The worst fraction for three groups ranged from 73.6% to 81.1% across folds. A useful next comparison is a second choice for borderline cases against the added cost of stocking another size. This must keep base size selection separate from adjusting a particular harness.

## Reproduce

The generator uses NumPy and the existing survey reader, which verifies both pinned file hashes. Only aggregates are saved. The tests run offline.

```sh
python -B -m scripts.size_spans --output tmp/check-size-spans.json
python -B -m unittest scripts.test_size_spans
```
