# Does the layout still balance with an off-centre mass?

**No, when the geometry stays fixed.** The [centred study](contact-centre.md) reproduced in 432 of 432 cases with independent left and right forces. Moving only the virtual surrogate's centre of mass sideways by ±10 or ±25 mm defeated equilibrium in **all 1,728** off-centre cases. These offsets are sensitivity tests. They have no inferred relationship to a person's dimensions or movement.

| Static test | Centred | Off-centre | What changed |
| --- | ---: | ---: | --- |
| Fixed geometry | 432 / 432 | 0 / 1,728 | Only surrogate mass location |
| Relaxed geometry | 432 / 432 | 1,728 / 1,728 | Both bodies could also translate together in X, changing support lengths |

**Do not transfer the second result to fixed lengths.** The largest translation magnitude in the relaxed test was 13.35 mm. In the case with the largest length change, one segment lengthened by 2.18 mm and the other shortened by 2.04 mm. Each relaxed off-centre case required one longer segment. Nothing here predicts motion, stability or physical fit.

## Why the first test fails

The virtual wall supplies normal forces only. Write the upward components of the two line forces as V− and V+, with their difference D = V+ − V−. The masses p and e are the surrogate and equipment. The surrogate mass centre moves by d relative to its body. The whole assembly translates by t. Let s be the eye half-width and a the difference between the anchor and eye half-widths. Both are positive here.

- Vertical balance gives V+ + V− = (p + e)g.
- Balance of moments about the wall-normal axis through the moving eye midpoint gives sD = pgd.
- Horizontal balance, multiplied by the common vertical span, gives aD = t(p + e)g.

Consequently a nonzero d requires t = apd / [s(p + e)]. In the fixed test t is zero, so the equations conflict for any nonzero offset, including offsets smaller than those sampled. This is specific to the stated model. For example, setting a to zero removes that contradiction.

For pure translation at fixed height and orientation the two squared lengths are L₀² + t² ± 2at, where L₀ is their centred length. Their sum increases by 2t². Both original lengths cannot be preserved. The relaxed calculation asks only whether the remaining separate-body equations can balance after releasing those lengths.

## Numerical controls

The [protocol](../work/contact-lateral-v1/protocol.json) was committed in `c178b4ae` before the run. The [solver](../scripts/contact_lateral.py) uses 12 equations, three forces and three moments for each body. It fits 11 scalar forces independently. For this grid the matrix rank is ten. A checkerboard change to the four wall reactions leaves their row and column totals unchanged. If all totals are nonnegative, their outer product divided by the total supplies one feasible distribution. Individual point loads remain undetermined. The minimum force recorded for that distribution gives no lower bound for a particular point.

Each reconstructed component must fall below 10⁻⁷ in N for force or N·m for moment. The result file stores the largest absolute component numerically, without interpreting a mixture of units as a force. Each solution also needs nonnegative forces within numerical tolerance and a 10% minimum row share. The centred and mirror comparisons both agreed within 10⁻¹⁰ N. The relaxed off-centre solutions retained at least 14.97% on the lighter row.

An independent review confirmed the balance equations, length incompatibility and force ambiguity. The [saved aggregates](../work/contact-lateral-v1/summary.json) index the [original pose list](../work/contact-mass-v1/summary.json) from zero. Run from the repository root with NumPy and a fresh output filename.

```powershell
python -B -m scripts.contact_lateral --output lateral-replay.tmp
python -B -m unittest scripts.test_contact_lateral
```
