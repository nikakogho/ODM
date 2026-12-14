# Would 30 kg balance with the same upper layout?

**Yes, at rest in the model. The layout still fits poorly.** With a 60 kg wearer, the short shape and the heavier gearbox estimate, the number of balanced settings rose from two to eight out of nine. In a separate check, the same boxes crossed the body or harness on 12 of 13 shapes. Both problems matter for an adjustable full-body system.

[Compare shapes on the dashboard](http://127.0.0.1:8765/#carried) | [Mass comparison](drive-comparison.md) | [Centred references](../project/light-reference.json) | [All trials](../project/light-balance.json)

## What changed

We left 24 kg on the upper segment and reduced the centred lower load from 16 to 6 kg. The ten kilograms came from the unassigned allowance. No physical parts were removed. The old [layout](packed-study.md) has eleven upper boxes weighing 23.26 or 23.46 kg. The remaining 0.74 or 0.54 kg stays at the centre of the front group. Of the 6 kg below, 2.60 kg is the harness and line allowance and 3.40 kg remains unplaced. There is no complete 30 kg inventory.

The old 40 kg controls reproduced the three archived starting states and wall settings. We prepared fresh centred starts at 30 kg. The only changed configuration fields were equipment mass and lower fraction. Preparation recalculated the starting line lengths. They increased by 32.25, 25.89 and 18.54 mm for the 60, 80 and 120 kg cases respectively. These comparisons include that change.

## Static results on the short shape

Each count is the number of depths with a solved equilibrium. The share is the largest fraction of wall force carried by the weaker contact among those solutions. Both contacts need at least 10%. These percentages measure load distribution.

| Wearer | Upper boxes | 40 kg control | 30 kg trial |
|---|---:|---:|---:|
| 60 kg | 23.26 kg | 9/9, 12.25% | 9/9, 13.81% |
| 60 kg | 23.46 kg | 2/9, 10.19% | 8/9, 11.51% |
| 80 kg | 23.26 kg | 9/9, 17.31% | 9/9, 19.32% |
| 80 kg | 23.46 kg | 9/9, 15.10% | 9/9, 16.89% |
| 120 kg | 23.26 kg | 9/9, 40.88% | 9/9, 45.41% |
| 120 kg | 23.46 kg | 9/9, 36.71% | 9/9, 40.98% |

We crossed all three wearer masses with three separate hip offsets from the short, light and heavy drawings. These shapes have group median masses of 65.9, 61.6 and 110.7 kg. The static model uses only the offset between hip and waist from each drawing. It does not scale a person's anatomy or infer measurements from weight. Across those offsets, 150 of 162 control cases and 161 of 162 lighter cases yielded roots. The lone 30 kg miss was the short 60 kg model at minus 20 mm with the heavier gearbox estimate.

The [solver](../scripts/light_balance.py) retains the hip convention, the angle of -0.01999 radians, and the nine depth settings from -20 to +20 mm in 5 mm steps. It searches both contact load orderings between equal share and a 10.0001% share. A miss means there was no bracketed root in that search. The original 18 short 60 kg results match. The wall registration and independent force and moment reconstruction checked each solution. All recorded force and moment residuals were below 0.000000001 in SI units. An equilibrium does not establish stability, startup or motion. [Earlier 40 kg preparation](loaded-study.md) lost contact in transit.

## What fails on the body

We checked the same eleven boxes on all 13 [body drawings](rig-profiles.md) in standing and 16 other poses with mesh resolutions 28 and 56. We compared the body-frame and world-frame intersection calculations. Both resolutions flagged every pose on the same 12 shapes. Only the short drawing had no detected crossings. Changing the lower allowance alone cannot change these upper boxes.

The two limiter boxes intersected the left and right shoulder yokes on all 12 affected drawings in standing. On the light drawing they were the only flagged boxes. On the heavy drawing seven boxes crossed the body or harness while standing. The simplified volumes omit connections and external supports. Absence of an intersection in these samples cannot establish physical clearance.

**Next decision.** Test how much the upper groups must move for each shape. First check whether shifting the entire layout at donning can clear the standing shapes without losing the balance result. If that fails, identify which groups require separate adjustment. Keep the 40 kg reference and do not run a timed climb on an overlapping layout.

## Reproduce

Use new output paths. The second command checks the committed reference hashes. The tests recompute all static and geometry results with those references.

```sh
python -B -m scripts.light_reference --output tmp/new-reference.json
python -B -m scripts.light_balance --output tmp/new-balance.json
python -B -m unittest scripts.test_light_balance desk.test_server
```
