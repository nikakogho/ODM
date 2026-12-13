# Can lighter equipment recover the contact margin?

**Yes in the static model, if the layout is matched to the equipment.** At 40 kg of equipment the [original layout](contact-mass.md) passed 48 of 54 cases. The revised virtual layout passed all 54. Its worst row share rose from −4.44% to 15.32%, above the original 10% threshold. The same layout covered both 60 and 120 kg surrogate endpoints without readjustment.

The 40 kg example illustrates the difference. It is not a chosen equipment target. None of these masses describes the wearer.

## What was held fixed

The [protocol](../work/contact-centre-v1/protocol.json) was committed in `6561fa13` before this run. The only variable was the common vertical translation of the two ideal wall contact rows. Row spacing, equipment and surrogate centres of mass, all other geometry and every admission threshold stayed fixed. Every comparison used one translation for all of its cases. There was no tracking or movement of the contact rows during a case.

| Equipment masses included | Shared layout within each comparison | Cases meeting all checks | Worst share |
| --- | --- | ---: | ---: |
| Each of eight masses separately | Eight different layouts | 54 / 54 each | 14.97% to 16.27% |
| All eight together | One layout | 369 / 432 | −10.31% |
| Six masses from 20 kg through the original | One layout | 297 / 324 | −1.89% |

A negative share requires a pulling reaction from the wall. Even the layout that maximises the worst share cannot meet the threshold across either multi-mass set. The pass counts describe those specific layouts. The optimisation did not maximise counts.

## Why the comparison is decisive within this model

For a fixed pose, the external moment and wall force determine the required centre of pressure. If both rows move up by a fraction *d* of their spacing, the lower row's share increases by *d* and the upper row's share decreases by *d*. Let *a* and *b* be the smallest and largest initial lower shares over the cases. The two worst shares after translation are *a + d* and *1 − b − d*. Their minimum is greatest when they are equal. The best possible minimum is therefore *(1 − b + a) / 2*.

The [replay](../scripts/contact_centre.py) checked all original results and solved every changed case with the separate-body solver. The largest difference from the independently predicted share was below 2 × 10⁻¹⁴. [Full results](../work/contact-centre-v1/summary.json) include the original pose indices for failures. The controls perturb the optimum, check synthetic counterexamples and rerun the comparison.

## Decision

Keep the mass-specific comparison as a candidate for an unoccupied model. Do not set a minimum equipment weight or assume the wearer must move the contact rows. The next constraint is whether physically available space permits those contacts once an actual equipment mass distribution is known. A different weight distribution could change the result. The model has no packaging limits, measured compliance, slip, rolling losses or dynamic stability. The two surrogate masses share one body geometry. Physical fit and human use remain unverified.

Run with NumPy installed from the repository root. Supply a new output filename.

```powershell
python -B -m scripts.contact_centre --output centre-check.tmp
python -B -m unittest scripts.test_contact_centre
```
