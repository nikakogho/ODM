# Does the 10 m inventory change starting balance?

**All five recorded wearer and drawing combinations still clear the unloaded standing check.** Equipment falls from 30.5115 to 27.2315 kg, while the rear support margin decreases by 0.640–1.468 mm. The two original tall 120 kg runs stopped at 22 seconds. Starting balance alone cannot predict how the return ends.

[Saved moments](../project/nine-stock-moments.json) | [Calculation](../scripts/nine_stock_moments.py) | [Independent checks](../scripts/test_nine_stock_moments.py) | [Archived trips](nine-inventory-runs.md)

## Matched comparison

Each line represents two original recordings, one at 0.25 ms and one at 0.50 ms. The 50 m and 10 m columns are signed first moments of the lower segment about the joint in kg·m, followed by the heel margins in millimetres. The upper segment has the same mass, centre and inertia in both cases.

| Drawing and wearer | 50 m moment | 10 m moment | 50 m heel | 10 m heel | Original return |
| --- | ---: | ---: | ---: | ---: | --- |
| Short 60 kg | −0.6252 | −0.5653 | 5.434 | 4.029 | Both complete |
| Short 120 kg | −1.2279 | −1.1680 | 14.079 | 13.439 | Both complete |
| Tall 60 kg | −0.6242 | −0.5643 | 16.091 | 14.623 | Both complete |
| Tall 90 kg | −0.9255 | −0.8657 | 22.994 | 22.095 | Both complete |
| Tall 120 kg | −1.2269 | −1.1670 | 24.818 | 24.142 | No unique final equilibrium |

The removed mass was closer to the joint's vertical line than the original combined centre. Removing it moves the combined centre farther back even though the magnitude of the lower first moment decreases. The smallest remaining front margin is 181.936 mm.

## What changed

We matched each archived body by recording hash, profile, wearer mass and step size. The [original allocation](nine-stock.md) includes a 4.10 kg line allowance in the lower segment. The [10 m thought experiment](nine-stock-trade.md) leaves 0.82 kg there. Both the 8.56 kg drive-pair allowance and 1.4515 kg power-pack allowance remain on the wearer. The [difference between carried proxies, simulation and priced hardware](nine-drive-gap.md) remains unresolved.

The original lower vector points from the centre to the joint. Its negative projection at the flat angle gives the signed lever. We independently reconstructed that moment, both upper first moments and total moving mass against the revised LBD layout with its 10 mm shift. All ten records matched.

We removed 3.28 kg at the [lower centre before frame redistribution](../project/posture-path.json). Holding the original combined centre fixed would also remove part of the frame's moment. Instead, we subtracted the point mass's first moment and divided by the remaining lower mass. For diagonal inertia we subtracted the point's contribution about the old centre, then applied the parallel-axis correction to the new centre. This treats the removed mass as a point. Its true distribution is unknown.

## Moving the remaining allowance

As a separate static sensitivity, we allowed any fraction of the remaining 0.82 kg to follow the torso inside the [earlier mapped field](nine-sweep-balance.md). We used each recorded drawing and wearer mass. We widened both upper first moments independently from zero added moment to the entire allowance at the farthest respective coordinate. The lower first moment ranges from the original lighter value to that value with the whole 0.82 kg removed from the lower segment.

The [field check](../scripts/nine_stock_moments.py) uses the least favourable lower moment for each edge. At the heel boundary, the pitch equation is affine in the two upper moments. The four extreme pairs cover this enlarged rectangle. We also checked the pitch bracket, the norm bound for a unique root, and the front limit. The conservative rear and front margins exceed 1.15 mm and 18.21 mm respectively. This calculation includes occupied space. It establishes neither fit nor intermediate wearer masses.

The [inventory evidence](nine-inventory-span.md) gives no required reserve. For the two stopped trips the archive only bounds the full sequence of solver ticks through 12 seconds. The recorded relative pitch alone cannot reconstruct absolute world-frame moments throughout the return. No new loaded motion or purchase is part of this comparison.

## Recheck

Use the contact environment at the repository root and a fresh output path.

```powershell
$env:PYTHONPATH = 'tmp/pose-study'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_stock_moments --output tmp/stock-moments-repeat.json
.venv-contact-dev/Scripts/python.exe -B -m unittest scripts.test_nine_stock_moments
```
