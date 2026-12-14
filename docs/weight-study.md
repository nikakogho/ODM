# Could a wrong weight estimate explain the balance problem?

**Changing any one of nine equipment weights by up to 25% still leaves the short model at 60 kg out of balance in all 19 layouts.** With the original dimensions, even changing all nine together by up to 10% does not close the gap. Larger combined changes leave some results open.

Review the calipers and gear units first. They account for **18.96 kg of the estimated 35.337 kg upper load** and have the greatest influence in the comparison below. Both weights come from catalogue classes. Neither group has been selected or weighed as installed.

[Dashboard](http://127.0.0.1:8765/#carried) | [Mass ledger](carried-mass.md) | [Calculation results](../project/weight-report.json) | [Budget](../project/budget.json)

## Cost changes the priority

On 14 December 2026 [W.C. Branham listed the PFS47AF, item 4004-0222](https://www.wcbranham.com/brakes-caliper-disc/pneumatic-spring-applied-brakes/pfs47-series), at $677.28 each. Applying that price to the four entries in the [mass ledger](carried-mass.md) for this [catalogue family](r31-light-caliper-screen.md) gives **$2,709.12** for that group alone. That exceeds the old $2,000 project benchmark by $709.12 before other parts, delivery or taxes.

The recorded Flipsky purchases total $416.29. Adding those purchases to this hypothetical order gives $3,125.41. The full cost remains unknown. This calculation neither requires four of this model nor establishes a minimum feasible price. No spending is proposed. Next, trace the quantities and weights of both groups to their sources before carrying these assumptions into another design.

## What the virtual test covers

The person weighs 60 kg. The lower equipment estimate stays at 26.806 kg. We held the body split, support geometry, line length and adjustment limits fixed. The drive and power supply stay with the wearer. The [previous study](pair-clearance.md) supplies the original geometry and 18 variants with just one category reduced by 5% or 10% in each dimension. For each geometry we varied mass independently of size. All copies in a category change together.

The [earlier stress ranges](pack-offset.md) are illustrative. They have no assigned probabilities or measured tolerances. One failed case matters because the goal spans 60 to 120 kg. This study cannot say how every wearer would fare, establish fit, or validate physical use.

- At the nominal masses and original dimensions, the estimated upper centre falls at least 17.15 mm short of the required forward position using the hip reference and 31.72 mm using the waist reference. These figures are rounded.
- Each individual mass change was covered continuously in 50 intervals of one percentage point. All 19 geometries times nine categories times 50 intervals times two references gave a positive shortfall. The smallest bound was only **0.254 mm** after rounding, with a 10% smaller battery box and caliper mass down 24 to 25%. This is a model result, too small to interpret as practical clearance.
- For original dimensions only, three regions cover all nine masses varying together within 10% of nominal. Their smallest bound was 0.456 mm after rounding.

## Where the calculation is inconclusive

For a wider stress test each category was either 25% below or 25% above nominal. The table counts only those discrete combinations. A case can remain unresolved under one reference while the other rules it out. No unresolved case establishes a working layout.

| Dimensions | Motor pair | Cases | Hip unresolved | Waist unresolved | Both unresolved |
|---|---|---:|---:|---:|---:|
| Original | Varied | 512 | 39 | 0 | 0 |
| Battery 10% smaller | Varied | 512 | 161 | 18 | 18 |
| Gear units 10% smaller | Varied | 512 | 124 | 9 | 9 |
| Original | Fixed at 2.8 kg | 256 | 12 | 0 | 0 |
| Battery 10% smaller | Fixed at 2.8 kg | 256 | 72 | 6 | 6 |
| Gear units 10% smaller | Fixed at 2.8 kg | 256 | 53 | 1 | 1 |

We then held the motor pair at its listed family weight and fixed one more category at its original estimate. Each row below includes 128 combinations of the other seven categories across 19 geometries, or 2,432 cases. Fewer unresolved hip cases suggest a higher priority for checking that estimate. This ranking depends on the assumed ranges.

| Second category held fixed | Hip unresolved | Both unresolved |
|---|---:|---:|
| Calipers | 70 | 0 |
| Gear units | 138 | 0 |
| Drums | 194 | 0 |
| Battery | 198 | 0 |
| Limiters | 201 | 0 |
| Discs | 203 | 5 |
| Wiring and other electrical functions | 204 | 3 |
| Controller and cooling | 214 | 3 |

## How the bounds work

The [geometry calculation](../scripts/weight_cases.py) recomputes first moments, including losses where several groups compete for the same space. It takes the more favourable battery region. The optimistic forward moment is convex in the masses because each conflict subtracts the minimum of linear losses. The better of two convex upper bounds remains convex. This lets the mass interval calculation enclose intermediate values using corner moments. Height and depth may still come from different placements, which favours balance.

The [force calculation](../scripts/weight_bound.py) updates the upper fraction, total weight and gravity moments. The contact calculation splits the lower pitch range into 960 intervals and the midpoint disk into 16 height slices. Each slice limits the available depth and vertical lever arm. For weight W, depth D, vertical separation H and wall stiffness K, the normal reaction is W D / (H + W/K). The tensioned chord sets a lower limit on H. Its rest length plus W divided by twice the line stiffness bounds H above. Bounding the reaction on both sides removes the earlier allowance of zero force at unfavourable angles. This explains the tighter nominal shortfall compared with the previous study.

We maximise the wall moment within these bounds and the two contact shares. Inverting the joint law gives the minimum relative pitch required. Within the tested window the upper gravity envelope has a smaller slope than the joint stiffness. Beyond that window the spring dominates. The script checks these conditions before using the minimum pitch to bound the residual. Dividing the deficit by gravity times the largest upper equipment mass gives a conservative distance. Zero or a negative result is inconclusive.

The [checks](../scripts/test_weight_study.py) include independent force evaluations, known static solutions with changed masses, nominal geometry comparisons and doubled resolution for the closest interval. The report records input hashes. Use a fresh output path.

```sh
python -B -m scripts.weight_report --output tmp/new-weight.json
python -B -m unittest scripts.test_weight_study scripts.test_mass_evidence
```
